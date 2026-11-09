# Per-wearing covariance experiment

Added November 10, 2026. Hypothesis: normalizing multichannel EMG covariance
against a wearing-specific reference reduces the cross-session drift seen in
our [tap experiments](tap-learning.md). This is an experiment, not a validated
live controller. Existing real-band recordings were evaluated offline below;
the guided recording workflow was also hardware-tested in the four-session
run documented below.

## What Kinesis found

The November 10 review found main still at `5c78485`, already inspected here.
Its `alex/dev` branch has research commit
[`41b712c94b7b6c516f350ffe3b6ec2af9c4a4537`](https://github.com/callbacked/kinesis/commit/41b712c94b7b6c516f350ffe3b6ec2af9c4a4537).
Their [trackpad decoder notes](https://github.com/callbacked/kinesis/blob/41b712c94b7b6c516f350ffe3b6ec2af9c4a4537/docs/trackpad-decoder.md)
describe automatic labels from Mac trackpad contacts, four-band EMG covariance,
running per-wearing re-centering, gyro, and a small host-side network. Their
reported next-day left/right and up/down direction accuracy was 87%/74%, rising
to 89%/80% after two minutes of supervised adaptation. These are their results,
on a different task, not measurements on our band. Desk touch detection still
transferred poorly. The branch does not expose another on-band inference pipeline.

Two ideas are distinct: automatic labels provide more data with less effort;
per-wearing normalization changes the representation to reduce placement drift.
This first experiment tests the second using our existing cued-tap recorder.
It does not record keyboard activity or trackpad contacts, add gyro, or replicate
their neural network and online fine-tuning.

## Run now

From the repository root, use the prepared `.venv-covariance` environment. To
create it on another checkout:

```sh
uv venv .venv-covariance --python 3.11
uv pip install --python .venv-covariance/bin/python -r learning/requirements-covariance.txt
```

Close Kinesis, the dashboard, and other band clients. Run:

```sh
.venv-covariance/bin/python -m learning.covariance_experiment \
  --record captures/covariance-01 \
  --band ABCBABE4-D7A6-4B05-BB42-E675678CFABA
```

This UUID is our saved local band; use your own UUID on another Mac. The existing
recorder resolves the Keychain identity. No enrollment or model-setting changes
are performed. Raw captures remain private under ignored `captures/`.

Allow roughly 6–8 minutes plus reconnections. There are four wearings, each with
eight initial relaxed seconds and 40 shuffled cues: eight each of index, middle,
ring, pinky and rest. Tap thumb to the prompted finger once, then relax. Before
each subsequent recording, remove and put the band back on the same wrist.
Use ordinary placement variation, not an intentionally loose fit. Keep arm
posture similar initially to focus on wearing variation. Each session requires
an Enter confirmation before connection. Failed connections should be diagnosed
from `probe.log`; do not reset or re-enroll as a routine retry.

The command prints results and saves `captures/covariance-01/comparison.json`.
Use a new output directory for another experiment. Existing recordings can also
be analyzed without connecting:

```sh
.venv-covariance/bin/python -m learning.covariance_experiment \
  captures/covariance-01/wearing-* --output captures/covariance-report-02.json
```

At least two distinct sessions are required; four is the default. Every session
must retain at least two examples of each class. Record another session if too
many taps are rejected. Calibration needs at least eight clean overlapping
windows before the first cue; older recordings with short or gappy baselines
may be rejected. Neither raw recordings nor trained weights are committed.

## Comparison and interpretation

All three candidates use identical accepted tap windows and class-balanced
logistic regression with fixed hyperparameters:

1. Existing 72 EMG features, centered by the initial rest features.
2. Four-band log-covariance features without wearing alignment.
3. The same covariance features whitened by the initial rest covariance before
   taking the matrix logarithm.

The primary contrast is **3 minus 2**: same features and classifier, with only
alignment changed. Compare 3 against 1 to judge practical value. Balanced accuracy
weights the five classes equally (uniform guessing is 20%). The report includes
per-wearing scores and confusion matrices, with explicit class order. Inspect
ring/middle confusions and rejected cue counts as well as the headline score.

Each fold trains on all but one wearing and predicts the held-out wearing.
Standardization and classifier fitting use training wearings only. The held-out
wearing contributes only its initial, explicitly requested rest calibration;
no held-out tap labels or future tap covariances determine its reference.

Implementation: fourth-order causal bandpass filters at 20–60, 60–120,
120–250 and 250–450 Hz; 250 ms filter warm-up followed by a 250 ms observation
window starting about 31 ms before detected onset. Covariances use fixed 5%
isotropic shrinkage. For each band, with initial-rest mean covariance R, the
aligned feature is the upper triangle of log(R^(-1/2) C R^(-1/2)), with off-diagonal
entries scaled by sqrt(2). This gives 144 features. Calibration uses overlapping
250 ms windows, ending at least 100 ms before the first cue. Filter state resets
for each context, identically in calibration and evaluation. Gappy contexts are
excluded; calibration never bridges a gap.

This is a **rest-reference variant**, not a faithful reproduction of Kinesis's
running reference over normal activity. Rest may not adequately capture how
active muscle patterns shift. A negative result would not refute their full
approach. Conversely, an improvement on four short wearings is preliminary:
repeat on another day without tuning to these results before claiming robustness.

The inherited offline tap detector uses the session-wide envelope median and
future samples to locate bursts; rest event timing uses typical tap delay.
This evaluates classification of isolated, accepted cued taps, not causal onset
detection, false triggers, or live end-to-end accuracy. It cannot validate a
streaming controller. Automatic trackpad labels are a separate future experiment,
and would label touch/velocity rather than directly identify ring versus pinky.

## Validation

```sh
.venv-covariance/bin/python -m unittest learning.tests.test_covariance_experiment learning.tests.test_taps -v
```

Tests cover uniform-gain cancellation, singular covariance stability, synthetic
multi-session analysis, duplicate sessions, and insufficient calibration. Live
hardware validation must be recorded separately after running the protocol.

## Existing-recording results — November 10, 2026

Ran the fixed comparison on recordings in the main checkout, without modifying
source captures or changing hyperparameters. Sessions `taps-20261109-05`,
`taps-20261109-06` and `taps-20261110-01` retained 45, 36 and 10 trials respectively,
including rest. Their initial calibration supplied 18, 19 and 18 overlapping
windows. Failed/incomplete-start recordings were excluded. Session boundaries
are verified; independent physical rewears are not established by these files.

| Features | Three sessions, 91 trials | Original two sessions, 81 trials |
| --- | ---: | ---: |
| Standard EMG, initial-rest centered | 39.2% | 16.8% |
| Unaligned log covariance | 69.0% | 61.4% |
| Initial-rest aligned log covariance | 47.2% | 20.5% |

These are pooled held-out-prediction balanced accuracies, not averages of fold
scores. The original-two-session sensitivity check was run because the newest
session has only two examples per class, not to choose model hyperparameters.
Alignment reduced accuracy by 21.8 and 40.9 percentage points respectively.
On three sessions, unaligned covariance scored 65.3%, 72.7%, 70.0% on individual
held-out sessions; alignment scored 20.0%, 79.4%, 70.0%. It is inconsistent across
sessions, with severe failure on the first session.

For unaligned covariance, pooled ring recall was 11/19 (57.9%); rest recall was
7/17 (41.2%). Four ring trials were called middle and four middle trials ring.
The representation looks more promising than initial-rest normalization, but
rest discrimination and ring/middle confusion remain unresolved.

The standard-EMG column differs from the earlier tap report's 49.2% two-session
score: that report subtracted the mean of labelled rest trials throughout each
session. This experiment uses only the initial pre-cue rest. Do not interpret
the difference as a regression in the existing tap implementation.

Conclusion: these data do not support this initial-rest alignment variant.
They do support investigating covariance features further. They do not test
Kinesis's running reference during normal activity, gyro fusion or online
supervised adaptation. No live false-trigger or end-to-end accuracy was measured.

Local reports (ignored): `captures/covariance-existing-20261110.json` and
`captures/covariance-existing-two-session-20261110.json`. They retain class order,
confusions, fold scores, source session paths and accepted counts.

## Guided four-wearing run — November 10, 2026

The user ran `captures/covariance-live-20261110-02` after the interrupted first
attempt was marked failed because terminal cues were not reliably visible.
All four new recordings completed with probe exit 0, acknowledged stream disable,
and zero reported missing EMG batches. They contained 12,129, 11,241, 11,465 and
11,497 EMG batches respectively. Each supplied 30 initial-rest calibration windows.

The offline detector retained 160 of 165 presented cues (including retries):
37, 40, 42 and 41 trials. Three cues were busy and two missed. These include
31 rest trials; this is not 160 gesture taps.

| Features | Pooled balanced accuracy | Held-out wearings 1 / 2 / 3 / 4 |
| --- | ---: | --- |
| Standard EMG, initial-rest centered | 79.3% | 81.8% / 97.5% / 76.4% / 62.2% |
| Unaligned log covariance | **96.2%** | 91.4% / 97.5% / 100.0% / 95.0% |
| Initial-rest aligned log covariance | 82.2% | 94.3% / 97.5% / 95.6% / 42.2% |

Unaligned covariance made six errors among 160 accepted trials: four pinky taps
classified as ring and two ring taps as pinky. Index (32/32), middle (34/34) and
rest (31/31) were correct; ring was 30/32 and pinky 27/31. Raw accuracy is 96.25%;
the table uses class-balanced accuracy. Alignment hurt by 14.0 percentage points,
with the largest failure on wearing 4. Fixed settings were unchanged from the
existing-recording evaluation.

This supports covariance features for the cued-tap task, and again does not
support initial-rest alignment. It is same-day leave-one-session-out evaluation,
not a prospective live classifier or a new-day result. All four sessions take
turns as held-out data; the trials are correlated within recordings, and the
scores are conditional on the offline detector accepting them. Rest cues do not
measure false triggers during typing, walking or arbitrary hand movements.
Next validation should freeze the unaligned model trained on these recordings
and evaluate a new day and background activity without retuning.

Full report: `captures/covariance-live-20261110-02/comparison.json` (ignored).
