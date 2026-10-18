# 7G-2B-LIVE-UNBLOCK proposal

2026-10-18. **READ-ONLY DIAGNOSIS AND FUTURE PLAN. NOT AUTHORIZED OR EXECUTED HERE.**
Companion to [RESCOPE.md](RESCOPE.md). Economy implementation stays frozen during
this prerequisite. It is a development guest-entry investigation, separate from
economy correctness. No original dedicated-server parity is claimed.

## 1. What the records establish

**CONFIRMED:** `live_attempt.json`, private `live1..4/events.jsonl`,
`post_reply_capture.json` and `post_create_capture.json` show successful local
listeners, connect_server method 2, compressed connect_reply type 1, CONNECTED,
no post-reply client frames, and no `create_entity_sent` or `become_player_sent`.
The client subsequently closed each connection. No hall/combat was reached.

Existing runtime snapshots show active overlay hooks, an empty SDK-identity
continuation marker, external HTTPS server/account-control lookups, repeated
`AccountList http_data, count=773`, development server selection, LOGIN/title state
with no account/player, and `auth_uid_present=false`. A Play account picker was
reported and dismissed without selecting an account. No personal identifier from
those private screenshots/logs is reproduced here.

**Important ordering limit:** the snapshots contain accumulated attempts and
asynchronous refreshes. Gate events timestamp the reply, but the HTTP lines are
not proof that the reply triggered the lookup or that the lookup caused closure.
`AccountList` is the super-account/control-list parser's count, not proof of 773
authenticated users or an SDK account requirement.

### Concrete comparison with the last successful path

| Evidence | 7G-1 accepted attempt 4 / 7F-2 attempt4 | 7G-2B live1-4 | Conclusion |
|---|---|---|---|
| Fresh proof files | `connected.json`, `created.json`, `promoted.json` present in both successful run directories | All three absent in every attempt | **CONFIRMED setup difference** |
| AccountAvatar wire steps | Creation then promotion, then original `login_received` | Neither creation nor promotion sent | **CONFIRMED earlier stop**, before the account would exist |
| Successful 7G-1 timing | Reply at elapsed 56,708.556 ms; creation at 56,968.7431; promotion at 57,478.8897; login at 57,509.6995 | Reply only | **CONFIRMED** server releases the creation step before login, not after |
| SDK UID at success | 7G-1 final runtime: ONLINE player and `auth_uid_present=false`; UID/UIN/SESSION empty markers | Empty identity markers and no ONLINE player | **CONFIRMED** empty SDK UID alone cannot explain failure |
| HTTPS account list | Accepted 7G-1 final runtime also logs count 773 | Same count in latest snapshots | **CONFIRMED** list is not a newly demonstrated blocker |
| Retained project guest | Same guest-file inventory hash across 7G-1/7G-2B pre-run backups | Guest retained through cleanup | **CONFIRMED from backups/integrity**, no hash/secret published |
| Device Documents/config/packages | Both inventory 113 documents; same loose `neox.xml` and package/native hashes | Only pre-run document difference is `setup_config`: added `login_cg_version` key | **CONFIRMED file comparison**; effect of that key UNKNOWN |
| Observer | Phase-specific extended observer and `release_promotion.py` present | Base combat observer; no phase-local release watcher in the folder or driver | **CONFIRMED tooling difference**; different observer hashes are expected, not proof of identity changes |
| Consent/startup | 7G-1 attempts included Terms-only, a pre-login retry, then combat cutoff; owner accepted policy UI before final success | Repeated Enter Game/title and dismissed picker | **CONFIRMED recorded history**; current native SDK cache/account-store state UNKNOWN |

`server/dev_gateway/server.py:136-170` explicitly waits for `connected.json`
before sending AccountAvatar creation, then `created.json` before promotion.
Promotion causes the original account login/TryLoginGame path. With no connected
proof, an empty account and no login are expected even when the transport reply
worked. `run_live.py` starts that proof-gated server but never starts a watcher.

The existing `analysis/phase7g1-match-end/release_promotion.py` adapts the established
6B watcher to the **current observer epoch**, current response and run directory;
7F-2 has the same pattern. Thus a missing/non-running/misdirected watcher is the
**best-supported immediate explanation**. Missing proof artifacts and the server
gate are CONFIRMED; which process/argument was omitted, and whether fixing it is
sufficient for a new end-to-end success, remain **INFERRED / UNKNOWN**.

