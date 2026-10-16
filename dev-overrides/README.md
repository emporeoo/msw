# Phase 5A development overrides

Phase 7B adds `prepare.py combat-observe`, extending match-observe with read-only
combat connect-reply and service-call names/routing observations. It changes no
combat parameters, FSM, encryption or compression flags. Use
analysis/phase7b-combat-login/device_session.py for fresh backup, staging, capture
and verified restore. The dedicated gateway stops at PlayerLoginCombat; no client
archive/native patch or combat bootstrap is added.

Phase6C adds `prepare.py practice-observe`, retaining the proven guest/login/hall
hooks and adding a read-only practice observer. It wraps original local entry,
leave and NotifyServer calls and samples stage, roster, loading/game state,
public availability, hero position and connection state. It assigns no hero,
room, match, preparation, success callback, FSM or internal-build flag. The
visible original Hero Training entry is used with real ADB input. The historical
revival login map selector remains unused. Stage/capture/restore/hash commands
are in analysis/phase6c-practice/device_session.py; raw evidence remains private.
See analysis/phase6c-practice/REPORT.md for control and teardown proof.

Phase 6B adds `prepare.py persistent-hall`. It includes the existing hall
observer and a project-owned guest observer. The latter reads only
`Documents/project-guest-v1` and logs its SHA256 alongside the current original
gate device ID before `_connect_server`; it changes no RPC argument. A read-only
PlayerAvatar init wrapper also records the accepted minimal profile. The raw
credential is never logged. The backend's trusted ADB adapter creates/reads the
dedicated credential, which remains on the device across restarts and cleanup.
All staged NXS/config/server-list changes are removed afterward. No proprietary
archive/native file or SDK identity is modified. This is one-client local
development association, not an internet authentication service.
See analysis/phase6b-persistence/identity_flow.md and device_session.py.

Phase 6A adds `prepare.py hall-observe`. It retains the proven login hooks and
adds read-only hall samples after original hall_main.Start, original activity,
pong/time callback logs, and outgoing method names/source stacks. No FSM, UI,
timer retry, activity data or SDK credential is assigned by the new observer.
The sampler's own timer begins only after HallEnv exists. See
analysis/phase6a-hall-bootstrap/device_session.py for fresh backup, stage and
verified cleanup. Normal client extension downloads are preserved with hashes;
all pre-existing document/config/package bytes are restored or verified intact.

`prepare.py login-success` adds observation-only wrappers around original
EventOnPlayerLogin, OnLoginSucc, hall_main.Start and GotoUi to the existing guarded
region/account/player observer. No player, FSM, UI or SDK value is assigned by
the new wrappers. In one live run, paired server creation/promotion reached
ONLINE, genv.player and HallUI. Original credentials remain absent, and local
account saving is skipped. See analysis/phase5-login-success/REPORT.md for proof
and verified restoration. No lobby request was answered.

Login completion adds `prepare.py login-observe`: the proven shutdown/dev-gate
continuation and account observers, an original `SetDefaultLocation(MAS=4)` call
at the guarded dev connection, and PlayerAvatar/success/hall observers. It assigns
no SDK identity or auth string. The default queue is restored from a fresh backup.
Player creation succeeded, but its original constructor requested `GetHallActs`
before promotion. Testing stopped at that lobby dataset boundary. No player
promotion or login success was observed. See analysis/login-completion/REPORT.md.

Phase 5D adds `prepare.py promotion-observe`. It includes the proven selection,
scoped shutdown continuation and creation observers, plus original promotion/
login/destroy/dispatch wrappers and actual SAUTH/region read logs. It assigns no
identity, auth string, region or account state. `release_promotion.py` verifies
the fresh original creation/proxy/sequence before releasing exactly one promotion.
The observed login routine activates the account then resets it because region
is 0. SDK SAUTH_JSON is present despite empty UID/UIN/SESSION. See
analysis/phase5d-become-player for the exact boundary and cleanup.

Phase 5C adds `prepare.py account-observe`. It includes the existing connect
observation plus wrappers that call the original AccountAvatar constructor,
init_from_dict and on_entity_creation. Gate create_entity logs raw arguments and
the entity registry, proxy owner/stub, sequence and global account/player state.
Class originals are retained across KCP fallback so the TCP gate does not nest
the wrappers. Runtime bytecode is logged in native opcode form, not normalized
CPython opcode form. No initialization value, registry or global is assigned by
the observation hooks. See analysis/phase5c-account-avatar.

Phase 5B adds `prepare.py observe`: the same scoped SDK continuation and gate
selection, plus read-only logs before/after `_connect_server` and `connect_reply`.
It reports converter flags, callback count and existing account/player presence.
The selected-row guard now validates server number and its exact gate pool,
because discovery refreshes can replace a row object during KCP fallback.
No session flags or reply semantics are changed. Use the gateway and results
documented in `server/dev_gateway/README.md` and `analysis/phase5b-connect-reply`.

Proven on the installed 3.23.1327 script runtime, ARM64 engine 3.23.0. The client
compiles only the newly authored source in `src`. Host tooling treats marshal and
recovered bytecode strictly as data. No recovered source is compiled or executed.

