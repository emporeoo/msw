# Initial client behavior map

This is a static source map, not a packet trace or proof of a working installed client. All module identities come from manifest virtual filenames. “Absent” means no replacement script in the 988-input overlay; inherited behavior assumes the overlay is applied over the supplied original namespace. Actual APK loader precedence and native changes were not evaluated.

The relevant flow branches at the login UI. Offline entry can skip the normal server/account/lobby stages instead of emulating them.

```mermaid
flowchart TD
    A[Launch and client initialization] --> B[Login UI]
    B --> C[Server discovery and selection]
    C --> D[Account and channel checks]
    D --> E[Gate connection and account login]
    E --> F[Server-created player and profile data]
    F --> G[Lobby initialization]
    G --> H[Online match request or server-arranged local practice]
    H --> I[Combat destination and battle setup]
    B --> J[Exposed offline map selector]
    J --> K[Existing StartLocalGame with nonsync simulation]
    K --> L[Local combat with generated IDs and defaults]
    L --> B
```

## Stage evidence

| Stage | Important scripts | Original behavior | Overlay change | Apparent server dependency | Confidence |
| --- | --- | --- | --- | --- | --- |
| Launch | `main_game.py`; `redirect.py`; `launcher_define.py`; `build_info.py` | GameStart initializes environment, entity classes, hall environment, HTTP manager and GUI; CheckDownloadExtend reaches login. | Redirect and launcher_define source bodies identical. build_info changes global to Taiwan metadata. main_game absent. | Engine/assets/launcher and SDK behavior still matter; boot independence from network was not established. | High for sampled source calls; runtime/load-order confidence unknown. |
| Server selection | `game_hall/login_stage.py`; `both/url_consts.py`; `both/data/http_data.py`; login_main | RequestHttpData obtains server.list/account_control.list through HTTP; HttpCB_ServerList parses and populates entries; selection supplies cluster gates and GS name. | These central modules are absent; normal login_main selection code unchanged. `IS_LOCAL_HTTP` stays False in switches. | Normal online entry needs accepted discovery data and usable destination addresses. Local config fallback already exists but was not enabled by this overlay. | High for source dependency, no HTTP response format reconstruction yet. |
| Login/auth checks | login_main; `game_hall/channel_util.py`; `mb/components/account_login_logic.py` | Channel/account credentials, agreement, session expiry, overseas location and package checks precede DoEnterGame; AccountLogic.login sends TryLoginGame. | Only the offline visibility/list guards change. Channel and account-login modules absent; normal checks remain. Version thresholds elsewhere become nonzero. | Normal account path remains dependent on SDK/account state and server acceptance. Offline selection takes another branch without these normal-entry calls. | High for branch distinction; SDK requirements unverified. |
| Session/account | `login_stage.ConnectGate`; `mbengine/client/AsioUdpGateClient.py`; `mb/entities/account_avatar_class.py` | Creates a msgpack gate, calls start_game, handles replies/events, receives entity creation; account on_become_player sets genv.account and calls login. | All absent from overlay. Combat gate module has a separate post-success state assignment. | Native transport/session establishment and account entity events remain required online. | High for named source boundaries; wire/session details unverified. |
| Player/profile load | `mb/entities/player_avatar_class.py`; `mb/components/player_event_logic.py`; player_prepare_logic; player_bag_logic | PlayerAvatar.init_from_dict initializes many component dictionaries from server content; EventOnPlayerLogin stores genv.player and begins hall entry. | Core avatar/event modules absent. Preparation/bag components gain Tianmu data and ordinary activation callbacks. No fake online player constructor found. | Normal online flow needs entity/profile data and follow-up responses. Local branch uses existing no-player defaults separately. | High for initialization and calls; minimal sufficient profile unknown. |
| Lobby | `game_hall/hall_main.py`; `mb/components/player_hall_logic.py`; gui.py; hall_scene.py | Player login calls hall_main.Start; hall UI loads and player entry coroutine runs tutorial/status/profile/UI steps. | GUI initializes empty new_hero_display_list; hall scene removes an audio event; hero display timing and Tianmu buff presentation change. Core hall entry absent. | Player identity/profile and post-login tasks/social/service calls persist. No direct login-to-fake-lobby change found. | High for entry boundaries; complete readiness conditions untraced. |
| Matchmaking / lobby practice | `mb/components/player_match_logic.py`; `both/data/data_components/match_comp.py` | DoRequestMatch sends RequestMatch; server callbacks handle results/confirmation. StartLocalGame is also a CLIENT_STUB callback accepting combat_info. | Player match logic absent. match_comp changes tower-defense proto checks only. | Online queueing, confirmations and server-arranged local matches still require requests/responses. Do not assume all “local” lobby modes are unauthenticated. | High for observed server calls; exact mode route matrix untraced. |
| Direct offline/practice branch | login_main; `gvisual/visual_main.py`; `gcore/bases/notify_manager.py` | Original direct map selector was internal-build gated; local initializer can generate IDs/default fields, create LOCAL combat and dispatch notifications locally. Separate original offline_battle panel also exists. | Release hide removed; list population is no longer internal-only. OnBtnSelectMap and local engine code are otherwise inherited. | No login server needed by the observed no-player local-combat branch. Full engine/startup/resource availability and incidental network calls were not verified. | High for static path; playability and all-mode coverage untested. |
| Online battle setup | `game_hall/connect_combat.py`; gcore notification and visual loading modules | Requires player, supplied combat destination/name, gate connection and battle data; original loading/notification system creates the match environment. | Sets enter_hall_status after connection success; adds Tianmu member data, notification IDs and cosmetic loading support. | Successful online combat transport and match state still needed. Cosmetic activation/notification services add feature-level dependencies. | High for connection and narrow edits; full combat exchange out of scope. |

