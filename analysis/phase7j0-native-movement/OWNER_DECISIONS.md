# 7J-0 owner decisions (recorded 2026-10-20)

The owner approved all four decisions proposed in [SCOPING.md](SCOPING.md) §8, in chat, on
2026-10-20. The machine-readable record is `owner_approval.json`. This addendum makes the
proposed scope binding, subject to the conditions below. The proposed files
(`RESEARCH.md`, `SCOPING.md`, `DEEPSEEK_HANDOFF.md`, `scope_freeze.json`) are kept
unchanged as the research record. Where they say "PROPOSED" or "not owner-approved",
this addendum and `scope_freeze_final.json` take precedence.

| Decision | Owner ruling | Binding conditions |
|---|---|---|
| D1 | **APPROVED** | Run the bounded device-side client-native movement oracle (Stage A) with the established reversible overlay procedure (7C-9/7D-1/7D-2 style). Before the run: verified fresh backup. Afterwards: byte-identical restoration of documents, configs, packages and NPKs, the retained guest unchanged, and integrity evidence recorded. |
| D2 | **APPROVED** | 7J-0 includes the smallest production movement implementation and one original-client live proof. The frozen Phase 7 master scope is **not** modified. No dedicated-server parity claim. |
| D3 | **APPROVED** | The existing 4039 soldier is a staged, scripted movement fixture, never described as minion, wave or bot AI. |
| D4 | **APPROVED** | Create a new 7J-0 full-suite runner that inherits and verifies every EQ-1 and earlier protected contract (pins, goldens, seals, history, approved replacements). Historical tests, pins and goldens are never weakened or edited, and EQ-1 files are not modified. |

## Binding execution order

1. Stage 0 preflight and the baseline run of the new runner.
2. **Stage A must complete before any production edit.** The following must come from
   the Stage A oracle, not from assumptions, RESEARCH inferences or production code:
   - exact native movement timing and per-frame positions;
   - WALK/STOP record contents and cadence;
   - faction delivery;
   - AOI observations.
3. Stage B production, reproducing Stage A exactly.
4. Stage C, one original-client live proof.

## Mandatory STOP conditions

DeepSeek stops and writes a concrete `CONTRACT_CONFLICT.md` for owner approval, with
the evidence, the exact contract text affected and the options, if any of these occur:

- Stage A contradicts the proposed contract (SCOPING §4 or RESEARCH §3).
- Exact reproduction of the Stage A positions and records fails.
- Device restoration or integrity verification fails at any stage.
- Any historical contract (test, pin, golden, seal, protected path or frozen file) would
  need to change.
- Any other condition listed in SCOPING §8.

No Git staging, commits or pushes by any agent; the owner alone performs Git operations.
