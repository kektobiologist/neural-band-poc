# TODO

## Tap recognition after the covariance experiment

Evidence and limitations: [covariance experiment](docs/covariance-experiment.md).
The four-session run reached 96.2% held-out-session balanced accuracy with
unaligned covariance; initial-rest alignment reduced it to 82.2%.

- [ ] Train and save a frozen unaligned-covariance classifier on the four completed
  recordings, including preprocessing, class order, training session provenance,
  and model version. Do not tune it on subsequent evaluation recordings.
- [ ] Evaluate that frozen model on a new day and fresh band placements. Report
  per-class recall, confusion matrices, rejected trials and per-session results;
  focus on ring/pinky confusion.
- [ ] Add causal live burst detection and classification with preprocessing matched
  to training. Measure end-to-end latency and missed gestures, not just accuracy
  on offline-selected windows.
- [ ] Record background activity (typing, walking, holding objects and ordinary
  hand movements) and measure false triggers per minute. Evaluate confidence
  rejection on separate development recordings before a fresh final test.
- [ ] Separately test Kinesis-style running covariance normalization against the
  unaligned baseline. Initial-rest alignment failed in both existing and new
  recordings; do not treat it as the default or conflate it with running adaptation.
- [ ] Investigate opt-in automatic trackpad contact/velocity labels for sustained
  data collection. Those labels do not directly identify ring versus pinky;
  keep this a separate task from the cued finger-tap benchmark.