## Source anchors

- Launch: [main_game, e24e9435.py:308-403](../../recovered-client/original/py/e24e9435.py#L308). Entity registration appears at 202-222.
- Discovery: [login_stage, 76eb299e.py:322-378 and 439-469](../../recovered-client/original/py/76eb299e.py#L358). Endpoint configuration is [url_consts, 886bd78e.py:19-30](../../recovered-client/original/py/886bd78e.py#L19).
- Ordinary entry checks versus local selection: [revival login_main, c58a65d3.py:263-339 and 441-465](../../recovered-client/revival/py/c58a65d3.py#L263).
- Gate boundary: [login_stage:1070-1097](../../recovered-client/original/py/76eb299e.py#L1070). Failure/reply handlers follow at 1118 and 1166.
- Entity dictionary boundary: [AsioUdpGateClient, 2a773c5f.py:371-402](../../recovered-client/original/py/2a773c5f.py#L371). Entity promotion order is a Phase 4 question.
- Account login: [AccountAvatar, 70d9efcf.py:23-28](../../recovered-client/original/py/70d9efcf.py#L23); [AccountLogic, d25f6b0e.py:22-67](../../recovered-client/original/py/d25f6b0e.py#L22).
- Profile components: [PlayerAvatar, 13631d22.py:39-141](../../recovered-client/original/py/13631d22.py#L39).
- Player-to-hall bridge and follow-up requests: [player_event_logic, 95165a50.py:30-51](../../recovered-client/original/py/95165a50.py#L30).
- Hall UI and coroutine: [hall_main, cc60d163.py:27-51 and 107-125](../../recovered-client/original/py/cc60d163.py#L27); [player_hall_logic, dc47ce79.py:45-90](../../recovered-client/original/py/dc47ce79.py#L45).
- Match requests/local callback: [player_match_logic, 02e972b5.py:123-135 and 347-361](../../recovered-client/original/py/02e972b5.py#L123).
- Direct local initialization/defaults: [visual_main, f3ff2e5c.py:35-167](../../recovered-client/original/py/f3ff2e5c.py#L35); local versus network notification dispatch: [notify_manager, 85a212ac.py:162-178](../../recovered-client/original/py/85a212ac.py#L162).
- Online combat connect: [revival connect_combat, a64e78ad.py:97-124](../../recovered-client/revival/py/a64e78ad.py#L97).

## Known limits and next step

Source grammar validation and text diff reconstruction cannot prove that every decompiled branch is behaviorally equivalent to native bytecode. The login_main adaptation preserves documented unusual control flow and is explicitly identified in [the recovery report](../../recovered-client/REPORT.md); no recovered code was run to test it.

The evidence supports beginning a narrow Phase 4 login communication trace, starting at `login_stage.ConnectGate` line 1070 and the called `AsioUdpGateClient.start_game` line 90. It does not support claiming a working offline APK, successful online login, a complete profile contract or a fully reconstructed lobby/practice protocol. [phase4_targets.json](phase4_targets.json) lists the functions to investigate next; no such reconstruction was started in Phase 3.
