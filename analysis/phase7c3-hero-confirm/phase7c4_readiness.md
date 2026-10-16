# Exact Phase7C-4 starting boundary

Phase7C-3 is complete. Reuse retained guest2/role_guid2/region4 and the newaccept
stage. It sends223,1400,WAITING1402,SELECT_HERO1402, accepts1452 and sends1405,
then captures original1453[human_guid,1001,true] unanswered. No further7C-3 run.

First task: source-backed confirmation acknowledgment1406 using the sameEXT47
member and PackSelectHeroInfo withstatusCONFIRM2. The source true branch must be
read with its normalized bytecode:236->320 skips cancellation, it does not reset
the accepted lock toSELECT1. No skin or timer belongs in1453.

Then implement only required temporary AI picks/confirmation with lane/pool/
duplicate constraints, source-defined timing and deterministic tests. AI remain
CombatMembers, no accounts/SQL/profile/credentials. Current server AIstatus1 and
client AIstatus0 are expected because no AI1405 has been served.

Audit all-confirmed/timeout -> FINAL_PREPARE4/aitrain20s -> END5 before enabling
any continuation. END enters combat_system.StartLoading;225 is the first new
loading boundary, currently unimplemented and not contract-reconstructed here.
Reconstruct/test its exact payload before a separately bounded loading attempt.
Do not infer loading completeness from UI animation. Map409,spawn,228 and frame
sync remain later work. Preserve all190 tests and15 historical source hashes.

Read REPORT.md, four checkpoints, period_contract.json, select_request.json,
select_update.json, confirm_request.json, accepted_state.json, source_evidence.json,
bytecode_audit.json and ai_selection_policy.md before modifying anything.
