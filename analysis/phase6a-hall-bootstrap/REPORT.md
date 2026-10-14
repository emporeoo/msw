# Phase 6A: stable minimal hall complete

The real installed MSW client completed original development login and remained
in a minimally usable HallUI during a **181.018-second** host connection window.
**34** steady-state runtime samples span **165.581 seconds** of device wall time
after hall entry finished. Settings opened and closed through real input/UI,
returning to the visible hall. No persistence, practice, match or combat work.

Package com.netease.g104na.gb, versionName 3.23.0/versionCode 164, active scripts
3.23.1327, ARM64 libclient SHA256
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.
Development gate remains 950104/Phase5A_DEV at 192.168.1.42:22104. Compatibility
account msw-development, aid=1, role_guid=1, region=MAS/4. SDK UID/UIN/SESSION and
auth.u remain absent. Original SDK SAUTH was preserved. No official authentication
or durable account is claimed.

## Bootstrap and request catalog

[Ordered dependency map](hall_dependency_map.md) follows constructor requests,
original promotion/ONLINE/login callbacks, hall_main.Start/InitHall, component UI
loading, scene loading, hall entry FSM and later activity/social/telemetry work.
Required handlers were selected from dependencies and runtime behavior, not
arrival order. Fresh active source selection verifies **163** module hashes,
including updater replacements. Recovered Python/bytecode was read as data only.

The **complete captured catalog** is [hall_request_catalog.md](hall_request_catalog.md),
with [machine-readable details](hall_request_catalog.json): every order, UTC
timestamp, target, gate/inner method index, parameter value, source stack/module,
category, retry behavior, response semantics and implementation status. It covers
all **95 post-login TCP RPCs** in the 60s passive and 181s responsive sessions,
with **30 distinct methods**. Tokens are redacted; exact wire evidence stays private.
This does not claim completeness for feature panels that were never opened.

Early requests include ngpush_RegisterService, friends/inviters, settings,
talents/missions, hall-login/credit notifications, common-player/jiban, telemetry,
combat-friend summary, race service, limited heroes, channel and quick phrases.
Badge/store uploads follow. HallPing and GetHallActs then arrive, followed by mail,
battle-pass info, combat-server ping upload and SDK error logging. Responsive hall
also emits existing activity client messages, delayed action upload and the 120s
server-time request. FriendService traffic is separately decoded from the matched
ARM64 ServiceMessage descriptor, including async GetHotStoreData inside
on_client_call_method_async=1171620599 with actual method index 1633764390.

## GetHallActs semantics

CONFIRMED request: C->S IGateService.entity_message gate **3**, inner
**GetHallActs=1110560292**, PlayerAvatar raw **MSWLOGIN0001** / ObjectId
**4d53574c4f47494e30303031**, MessagePack **{}**. No async request ID/direct result.

CONFIRMED receiver: S->C IGateClient.entity_message gate **5**, same target,
**GetHallActivityCb=121271383**, salt **0**, parameters **{'_': [[]]}**.
The untyped CLIENT_STUB takes one positional hall_acts argument. RpcMethod.call
expands the outer '_' list; the inner empty list is the actual activity dataset.
A named hall_acts field would be invalid for this untyped handler. EntityMessage
uses id=2, required Md5OrIndex method=3, parameters=4, reliable omitted/default true.
Md5OrIndex.index=2 is sint32/ZigZag. Matched ARM64 Phase 5D schema is reused.

Original callback increments update_hall_acts_count and UpdateHallActs converts []
to set(). When the existing set is also empty, it returns without activity/reward
side effects. This is the smallest valid source-supported value. Runtime proves
the original callback entered and completed once, with empty hall_acts.

INFERRED original server association: GetHallActs is intended to deliver this
callback; original backend code is unavailable. Client dispatch/schema/consumer
and actual acceptance are CONFIRMED. Original activity content/policy is UNKNOWN.

The 100ms constructor retry stops after a proxy accepts local submission, not
after the reply. The 10s activity timer refreshes local UI and can request again
on a day change. Separately, activity_show_ui waits up to 10s for callback count
>0 before continuing popups. The passive run demonstrated that timeout; the
empty callback eliminated it in the responsive run.

## Minimum responses and metadata

| Request | S->C callback | Minimum parameters / purpose |
| --- | --- | --- |
| GetHallActs 1110560292 | GetHallActivityCb 121271383 | {'_': [[]]}, empty activities |
| HallPing 104647234 | HallPong 24376704 | {'time': original integer}, clears is_pinging and calculates RTT |
| RequestServerTime 213694837 | UpdateServerTime 755078075 | {'t': server epoch milliseconds}, periodic clock refresh |

All responses use gate 5 and the created PlayerAvatar target on the same persistent
zlib stream. No sequence/auth/crypto token or unknown parameter was invented.
[Response catalog](response_catalog.json), [activity checkpoint](checkpoints/02-get-hall-acts.md),
[required data checkpoint](checkpoints/03-required-datasets.md).

The hall-only profile adds **login_type=LOAD_PLAYER(2)**, the active existing enum
consumed by ActionStep_SetPlayerStatus_OnEnterHall. The original client then sets
IN_HALL, OUTOF_GROUP and MATCH_IDLE; the observer sets none of them. This describes
the existing in-memory compatibility player and claims no saved record. Phase 5
player_profile remains unchanged. Base/hero/combat/rank/display data otherwise
stays at its proven minimal profile. TrainComp defaults skip tutorial combat.
Default name is empty, level is 1, currencies are zero and the display is Thor.
These are client defaults, with no hero ownership or progression grants.

