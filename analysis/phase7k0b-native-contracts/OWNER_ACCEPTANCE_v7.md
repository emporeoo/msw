# Owner acceptance of finite-fixture GB criteria

2026-10-22. The owner answered **Approve these finite-fixture criteria** to the
explicit decision request following REVIEW_v7.md and tests-native-v7.json.

Accepted regression criteria:

- The16 named force_predictions_v7.json fixtures: absolute per-axis x/z and
  own-faction TRANS position residual at most0.000031; y at most0.000002.
- Every other compared own-faction TRANS field and its frame must match exactly.
- The12 corrected clear-start edge_probe_v2 fixtures: absolute per-axis x/z
  residual at most0.000031, event identities/frames exact.

The measured v7 trajectory includes coordinate magnitude514.0. This approval
does not grant arbitrary live geometry, whole-map behavior, a GM model, OBB/
layer/table generalization, a complete ability or reduced agreed coverage.
Historical unapproved JSON stays unchanged and records its state when written.
New acceptance verification reads this decision separately. All other original
7K-0 bounds and GM candidates retain their prior unapproved status.
