# Exact Phase 7C-5 starting task

Phase7C-4 is complete. Reuse retained aid2/role_guid2/region4 and loading stage.
No further7C-4 live run is needed. Read REPORT.md, all five checkpoints, contracts,
message_order.json, first_loading_request.json, live_state_evidence.json and limits.

Captured boundary: gate7 NotifyPlayerLoadingPercent486 [BIN human_guid,INT0],
33.832ms after225. It remains unanswered. Audit/test the one-way progress update
and source NotifyLoadingPercent227 broadcast before enabling any response.
Then trace online NotifyPlayerFinishLoading487 and the first required map-init edge.

225 [BIN pvp_5v5_match_pre_com,BOOLfalse,INT1] followed byEND1402 is proven.
All10 selections are CONFIRM2, AI progress100/server human0. Real client loading
step4/status3 and VS cards are proven; later99%/WAITING5 after disconnect is not a
server readiness acknowledgment. 409,228,entities and synchronization are absent.

Establish the exact online409 contract and ordering as a separate bounded scope.
Do not fabricate readiness, reuse local training payloads, or skip into gameplay.
Preserve all202 tests, original device hashes, same database and guest. Create a
fresh evidence wrapper/private backup; never overwrite the completed7C-4 backup.