`game_hall/__init__` is empty in the installed base and absent from the updater.
The wrapper replaces this initializer, then hooks functions on modules the client
imports normally. It does not copy/rebuild those modules. No NPK writer is needed.

The existing NXS pipeline is used in reverse: Python 2.7 marshal containing a
small NeoX opcode wrapper -> reverse/XOR -> zlib -> historical rotor. The wrapper
calls the client's own `compile` and `EXEC_STMT` on project-owned source. The
builder checks its output with the existing decoder and marshal reader. The
opcode map originated in ARMv7 analysis; the harmless marker established these
specific wrapper opcodes also work on this ARM64 runtime.

## Prepare and stage

From `D:\projects\superwar`, connect ADB and stop MSW. Dismiss an outstanding
external Google chooser before stopping the client. Do not select a personal
Google account. Use the normal MAIN/LAUNCHER intent below; a bare component intent
can return to the emulator launcher without starting the game.

```powershell
adb connect 127.0.0.1:16384
$phase5Runtime = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb'
$phase5Docs = "$phase5Runtime/Documents"
adb -s 127.0.0.1:16384 shell am force-stop com.netease.g104na.gb
New-Item -ItemType Directory -Force dev-overrides/backups | Out-Null
adb -s 127.0.0.1:16384 pull "$phase5Runtime/neox.xml" dev-overrides/backups/neox.xml
adb -s 127.0.0.1:16384 pull $phase5Docs dev-overrides/backups/Documents
.\.venv\Scripts\python.exe dev-overrides/prepare.py marker
adb -s 127.0.0.1:16384 shell mkdir -p "$phase5Docs/dev-phase5a/script/game_hall"
adb -s 127.0.0.1:16384 push dev-overrides/generated/script/game_hall/__init__.nxs "$phase5Docs/dev-phase5a/script/game_hall/__init__.nxs"
adb -s 127.0.0.1:16384 push dev-overrides/generated/neox.xml "$phase5Runtime/neox.xml"
adb -s 127.0.0.1:16384 shell am start -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n com.netease.g104na.gb/.Launcher
```

Check that `Documents/dev-phase5a` and `server_list` are absent before staging. If
they exist, preserve them separately and adapt restoration. Never overwrite an
old backup with a staged config. `prepare.py` requires the exact original config
hash used in this experiment. Staging generated `.py` alone will not satisfy the
installed NpkImporter, which requests `.nxs` on `sys.path=['script']`.

Verify `PHASE5A_OVERRIDE_MARKER_20261014_A` in the runtime root's `log.txt` or
logcat. The document `engine.xml` experiment did not add a working loader; the
proven config is the loose **runtime root `neox.xml`**. APK/OBB and all NPKs stay
unchanged. The existing official updater and base loaders remain in place after
the new discrete loader.

After marker verification, stop the app, run `prepare.py unblock`, and push the
new NXS to the same location. Also push `generated/server_list` to
`Documents/server_list`. Start the existing passive probe before launching.
Use a fresh run directory under `analysis/live-transport/runs`. Its existing
checks were reused; no probe implementation changes were needed.

```powershell
.\.venv\Scripts\python.exe server/dev_gate_probe/probe.py --bind 192.168.1.42 --port 22104 --out analysis/live-transport/runs/client-NEW-RUN --duration 600 --traffic-origin live-client
```

Confirm `PHASE5A_ACTIVE_SERVER 950104` before connecting. Cancel Google login,
confirm the offered guest attempt, then dismiss the service-shutdown dialog.
Only error 10/code 1002 with empty SDK credentials enables the diagnostic guard.
Press Enter Game once and satisfy the ordinary agreement UI. Do not manually
force TCP, change session flags, or respond to KCP. The probe stops at the first
complete frame. Stop MSW immediately after capture.

## Restore

Check staged hashes against `generated/build.json` first. For the tested initial
state, `server_list` and `dev-phase5a` were absent. Restore the backed-up loose
config, remove only those test files, and remove the empty directories:

```powershell
adb -s 127.0.0.1:16384 shell am force-stop com.netease.g104na.gb
adb -s 127.0.0.1:16384 push dev-overrides/backups/neox.xml "$phase5Runtime/neox.xml"
adb -s 127.0.0.1:16384 shell rm "$phase5Docs/dev-phase5a/script/game_hall/__init__.nxs"
adb -s 127.0.0.1:16384 shell rmdir "$phase5Docs/dev-phase5a/script/game_hall" "$phase5Docs/dev-phase5a/script" "$phase5Docs/dev-phase5a"
adb -s 127.0.0.1:16384 shell rm "$phase5Docs/server_list"
```

Restore any pre-existing server list instead of deleting it. Back up and compare
normal client-generated document state as well: this experiment created
`localdata.before_login` for the agreement and changed `setup_config`. Both were
returned to their pre-test state after preservation. Confirm no port 22104
listeners remain. Raw logs/backups are ignored local artifacts; published
captures and reports are under `analysis/phase5a-unblock`.
