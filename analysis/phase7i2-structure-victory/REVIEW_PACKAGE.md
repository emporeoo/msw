# 7I-2 independent Opus review package

> **Status update (correction pass).** The independent review was performed in
> `FINAL_REVIEW.md`, and its pre-correction version is preserved in `checkpoints/`.
> The owner authorized the F1/F2 correction (`owner_approval_v3.json`,
> `SCOPING_ADDENDUM_v1.md`).
>
> Current state:
>
> - pins v7;
> - runner record `tests-correction-final.json`;
> - seal `golden_structures_v2.json`;
> - successors in `test_phase7i2_contracts_v2`;
> - live proofs `live-proof.json` and `live-proof-correction-1.json`.
>
> The package below is the original pre-correction review brief, kept for traceability.

Candidate verdict: **READY FOR OPUS REVIEW**. No independent verdict is supplied here.
Start with REPORT, SCOPING, the two owner approvals and CONTRACT_CONFLICT. Baseline
`3b47b2a0936a527c448855bd562278973ee9361b`; current candidate pins v5. No Git writes.

## Reproduction

Use the retained venv and real project PostgreSQL. Never reset data. Leave it running
because that is the actual entry state. Do not invoke older phase runners.

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db status
.\.venv\Scripts\python.exe analysis/phase7i2-structure-victory/run_tests.py opus-fresh-label
.\.venv\Scripts\python.exe analysis/phase7i2-structure-victory/check_database.py
.\.venv\Scripts\python.exe analysis/phase7i2-structure-victory/analyze_live.py
```

The full runner must discover/run 791, succeed 790, with N1 as its only expected
failure and no exclusion, error, skip or unexpected success. It checks 1,700 historical
paths, source hashes, active pins, all 14 authorized historical slots and current/legacy
goldens. The live analyzer requires ignored retained evidence and verifies the existing
seal without rewriting it. Source extraction tests reproduce the derived parameters;
do not execute recovered game code. Review-only native work must hash-gate ARM64 and
use read-only headless arm64-final; interactive Ghidra is ARMv7 and is unsuitable.

## Production entry points to challenge

1. StaticWorld/paired startup -> TowerCombat.start_objectives -> StructureCombat.
   Verify all actual placement GUIDs, any-one base prerequisites and independent lanes.
2. 489 input -> authoritative attack/chase -> target/hero_hit_amount -> shared HP ->
   after_tower_hit. Verify protected/dead targets never settle, hit-time revalidation,
   zero duplicate rewards, source arithmetic and faction-1 map modifier.
3. BuildingEntities kill_base/_kill_building -> on_building_die -> 670 -> 248;
   then MatchEnd.kill_base. Verify 462 ordering, cure payloads, no base 249 and no
   synthetic helper-generated outcome in the live driver.
4. MatchRuntime's lifecycle/OVER branch, 500_3 base regeneration and shutdown. Verify
   same-frame late candidates cannot damage or settle after the first outcome.
5. Shared well attack stack/bullet delivery and map healing guards/first delay/circle.
   Check strict boundary, death/reborn, no_regen/fake_dead, HP/mana caps and ALL scope.
6. Existing ResultContext/hall release and new allocation. Surrender must still pass.

## Catch client-visible failures despite passing server tests

- Independently read PackParms/UnpackParms and bson_msgpack/ext_hook, not just this
  implementation's dictionaries. For 669/670/408/259 the unit is Ext43; immune key is
  an integer, including well keys 41/42. For 230 the arguments are reason 1, None,
  base Ext43, [losing faction], result dict. Check original receiver fields/methods.
- Verify 461 GUID form and unchanged 462 Ext43 attacker/victim. Prior 7I-1 accepted
  bugs illustrate why symmetric server encoding/decoding is insufficient evidence.
- Compare live ENTER/DONE records and sampled immune_info_dict/HP with private packet
  logs, not just screenshots. `live-proof.json` includes raw-file hashes. The complete
  first-match tracked stream has one 230; second allocation has rebuilt protections.
- Inspect `a9-t2-result.png` (Destroy/reward), `a9-victory-check.png` (base explosion),
  `a9-result-detail.png` (WIN), `a9-second-map.png` and `a9-protected-after.png` under
  private/ui. Well observations are receiver/state proof, not off-screen visual proof.
- Review the HP/position fixture disclosure. All four objectives die from real input;
  no prerequisite is killed by setup. This is not a natural full-health match. Accurate
  KDA/objective result statistics are still absent and must not be implied by WIN.
- Check exact scheduled +3000 shutdown versus first observed poll at +3005 in live
  evidence. Integration tests retain exact deadlines without broadened tolerances.

## Historical-contract exception and oracle risk

Nine 7I-2 successors are explicitly owner-approved. All eight later IDs are enumerated
in owner_approval_v2; the defence slot is in owner_approval. No historical file changes.
The new seal observes 15 current full-world scenarios and separately reproduces old
bytes using explicit pre-structure isolation. Do not accept that isolated replay as
current production compatibility. No opcode filter removes added traffic. Review the
independent source notices, recipient/accounting assertions and passive-regen fixtures
outside wells. Ensure replacement binding captures originals before monkey-patching
and restores them after the full run. Earlier diagnostic failures remain available.

## Integrity and disposition

`publication-audit.json`, `entry.json`, source hashes, both freezes, pins v1-v5, labelled
test records, `live-proof.json`, nine device-integrity records and `database-final.json`
are the public verification index. Raw source/log/screenshots/guest/device/DB material
must remain ignored. `check_database.py` reproduces the baseline serialization and full
row hashes. The initial serialization diagnostic is retained and explicitly superseded.

No native probe or two-client live run was performed. Review `unresolved.md` for all
carried gates. Do not edit historical evidence, stage/commit/push, reset PostgreSQL,
or start 7J. Write an independent FINAL_REVIEW.md only after performing that review.
Unrelated untracked analysis/research belongs to other work and must be excluded.