## Live iterations

**Three iterations**, recorded in [attempts.json](attempts.json).

1. Passive instrumentation preflight: login reached HallUI, then capture logging
   failed on MessagePack binary-string keys in ngpush_RegisterService. Sampling
   also scheduled before HallEnv existed. Corrected raw-data capture and deferred
   sampling; packet values unchanged. Zero hall replies. This was a harness bug.
2. Corrected passive session: 60s held connection, 37 post-login frames. HallUI
   loaded/visible, common loading closed, entry finished. Missing activity callback
   logged its caught 10s timeout; unanswered pings left network wait active. Native
   privacy overlay was separate. Store/SDK failures did not prevent hall entry.
3. Minimal responsive session: 181.018s connection window, 58 post-login frames;
   one empty activity callback, 18 pongs, one time refresh completed. Original FSM
   becomes [11,1,16,5]. Settings registry and screenshots prove navigation into
   settings and back to the visible hall. No match/practice button was pressed.

Iteration 3 sent **25 frames / 512 application bytes**, consisting of five proven
login frames and **20 hall responses**. Actual outgoing and incoming compressed
streams independently inflate exactly to every recorded frame, without reset or
incomplete bytes. [Validation](validation.json), [runtime records](runtime_samples.json).

The bounded gateway intentionally closes at its deadline. Original captures retain
the legacy reason label 'next_rpc_captured', which was overwritten on each receive
even when the session continued. The 181s window and event timeline prove actual
deadline termination. Reporting was corrected afterward and covered by the new
socket regression. No extra live response/run was needed. Later HOSTED/prompt/
disconnect state follows harness closure and is not included in steady-state proof.

## Stable usable lobby evidence

[stable_hall_state.json](stable_hall_state.json) validates original Phase 5 login
callbacks, then steady-state HallUI/player identity and loading/network state:

- HallUI loaded; player remains active; gate status=5/con_type=1.
- Original FSM [ONLINE=11, IN_HALL=1, OUTOF_GROUP=16, MATCH_IDLE=5].
- enter_hall_status='entered'; no pending entry coroutine or visible common loading.
- One GetHallActs per session; accepted empty callback; no activity wait error.
- HallPing is periodic >10s, with completed pongs rather than critical data retries.
- Hall network-wait state stays false; final sampled ping **36ms**.
- 120s RequestServerTime/UpdateServerTime completed through original code.
- Settings opened/closed; final healthy sample has hall scene visible again.
- No critical hall initialization exception, schema error or unexplained crash.

## Optional and future work deliberately left unanswered

ngpush_RegisterService, AppsFlyer, action upload and SDK GmLog are telemetry.
Friends/inviters/jiban, settings synchronization, quick phrases, credit and mail
remain optional. Talents, missions, limited heroes, race, shop and battle-pass data
belong to feature/progression work. Combat-server ping probes are separate from
healthy hall TCP pings and do not create a match.

Known limitations: caught GetHotStoreData async timeout; SDK product HTTP 404;
missing-auth.u local-save warning; optional channel/probe connectivity; empty name
and absent social/progression data. No fully functional shop/social/inventory panel
is claimed. Unknown optional contracts are explicitly marked UNKNOWN, left
unanswered and not guessed. [unresolved.md](unresolved.md).

## Code and tests

Server additions: activities.py, hall.py, tests/test_hall.py. Server changes:
server.py (hall mode/deadline/capture scope), success_experiment.py (profile hook
retaining Phase 5 behavior), README.md. Existing player.py/state.py/protocol.py/
login modules and all 51 Phase 5 test sources remain unchanged.

Tooling: dev-overrides/prepare.py, src/hall_observe.py, README.md; this analysis
directory's backup/stage/cleanup, source audit, proof watcher, test and publishing
tools. Recovered code was never executed on the host or copied onto the device.

**60/60 final tests pass**, including all **51 Phase 5 tests unchanged**. New tests
cover callback envelope/index/target, full persistent-stream split points, passive
and unknown requests, binary capture, parameter/order rejection, hall-only metadata,
typed clock refresh and complete CLI/socket login through hall responses. Every
new live response had verified schema/encoding/state ordering and a passing full
suite first. Initial sandbox socket/temp restrictions were resolved by running
authorized local tests; no protocol changes were made to accommodate them.
[Tests](tests.json).

## Cleanup and next milestone

Verified original runtime neox.xml and all **21** pre-existing document hashes;
unchanged APK/OBB/ARM64 library and original NPK hashes. Staged overlay/server list,
agreement/player-local-data/chat queue/combat marker/device screenshots removed.
Client/gateway/proof watchers stopped, no task logger/Ghidra started, TCP/UDP 22104
free, emulator left running, external chooser absent. [cleanup.json](cleanup.json).

The original client automatically downloaded **91** normal extension NPK archives
after entering hall, about 1.5GB by its own download log. These were preserved and
remain unchanged, with explicit hashes in cleanup.json. They are normal updater
assets, not staged development files; no existing archive was edited or rebuilt.

**Phase 6A is complete.** HANDOFF.md and ROADMAP.md record the result.
Exact recommended **Phase 6B** milestone: persist one backend-owned guest identity
and its minimal account/player profile, then prove a fresh client/server restart
reloads the same account/aid/role_guid/region/profile into the proven login/hall
flow. Phase 6C practice/match creation stays separate.
[Readiness](phase6b_readiness.md). No persistence or match work was begun.