Source `game_hall/login_stage.py` (`recovered-client/original/py/76eb299e.py`,
SHA-256 `793c256250632d02bb4c6b3a434af4e6a628e7bc719a30823e00a4e5832737ab`)
shows server-list and account-control callbacks can refresh login entries.
`RequestLocalHttpData` exists, but is gated by `IS_LOCAL_HTTP`; its existence is
not evidence that enabling it is a supported project login remedy. The existing
development overlay already guards server selection, exact local endpoint,
observed shutdown error 10/code 1002, empty identity, and original region API MAS=4.
It is an explicit local reconstruction mechanism, not stock guest authentication.

## 2. First observations on a separately authorized run

1. Use a fresh ignored run directory and a fresh verified reversible backup. Never
   reuse old `connected/created/promoted` proofs or an old runtime epoch. Compare
   guest identity locally as equality only; preserve the guest file unchanged.
2. Record hashes of observer/config/server-list/tooling and package/native build,
   selected development-server number and local endpoint-match boolean, launcher
   path, process start/stop and observer epoch. Do not export device identifiers.
3. Record sanitized events: observed shutdown callback/code, identity-empty
   booleans, region result, channel-login flag, UI class/login step, gate reply,
   proof-watcher readiness, proof validation outcome and server state transitions.
   Correlate client/server monotonic/wall timestamps with a stated mapping.
4. Count HTTP callbacks/refreshes and record status, timing, schema validity and
   selected local-entry validity only. Do not collect/export raw account lists,
   UID/UIN/SESSION, tokens, SAUTH strings or account-picker contents. Mask personal
   UI before shareable screenshots. Existing raw logs remain local/private.
5. First inspect the current proof marker predicates read-only. If they match,
   use the existing approved proof-release mechanism against that same fresh
   directory and epoch. A newly written proof must reflect current observation;
   no manually fabricated proof, auth field, login callback or credential.

This is owner-attended. The agent may observe and run the approved local proof
tooling; it may not select an account, automate a login/consent flow, manipulate
identity, or turn a diagnostic replay into an unattended sign-in.

## 3. Hypotheses, falsifying checks and stop conditions

| Hypothesis / confidence | Check that can falsify it | Stop condition |
|---|---|---|
| Missing proof watcher prevents AccountAvatar creation. **Strong INFERRED cause, CONFIRMED missing files/gate** | A fresh watcher writes valid connected proof to the exact active directory and server still sends no creation. Inspect server proof rejection/exception | Any stale epoch, wrong directory, stopped server, missing marker or invalid predicate: stop; never forge proof or bypass the gate |
| Overlay entry guard/region differs. **INFERRED possibility** | Current epoch shows exact expected dev endpoint, shutdown marker, empty UID/UIN/SESSION and original region 4 | Any identity present or guard mismatch: stop and restore; do not loosen checks |
| HTTP refresh replaces/invalidates local entry. **INFERRED possibility, not supported as primary cause** | Timestamped refresh leaves selected dev row/endpoint valid and proof-based creation/login succeeds despite the list | Any real endpoint selected or nonlocal account request demanded: stop. No interception, redirect of public services or account-control rewrite |
| Retained guest absent/mismatched. **Existing backups argue against it** | Equality to retained guest and observer/bridge association succeeds for the active gate | Missing/malformed/mismatched guest: stop. Do not let the adapter create a new guest, change the retained secret or reset DB |
| Existing policy/title/setup state prevents entry. **UNKNOWN current state** | Owner reaches the same original Enter Game path with correct guards/proofs and no policy block | Any new terms/account decision: pause for the owner. Do not import old setup_config over the current state speculatively |
| SDK now requires personal identity. **UNKNOWN, contradicted as a conclusion from empty UID alone** | Fresh proof chain reaches original login and hall while identity remains absent | If supported guest continuation ends or personal account is required after correct setup, stop. No Google choice, credentials, identity injection or new bypass |

Do not repeat four identical attempts. Bound this prerequisite to one instrumented
entry attempt and, only for a concrete tooling/launch mismatch, one corrected
retry. No server/SDK/network override redesign in this task. Preserve both results
and restore after every attempt. A second distinct blocker goes back to the owner.

