# Highest-signal changes

Source references below use published blob filenames because those are the preserved artifacts. Logical module identity is proven by [file_mapping.json](file_mapping.json). Facts describe recovered source; intended purpose is inference unless explicitly stated otherwise. Matching Taiwan base sources were not supplied, so attribution to a revival author is unresolved.

## 1. Login UI: expose the existing offline map selector

Module: `game_ui/dialog/login/login_main.py`, `c58a65d3.bin`. [Full diff](diffs/c58a65d3.diff).

**Original:** `InitUI` initially sets the offline button visible when `not switches.IS_APP_STORE`, then hides it on builds whose version does not start with `inner`. `InitOfflineModeList` builds the list only inside the `inner` test. [Original source](../../recovered-client/original/py/c58a65d3.py#L96), particularly lines 120-121 and 449-468.

**Revival:** the later hide is absent. The build-version call remains as recovery-generated `_msw_retained_867`, with no button-hide block. The `inner` test in `InitOfflineModeList` has an empty body, and the list-building code follows unconditionally. It still selects MatchIdProto IDs greater than `TRIAL`, moves `TRIAL_TEST` to the front and binds each map button to `OnBtnSelectMap`. [Revival source](../../recovered-client/revival/py/c58a65d3.py#L120), lines 441-465. This is two functional gate removals, not a new offline implementation.

**Likely purpose:** allow release users to select built-in local modes without going through online authentication. High confidence for this functional effect; authorship is unknown.

**Server relevance:** `OnBtnOfflineModeClicked` only toggles the selector. `OnBtnSelectMap` sets `genv.is_offline_mode = True` and calls `gvisual.visual_main.StartLocalGame`. The ordinary `ButtonEnterGame` branch still checks channel/account state, agreement, expired session, overseas location and server selection, then calls `login_stage.TryConnectServer`. [Revival lines 199-203, 263-339](../../recovered-client/revival/py/c58a65d3.py#L263).

The unchanged app-store visibility condition remains. The menu is not proof that every listed map works or that all engine/assets/SDK startup requirements are satisfied. The `_msw_retained_867` variable and `pass` represent documented noncanonical bytecode recovery, not original author syntax: [recovery report](../../recovered-client/REPORT.md).

## 2. Existing local engine path explains the offline result

This is contextual original code, not an overlay change: `gvisual/visual_main.py`, `f3ff2e5c.bin`. [StartLocalGame:35](../../recovered-client/original/py/f3ff2e5c.py#L35).

**Original:** when no combat_info is supplied, it creates a map GUID, a player GUID if no player exists, faction slots and a minimal combat_info dictionary from MatchIdProto/MapInfoProto/MapRuleProto. The normal local branch initializes `core_env` with `is_sync_mode=False`, creates `EGameType.LOCAL`, and initializes nonsync visual state. Player data uses a newbie name, icon 0, no frame and an empty avatar when no online player exists. Lines 60-116 contain these branches.

**Revival:** this module is absent from the overlay. The changed login UI points directly into this existing path. Under the additive overlay model it uses original code; installed loader resolution was not runtime-tested.

**Likely purpose:** expose a latent local simulation path. This is stronger evidence than a hypothesis that the revival fakes server login.

**Server relevance:** lines 156-157 call `NotifyServer('NotifyPlayerData', ...)` and `NotifyServer('NotifyPlayerLogin', ...)`, but original [notify_manager.py:162-178](../../recovered-client/original/py/85a212ac.py#L162) dispatches locally when not in sync mode. The named “Server” method therefore does not by itself imply a network send. `CallServerMethod('StartLocalGame', {})` occurs only if `genv.player` exists, at lines 158-159. The offline entry can avoid this condition. Other startup calls or telemetry were not exhaustively ruled out.

`LeaveGameOverUI` sends offline users to login, not a fabricated lobby, at lines 194-207. The original `login/offline_battle.py` also has direct local choices 316 and 315; it is absent from the overlay. `switches.ENABLE_OFFLINE_BATTLE` remains False at revival line 283, so this patch is not enabling that separate connection-error fallback switch.

## 3. Combat connection: mark hall entry after actual connection success

Module: `game_hall/connect_combat.py`, `a64e78ad.bin`. [Diff](diffs/a64e78ad.diff), [revival source:113-124](../../recovered-client/revival/py/a64e78ad.py#L113).

**Original:** the connection-success callback sets KCP timing, unregisters itself, starts recording and closes the waiting circle. Gate creation still needs a player, combat name, destination and `start_game(10, combat_name, genv.player.id, udid)`.

**Revival:** appends `genv.player.enter_hall_status = both.consts.EEnterHallStatus.ENTERED` after those operations. This is the only source-body change in the module.

**Likely purpose:** correct or synchronize player UI/state readiness when entering combat. Medium confidence; no downstream effect was proven. The change happens only after the existing success callback, not instead of connection establishment.

**Server relevance:** online combat still requires a successful gate connection and a player identity. Failure/retry, TCP/KCP fallback and reply handling remain. A future backend cannot replace this with a UI-only success assumption.

## 4. Loading switches and cosmetic scene support

Modules: `switches.py` (`9a11f3f6`), `gvisual/visuals/load_visual.py` (`2fbec080`), `load_step/load_scene_step.py` (`9f201d5a`), `scene_visual.py` (`822fa16d`), `gcore/notifys/game_notify.py` (`b5abcd99`).

**Original:** selection-stage preloading is enabled; the battle scene becomes active during scene loading. [Switch diff](diffs/9a11f3f6.diff).

**Revival:** `SELECT_STAGE_LOADING` becomes False; `USE_TIANMU` and `BLOCK_LOADING` are added with False defaults. `SelectStagePreloading` calls `PrepareTianmu` before its early return. The load loop can yield while `BLOCK_LOADING` is true. The new `USE_TIANMU` branch loads without immediately selecting the normal camera/scene; `SceneVisual.DoActivate` activates the normal battle scene and UI later. Rebuild loading marks `is_reconnecting = True`. [Load diff](diffs/2fbec080.diff), [scene-step diff](diffs/9f201d5a.diff), [scene diff](diffs/822fa16d.diff), [rebuild diff](diffs/b5abcd99.diff).

**Likely purpose:** support a separate cosmetic loading scene and adjust preloading/reconnect behavior. Medium confidence for why preloading is disabled; no evidence that it disables authentication or network validation. `BLOCK_LOADING` is false by default, so the added loop is not automatically active.

**Server relevance:** loading presentation does not replace online match creation. Cosmetic state can add optional data/notifications; actual startup and loading completion still need investigation for online play.

## 5. Tianmu feature: player data and new server-facing methods

Modules: `mb/components/player_prepare_logic.py` (`bcbb993d`), `player_bag_logic.py` (`1dc851e7`), `game_ui/dialog/prepare/personal_custom/tianmu.py` (new `537f7166`). [Prepare diff](diffs/bcbb993d.diff), [bag diff](diffs/1dc851e7.diff).

**Original:** preparation data has other cosmetic ownership/selection structures and ordinary server callbacks. It has no Tianmu field in this supplied original.

**Revival:** adds `tianmu_data = {}` and loads it with `base_data.get('tianmu_data', {})`. Activation uses `self.server.ActivateTianmuId` or `ActivateTianmuForHero`; deactivation calls `DeactivateTianmuId`. `ActivateTianmuCb` checks error code and replaces local state with returned data. Bag use callbacks also receive Tianmu data, and ownership checks consult existing player/buff structures. [Revival player_prepare_logic:24,39,403-436](../../recovered-client/revival/py/bcbb993d.py#L403).

**Likely purpose:** integrate a cosmetic feature from another build. High confidence for feature role; provenance and authorship unverified. Empty initial dictionaries are normal component defaults, not evidence of a fabricated authenticated profile.

**Server relevance:** a full backend supporting this feature would need persistent ownership/selection and activation responses. It could be postponed for a minimal login slice, but only after tracing actual UI expectations. The code does not locally grant all cosmetics or fake activation success.

## 6. Tianmu feature: notifications and combat-member schema

Modules: `both/opcode.py` (`2268c82d`), `both/consts.py` (`d52f40e4`), `gcore/entities/combat_member.py` (`7bb86ac7`), `gcore/notifys/visual_notify.py` (`85d433af`), new `tianmu_ui.py` (`bcdae32b`) and `tianmu_ctrl.py` (`b808aa71`).

**Original:** these notification IDs and Tianmu combat-member fields are absent.

**Revival:** adds notification IDs 419/420/421 for launch/show/stop, `tianmu_data` key 74 in COMBAT_MEMBER_MAP, cosmetic packing/unpacking and member cooldown state. NotifyPlayerData reads `player_data.get('tianmu_data', None)`. The launch handler locks a faction's members, broadcasts show, waits `TIANMU_SEND_CD`, restores availability and broadcasts stop. The UI sends through the existing NotifyServer route. [Opcode diff](diffs/2268c82d.diff), [const diff](diffs/d52f40e4.diff), [member diff](diffs/7bb86ac7.diff), [notify diff](diffs/85d433af.diff).

**Likely purpose:** synchronize loading-screen cosmetic effects using the existing simulation/notification system. High confidence. These are new message names/schema entries, not mocked RPC responses.

**Server relevance:** the notification manager selects local versus network dispatch according to sync mode. Online cosmetic synchronization may need these IDs/state; local simulation can use the existing local branch. The IDs alone are not a complete wire protocol, and no packet formats were reconstructed here.

## 7. Fake loading is a preview, not fake matchmaking

New `game_ui/dialog/prepare/personal_custom/prepare_fake_loading.py`, `b9f838e5.bin`, with new UI helpers in `game_ui/ui_util.py`, `dbca6659.bin`. [New-file diff](diffs/b9f838e5.diff), [UI helper diff](diffs/dbca6659.diff).

**Original:** no script has this virtual path, and the added loading-card helper functions are absent.

**Revival:** the preview is opened by the Tianmu customization button with cosmetic/hero/skin IDs. Its `InitUI` builds ten cards from a fixed list, substitutes the chosen hero/skin, assigns placeholder names and renders the selected effect. The helper initializes blank/default display fields if no player is supplied. The script has no call that creates a battle, accepts a login, or emits a match-success result. It still reads current player data and may save a `tianmu_guide` flag through `set_local_data_need_server_save`. [Source:69-95 and 156-169](../../recovered-client/revival/py/b9f838e5.py#L69).

**Likely purpose:** let a player preview cosmetic loading effects. High confidence. Treating “fake” in the filename as fake backend evidence would be incorrect.

**Server relevance:** display placeholders do not supply a persistent profile or matchmaking service. Guide persistence may still depend on the ordinary player/server machinery.

## 8. Lobby/profile changes retain server dependence

**Original:** hall UI creation constructs a HallUI. Hall scenes require `genv.player`. Friend application sends a request with a player and hall stub.

**Revival:** `UIController.GotoUi` adds `self.new_hero_display_list = []` while constructing hall UI ([gui diff](diffs/077c2662.diff)); hall scene removes `STOP_CHUNJIE_SCENE` audio posting ([hall_scene diff](diffs/bf5a3575.diff)); hero display switches to immediate idle transition and a short coroutine delay ([hero diff](diffs/c5887080.diff)); hall buffs display Tianmu duration/count ([buff diff](diffs/01492df5.diff)). Friend application now logs `UnvalidHallStub` if a non-AI GUID lacks a hall stub, otherwise retaining SendFriendApply ([friend diff](diffs/c69b0c7a.diff)).

**Likely purpose:** UI/feature fixes and a guard against invalid social routing. Medium to high confidence for the narrow code effect. No evidence of direct unauthenticated lobby construction or synthetic friends.

**Server relevance:** core player creation, EventOnPlayerLogin and hall entry remain in original modules absent from the overlay. [player_event_logic.py:30-51](../../recovered-client/original/py/95165a50.py#L30) enters hall then initiates profile/social/task requests. A real lobby will still need player data and follow-up responses.

## 9. Login metadata and version checks are updated, not bypassed

`both/device_info.py` and `game_hall/device_util.py` add OAID packing and SDK lookup, with empty fallback. [Device diff](diffs/50de4c03.diff), [SDK lookup diff](diffs/74c30b8a.diff). Original AccountLogic.login still includes packed device data in TryLoginGame auth. This is metadata extension, not proof of fake auth.

`both/data/data_components/versions_ctrl_comp.py` changes release thresholds from zero tuples to nonzero versions, for example global Android `(3, 23, 1319)` and Taiwan Android `(3, 23, 1303)`. [Diff](diffs/778c272d.diff). Likely purpose is package-version policy from the different build. It strengthens/restores threshold values in this comparison instead of hardcoding login success.

## 10. Matchmaking, transport and debug false positives

`both/data/data_components/match_comp.py` only changes tower-defense predicates from truthiness to explicit `None` checks. An empty but existing proto now counts as a tower-defense entry. [Diff](diffs/48d8b91c.diff). There is no local queue or fake match response here.

`mb/components/player_match_logic.py` is absent from the overlay. Its `DoRequestMatch` still calls `CallServerMethod('RequestMatch', ...)`; server callbacks provide results, confirmation and local-combat handoff. A local battle started from a logged-in lobby is therefore a different route from direct login-screen offline entry. [Source:123-135 and 347-361](../../recovered-client/original/py/02e972b5.py#L123).

`gcore/check_func_call.py` adds only a guard that returns if `time.time.__name__ == 'hook_time'`; it avoids duplicate wrapping. [Diff](diffs/669510c8.diff). Existing GM button visibility remains `switches.IS_DEBUG`, and its mirror action is unchanged in login_main. No new general debug-entry bypass was found.

`game_share/quality_setting.py` and `both/consts3.py` add iOS frame timing support for named devices, including a TypeError fallback. [Diff](diffs/b33fae12.diff). Gameplay spell and equipment changes are low priority for a login-to-lobby backend investigation; their addition does not explain backend independence.

## Important unchanged or absent boundaries

Absent from the overlay: `main_game.py`, `game_hall/login_stage.py`, `game_hall/channel_util.py`, `both/url_consts.py`, `both/data/http_data.py`, `mbengine/client/AsioUdpGateClient.py`, `mbengine/client/ServerProxy.py`, `mb/entities/account_avatar_class.py`, `mb/components/account_login_logic.py`, `mb/entities/player_avatar_class.py`, `mb/components/player_event_logic.py`, `game_hall/hall_main.py`, `mb/components/player_hall_logic.py`, `mb/components/player_match_logic.py`, `gvisual/visual_main.py`, `gcore/bases/notify_manager.py` and the separate offline_battle UI scripts.

This means they have no replacement script in these 988 inputs. It is not a claim that native code or installation-time configuration is unchanged. Their original source was sampled only to establish relevant dependencies and Phase 4 entry points. [behavior_map.md](behavior_map.md) and [phase4_targets.json](phase4_targets.json) record the boundaries to trace next.
