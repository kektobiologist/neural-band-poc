import json
import tempfile
from pathlib import Path
import unittest

import numpy as np

from learning.covariance_experiment import compare, covariances, log_features
from learning.tests.test_taps import make_session


class CovarianceTests(unittest.TestCase):
    def test_alignment_removes_uniform_gain(self):
        rng = np.random.default_rng(42)
        rest = covariances(rng.normal(size=(1024, 8)))
        tap = covariances(rng.normal(size=(1024, 8)) * np.arange(1, 9))
        np.testing.assert_allclose(log_features([tap], rest),
                                   log_features([tap * 9], rest * 9), atol=1e-8)
        self.assertGreater(np.linalg.norm(log_features([tap]) - log_features([tap * 9])), 1)

    def test_singular_input_is_finite(self):
        cov = covariances(np.zeros((1024, 8)))
        self.assertTrue(np.isfinite(log_features([cov], cov)).all())

    def test_session_comparison_and_missing_calibration(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / str(i) for i in range(2)]
            for i, path in enumerate(paths):
                make_session(path, seed=i, drop=-1)
            report = compare(paths)
            self.assertEqual(len(report['models']), 3)
            for model in report['models'].values():
                self.assertEqual(len(model['per_session_balanced_accuracy']), 2)
                self.assertTrue(0 <= model['balanced_accuracy'] <= 1)
            with self.assertRaisesRegex(ValueError, 'distinct'):
                compare([paths[0], paths[0]])
            # Remove most pre-cue data so calibration is genuinely insufficient.
            missing = Path(tmp) / 'missing'
            make_session(missing, seed=2, drop=-1)
            capture = missing / 'band.jsonl'
            rows = [json.loads(line) for line in capture.read_text().splitlines()]
            rows = [r for r in rows if r['event'] != 'emg_batch' or r['sequence'] >= 263]
            capture.write_text(''.join(json.dumps(r) + '\n' for r in rows))
            with self.assertRaisesRegex(ValueError, 'pre-cue rest'):
                compare([paths[0], missing])


if __name__ == '__main__':
    unittest.main()