## 4. Permitted future options and prerequisite exit gate

**Recommended:** adapt the existing current-epoch proof watcher to the 7G-2B fresh
run root, under explicit authorization. Its old scripts resolve `OUT/private`
relative to their own phase, so passing a 7G-2B directory name to the unmodified
7G-1 script would write to the wrong phase. Review the bounded path adaptation,
freshness guards and no-secret output before running it. Run the documented
guarded guest continuation with the owner handling the ordinary UI. These are
already demonstrated development mechanisms, not new identity workarounds.

If observer markers differ, compare existing authored overlay composition and
restore the demonstrated guarded mechanism only after identifying the exact
missing hook. Do not replay stale proof files or replace the original client.
Normal MAIN/LAUNCHER entry and reversible local endpoint/config staging are
documented options. There is no basis here to roll back SDK app data, clear the
guest, replace account lists, enable debug/local HTTP flags or synthesize an SDK
identity. Those would be new inferred workarounds requiring separate scope, and
none is recommended by this proposal.

L0 requires one source-correlated entry with fresh CONNECTED/account-created/
promoted proofs, original login frame, original PlayerAvatar ONLINE and stable
hall using the same retained project guest, then verified restore. It must have
no personal account selection/credential injection, no unexpected receiver errors,
no profile/credential replacement and unchanged retained DB rows. Prove the
watcher fails closed on wrong-root/stale-marker inputs in an isolated tooling
test without the device. L0 is not an economy live proof or permission to modify
economy. A separate rehearsal is recommended; do not improvise repairs midway
through the sole economy capture.

If L0 cannot be satisfied, leave live proof blocked. The owner can pause it or
explicitly authorize source/test plus replay evidence as a different, clearly
limited milestone tier. No alternative evidence-tier approval is presumed.

## 5. One-client economy proof after L0 and implementation gates

Use the ordinary production 180 s combat boundary with normal 15 Hz advancement.
No attacks, artificial grants, time jumps, damage trigger or cutoff extension.
Confirm observer coverage for 235/366/262/261/255/256/92 and handler completion
before the run. The base transport observer alone is not assumed to decode every
economy notification. Any extra wrapper must observe original handlers without
assigning game state, and be hashed and reversibly staged.

| Match time | Required immutable evidence |
|---|---|
| Before activation | Server and client 235 at 38,000 show 300 gold; baseline level-1 HUD/EXP/spell state; no salary 366 |
| 39,000 | Exactly one payout: 235 row gold/total 30300, one 366 with EXP/current-total 3 for all ten heroes; original client handler success plus visible gold/EXP. Match tick and UI capture time recorded separately |
| 89,000 | Level 2 / remainder 2; 262 and relevant 255/256/261 plus owner's 92, source-derived stats/wire rounding, level HUD/EXP and available SFX observation |
| 161,000 | Level 3 / remainder 0; corresponding notification chain and visible level; finish the observation promptly before 180 s |
| Closure | Zero receiver/observer/protocol/reference errors over the capture, no missing milestones, expected stop reason, no ambiguous capture gaps; documents/config/packages/native byte-identical, guest unchanged and retained DB integrity |

Record outgoing frame bytes and delivery separately from immutable server state;
a server journal is not proof of successful client receipt. Correlate original
receiver wrappers/logs, screenshots/UI state and authoritative state at each
milestone. Capture outside the gateway driving thread: current synchronous ADB
pulls/screenshots can block it for tens of seconds, alter salary timing and miss
the 19 s margin after level 3. Save immutable files once, then inspect those;
avoid holding the mutable writer target open (the 7F-2 WinError 5 lesson).

Level-1/2/3 Captain America 92 payload is unchanged: `spl1/spl2` eligible, `spl4`
needs level 4. Do not require a visible upgrade-button change or implement 124.
Regeneration stays source/test-only because authentic supported play does not
deplete the hero's HP/resource. Paired fan-out and 428 s surrender remain current
deterministic test tier plus their previously established live evidence, not new
claims from this one-client 180 s run.

Restore and record integrity even on failure. No new device operation, external
request, interception, proof generation or DB mutation occurred in this planning
pass.
