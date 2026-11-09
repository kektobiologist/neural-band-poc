"""Per-wearing covariance experiment; see docs/covariance-experiment.md.

Analyze: python -m learning.covariance_experiment SESSION SESSION ...
Record:  python -m learning.covariance_experiment --record OUTPUT_ROOT --band UUID
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.signal import butter, sosfilt
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .dataset import read_rows
from .features import emg_features
from .taps import RATE, emg_grid, label_taps

BANDS = ((20, 60), (60, 120), (120, 250), (250, 450))


def spd_function(matrix, function):
    values, vectors = np.linalg.eigh((matrix + matrix.T) / 2)
    values = np.maximum(values, max(float(values.max()) * 1e-9, 1e-12))
    return (vectors * function(values)) @ vectors.T


def covariances(context):
    """250 ms warm-up, then 250 ms observation; all filtering is causal."""
    if context.shape != (1024, 8) or not np.isfinite(context).all():
        raise ValueError('Expected 1024 finite eight-channel samples')
    context = context - context[0]
    result = []
    for low, high in BANDS:
        filtered = sosfilt(butter(4, (low, high), btype='bandpass', fs=RATE, output='sos'), context, axis=0)[512:]
        covariance = np.cov(filtered, rowvar=False)
        # Fixed shrinkage stabilizes quiet or redundant channels; never fitted on test labels.
        covariance = .95 * covariance + .05 * max(np.trace(covariance) / 8, 1e-9) * np.eye(8)
        result.append(covariance)
    return np.array(result)


def log_features(covs, reference=None):
    upper = np.triu_indices(8)
    weights = np.where(upper[0] == upper[1], 1., np.sqrt(2.))
    transforms = [np.eye(8) for _ in BANDS] if reference is None else [spd_function(c, lambda v: v ** -.5) for c in reference]
    return np.array([np.concatenate([spd_function(w @ c @ w.T, np.log)[upper] * weights
                                    for c, w in zip(sample, transforms)]) for sample in covs])


def load_session(path):
    manifest = json.loads((path / 'session.json').read_text())
    if manifest['status'] not in ('complete', 'aborted'):
        raise ValueError(f'{path}: recording failed; inspect probe.log')
    cues = read_rows(path / 'cues.jsonl')
    if not cues:
        raise ValueError(f'{path}: no cues')
    x, t0 = emg_grid(read_rows(path / 'band.jsonl'))
    # End 100 ms before the first cue, excluding all labelled trials and future data.
    stop = min(len(x), int((min(c['host_monotonic_ns'] for c in cues) / 1e9 - t0 - .1) * RATE))
    calibration = [x[end - 1024:end] for end in range(1024, stop, 512)
                   if np.isfinite(x[end - 1024:end]).all()]
    if len(calibration) < 8:
        raise ValueError(f'{path}: need at least 2.25 seconds of clean pre-cue rest; record with --baseline 8')
    reference = np.mean([covariances(c) for c in calibration], axis=0)
    rest_features = emg_features(np.array([c[-512:] for c in calibration])).mean(axis=0)
    events = label_taps(x, t0, cues)
    windows, covs, labels = [], [], []
    for event in events:
        if event['status'] != 'ok':
            continue
        start = int(round((event['onset_time'] - t0) * RATE)) - 64
        context = x[start - 512:start + 512] if start >= 512 else np.empty((0, 8))
        if context.shape != (1024, 8) or not np.isfinite(context).all():
            continue
        windows.append(context[-512:])
        covs.append(covariances(context))
        labels.append(event['label'])
    if not windows:
        raise ValueError(f'{path}: no usable taps')
    features = {'standard_emg': emg_features(np.array(windows)) - rest_features,
                'log_covariance': log_features(covs),
                'rest_aligned_log_covariance': log_features(covs, reference)}
    return np.array(labels), features, {'path': str(path.resolve()), 'kept': dict(Counter(labels)),
                                      'cue_status': dict(Counter(e['status'] for e in events)),
                                      'calibration_windows': len(calibration)}


def compare(sessions):
    if len(sessions) < 2 or len({p.resolve() for p in sessions}) != len(sessions):
        raise ValueError('Provide at least two distinct sessions, recorded after separate rewears')
    loaded = [load_session(path) for path in sessions]
    labels = np.concatenate([item[0] for item in loaded])
    groups = np.concatenate([np.full(len(item[0]), i) for i, item in enumerate(loaded)])
    classes = sorted(set(labels))
    if len(classes) < 2:
        raise ValueError('Need at least two classes')
    for y, _, info in loaded:
        if set(y) != set(classes) or min(Counter(y).values()) < 2:
            raise ValueError(f"{info['path']}: need at least two usable examples of every class {classes}")
    report = {'protocol': 'leave-one-wearing-out; pre-cue rest calibration only; fixed hyperparameters',
              'classes': classes, 'sessions': [item[2] for item in loaded], 'models': {}}
    for name in loaded[0][1]:
        X = np.concatenate([item[1][name] for item in loaded])
        predicted = np.empty_like(labels)
        folds = []
        for group in range(len(loaded)):
            test = groups == group
            model = make_pipeline(StandardScaler(), LogisticRegression(C=1., class_weight='balanced', max_iter=5000))
            model.fit(X[~test], labels[~test])
            predicted[test] = model.predict(X[test])
            folds.append(float(balanced_accuracy_score(labels[test], predicted[test])))
        report['models'][name] = {'balanced_accuracy': float(balanced_accuracy_score(labels, predicted)),
                                 'per_session_balanced_accuracy': folds,
                                 'confusion': confusion_matrix(labels, predicted, labels=classes).tolist()}
    report['alignment_gain_percentage_points'] = 100 * (report['models']['rest_aligned_log_covariance']['balanced_accuracy'] - report['models']['log_covariance']['balanced_accuracy'])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('sessions', nargs='*', type=Path)
    parser.add_argument('--record', type=Path, help='New root for guided multi-wearing recordings')
    parser.add_argument('--band', help='Band UUID; existing Keychain identity is reused')
    parser.add_argument('--wearings', type=int, default=4)
    parser.add_argument('--repeats', type=int, default=8)
    parser.add_argument('--output', type=Path, help='New JSON report file')
    args = parser.parse_args()
    sessions = args.sessions
    if args.record:
        if sessions or not args.band or args.wearings < 2 or args.repeats < 4:
            parser.error('--record needs --band, >=2 wearings, >=4 repeats, and no session paths')
        args.record.mkdir(parents=True, exist_ok=False, mode=0o700)
        sessions = []
        for i in range(args.wearings):
            print(f'\nWearing {i + 1}/{args.wearings}: ' + ('Put the band on normally.' if i == 0 else 'Remove and rewear the band on the SAME wrist.'))
            input('Keep a comfortable arm position; press Enter when ready... ')
            session = args.record / f'wearing-{i + 1:02d}'
            subprocess.run([sys.executable, '-m', 'learning.tap_record', args.band, '--output', str(session),
                            '--baseline', '8', '--repeats', str(args.repeats), '--seed', str(100 + i),
                            '--stream', 'raw-emg'], check=True)
            sessions.append(session)
        args.output = args.output or args.record / 'comparison.json'
    try:
        report = compare(sessions)
    except ValueError as error:
        parser.error(str(error))
    for name, result in report['models'].items():
        print(f"{name}: {result['balanced_accuracy']:.1%} balanced; per wearing " + ', '.join(f'{v:.1%}' for v in result['per_session_balanced_accuracy']))
    print(f"Alignment gain vs identical unaligned features: {report['alignment_gain_percentage_points']:+.1f} percentage points")
    print('Exploratory offline result, not live accuracy. See documentation for limits.')
    if args.output:
        with args.output.open('x') as handle:
            json.dump(report, handle, indent=2)
            handle.write('\n')
        print(f'Saved {args.output}')


if __name__ == '__main__':
    main()
