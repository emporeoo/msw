# MSW revival handoff

Development ended with Assignment 1 incomplete. The [README](README.md) describes the
preservation snapshot and the [roadmap](ROADMAP.md) records the original milestones.

## Technical state at close

- **7K-1A shared kit core.** Opt-in source-derived mechanics are preserved with their
  reviews and remaining acceptance gates. The damage, statistics, assist, hit-FX, and
  `atk1` review corrections are applied. See the [shared-core report](analysis/phase7k1a-shared-core/REPORT.md)
  and [acceptance checklist](analysis/phase7k1a-shared-core/ACCEPTANCE_CHECKLIST.md).
- **7K-1B native prerequisites.** The C-TRIGGER static binding for `home_speed_refresh`
  was independently reviewed. The model is unwired. The v4 oracle has 38 cases and 110
  updates and awaits a freeze and device capture.
  [Experiment and runbook](analysis/phase7k0b-native-contracts/trigger_k1a/EXPERIMENT_K1B.md)
- **Native evidence.** The held-out stop/snap work is a diagnostic with no accepted
  crash contract. OD-A1a option A is limited to the
  [owner acceptance scope](analysis/phase7k0b-native-contracts/native_c3/OWNER_ACCEPTANCE_OD_A1A.md).
  Native claims use Ghidra 12.1.4 with `arm64-final` under
  `analysis/phase5b-connect-reply/native/project`, opened with `-readOnly -noanalysis`.
  The interactive Ghidra session used ARMv7. The required installed ARM64 SHA-256 is
  `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.

## First unfinished work

1. Verify the trigger tooling against its runbook, freeze and capture the oracle,
   restore the device byte-identically, and review the result. An exact result is
   a GX candidate requiring the existing acceptance process.
2. Continue with the 10018 consumer, C-TELEPORT, C-SIGHT, and spl1-bullet contracts.
   Inborn activation also depends on spl2 crash acceptance.
3. Carry forward N1, F2, F4, UDP/KCP and reconnect, D1-D3, door68, OBB and fresh
   registry work, C-FLY, C-SPACE, pathfinding and sight, M13, EQ-1, and startup.
   Full all-91 K2, all-100 E2 and five original clients remain required by the plan.
   Phase 8 remains separate.

## Regression evidence

The [Assignment 1 runner](analysis/phase7-autonomous-foundations/run_tests.py) expects
the pre-assignment HEAD and an empty Git index.
The previous full run [`opus-trigger-k1b-v1`](analysis/phase7-autonomous-foundations/tests-opus-trigger-k1b-v1.json)
recorded 1,993 tests, 1,992 successful, and N1 as the sole expected failure.
See the [test history](analysis/phase7-autonomous-foundations/TEST_STATUS.md).

During archival review, the inherited suite ran 983 cases with N1 as its sole expected
failure, and the assignment suite passed all 1,011 cases. The final hash check rejected
the README edit made during the run, so the runner produced no new full result record.
PostgreSQL was restored to stopped with two accounts and two players retained.
Native probes and original-client runs were not repeated.
