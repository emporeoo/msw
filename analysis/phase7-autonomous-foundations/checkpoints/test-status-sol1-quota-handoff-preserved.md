# Assignment 1 current test status

Updated2026-10-22 by Sol 1. Assignment incomplete.

CONFIRMED latest completed full regression: tests-sol1-buff-groups-v1.json,
**1323 run /1322 successful /N1 sole expected failure**. Zero failures/errors/skips/
unexpected successes; all983 inherited behavioral tests and historical guards ran.
Earlier Sol1 full snapshots: shared-consumers-v1,1242/1241/N1; nonhero-v1,1221/1220/N1.

Subsequent cast-effects full record FAILED: tests-sol1-cast-effects-v1.json,
1265 run /1262 successful /N1 plus2 failures. Both AccountSocketTests failed at startup
bind with WinError10048, before listeners_bound/handshake. All282 tooling/C cases passed;
no other failures/errors/skips. Exact failed record remains unchanged. Direct unchanged
socket subset then passed2/2; source reservation/protocol evidence and hashes are in
account-socket-followup-sol1.json. Conflicting endpoint/owner UNKNOWN, temporary
TCP-only reservation vs dual-protocol bind collision INFERRED. No retry/test weakening.

All **271/271 focused C checks** ran in that full regression, including resource/lifecycle
callbacks, grouped buffs/inherited timers and source sfx dispatch. Prior clean fulls:
buff-forbid-end-v1,1311/1310/N1; buff-delete-level-v1,1293/1292/N1;
resource-events-v1,1280/1279/N1; cast-callbacks-v1,1272/1271/N1. Historical failures retained.
Original casting/resource modules remain preserved through explicit v2 successors.

Entry proof: sol1-review-entry.json and REVIEW_SOL1_DAMAGE_BUFF_CAST.md in the C folder.
Prior full1203/1202/N1 and151 focused passes reproduced/verified for the DeepSeek snapshot.
Original tests and unaccepted successors remain preserved, including vamp v2/v3; the
runner records explicit source/reason/hash chains. New production hashes are registered
with register_c.py. No accepted assertion/golden/native tolerance was weakened.

Reproduce current focused subset without DB:
`.venv\Scripts\python.exe -X utf8 analysis/phase7k1a-shared-core/focused.py`

Full regression, with retained PostgreSQL running and a fresh label:
`.venv\Scripts\python.exe -X utf8 analysis/phase7-autonomous-foundations/run_tests.py <fresh-label>`
Only this latest runner may be used; older runners overwrite accepted records.
Localhost sockets require host permissions in this sandbox.

PostgreSQL was stopped at Sol1 entry; started without reset for regression.
database-sol1-handoff.json equals the entry/prior retained fingerprints. PostgreSQL
restored stopped after regression; data retained. Gateways remain stopped; no device used this rotation.
Native/device evidence is retained, not rerun. Original-client run5 proves124 learning,
recall completion/visible cleanup/rocker interruption only; no88/full-kit/summoner proof.
OD-A1a remains unapproved, spl2 crash path and sight/teleport gates remain open.

Historical failed records remain intact, including the prior clock-cleanup failure.
Sol1 corrections/extensions await independent review. No dedicated-server parity claim.

Final publication audit: secret_audit-sol1-quota-handoff.json and package_manifest-sol1-quota-handoff.json.
