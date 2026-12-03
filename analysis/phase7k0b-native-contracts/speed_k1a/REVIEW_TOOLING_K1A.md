# Independent pre-capture review: speed-oracle tooling

2026-10-24. Same separate read-only reviewer as ../../phase7k1a-shared-core/REVIEW_OPUS_INBORN.md.
Nothing was frozen or captured at review time. Verdict recorded without edits to substance.

## Verdict B: SOUND WITH REQUIRED FIXES (before freeze)

- **B1 INFERRED, fix before freeze.** `compare` did not tie the capture to the frozen
  inputs: rows carried only `name`, and build hashes were not checked. Fix: echo
  start/angle/reset/layers/initial_speed/changes per row and assert equality, or
  verify the build record.
- **B2 INFERRED.** `SetParentTile` returns were not recorded.
- **B3 INFERRED.** The probe re-creates the mapper per case (precedent in 7K-0B; say so).
  With 60 frames the 7000 ms return switch never fires, so fountain cases test only
  0→3. `fps=30` is hard-coded in the result, so its assert proves nothing.
- **B4 INFERRED, procedural.** `cleanup` removes the capture from Documents; `pull`
  must run before `cleanup`.

Checked sound: exact source consumer text; probe/forecast per-frame order matching
7C-9; unmodified production StaticMapper; 44 cases/2640 positions in memory; exact,
fail-closed comparison; SetSpeed returns recorded; dependency pins; helper overrides;
capture name allowlist; private raw storage.

## Reviewer recheck, 2026-10-24

B1-B4 all RESOLVED: inputs echoed and asserted; build/probe/overlay hashes and the
staged overlay verified in `compare`; SetParentTile returns recorded with frames 14/104
asserted; 110 frames (44 cases/4840 positions in memory); runbook orders pull before
cleanup. Minor: runbook step 1 PostgreSQL wording adjusted for this session.
Tooling cleared for freeze and capture; no contract is approved by this review.
