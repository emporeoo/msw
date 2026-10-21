# Original-client continuous-wave procedure

Three completed sessions and their results are recorded in REPORT.md. Every new
run needs its own backup, observer epoch, output directory and restoration record. Raw logs, screenshots,
credentials, account-registry values and videos stay in ignored `private/`.

1. Record the retained database/service entry state and row/migration fingerprints.
   Start the retained database if stopped, without reset. Confirm ports 22104 and
   22105 are free. Connect MuMu with `adb connect 127.0.0.1:16384`.
2. Set `$env:PHASE7J2_SESSION='completion-client0'` with a fresh suffix for each
   attempt. Run `.venv\Scripts\python.exe
   analysis/phase7j2-continuous-waves/live/device_session.py backup`. It checks the
   installed ARM64 hash and saves documents, configs and package hashes privately.
   Place the already retained original account-registry value, byte-for-byte, in
   `private/completion-client0/account-registry.txt`. The accepted 7J-1 session has
   that private value. Do not create or change a guest credential.
3. Run the same helper with `observer`, then `stage`. The new observer tracks all
   16 soldier ids, full 245 mods and 261 updates. Every wrapped receiver and movement
   handler calls the original method. It never assigns client gameplay state or
   synthesizes traffic. The established reversible overlay infrastructure generates
   a server list pointing to `<LAN_IPV4>:22104`; verify its configured IP privately and use that host address.
4. In a hidden background process start the phase-local driver:

   ```powershell
   .venv\Scripts\python.exe analysis/phase7j2-continuous-waves/live_driver_continuous.py --out analysis/phase7j2-continuous-waves/private/live/attempt-1 --bind <LAN_IPV4> --waves --session completion-client0
   ```

   The driver uses `hall.wave_schedule='continuous'`. Its gateway extends the combat
   capture window to 900 seconds once per allocation. The production 180-second
   boundary stays unchanged. Only the initial human position is staged, by default
   `(-320,-350)`. No soldier, level, stat, reward or visibility entitlement is staged.
5. Run `device_session.py launch`. Start `live/enter_ui.py RUN` and
   `live/select_ui.py RUN` using their real Android button inputs. Inspect screenshots
   if an established coordinate no longer hits the intended UI control. Do not loop
   through arbitrary login or account choices. The proof watcher releases gateway
   login gates only after the original client logs prove each accepted guest step.
6. Once gameplay starts, run `live/clock_bracket.py RUN/clock-calibration.json` and
   start `live/record_continuous.py RUN --duration 480` in a hidden background process.
   Android screenrecord has a 180-second maximum per segment; each segment is pulled,
   hash-verified and removed before the next starts. The segment boundaries have
   disclosed recording gaps. Capture extra screenshots using `live/ui_action.py`.
7. Use real rocker and attack inputs. Keep the view on a lane through waves 0, 1 and
   2 (8, 38 and 68 seconds). Obtain a human last hit on a level-1 or later soldier,
   then keep the match running through at least 340 seconds. Preserve the complete
   server `events.jsonl`, per-frame `server-wave.jsonl` and original runtime log.
   Screenshots around 308-312 seconds must show the first siege model. Observer
   samples must confirm its model and movement; the full 245 mods, once-only 472,
   and level-10 WALK speed 2240 are evaluated separately.
8. Before the desired super wave, write a single control file in RUN:

   ```json
   {"unit_id": 4068, "not_before_tick": 170000}
   ```

   Name it `stage-enemy-tier3.json`. The only permitted unit ids are faction-2
   tier-3 towers 4068 (top), 4061 (mid), 4074 (bottom). The driver sets only that
   tower's HP to zero and calls production `TowerCombat._destroy_tower`, which
   calls `BuildingEntities.kill_tower` and the production death subscribers. Its
   `proof-*-staged-tier3.json` discloses the tick and old HP. The first melee of
   the next firing in that lane must become super, permanently. Film the model-7
   soldier walking and attacking. This stages a tower death, never a soldier spawn.
9. After tick 428000 open the original settings and use surrender, including its
   original confirmation UI. Record the server-accepted original 511/512 inputs,
   230 receiver, results panel, hall return, and a real fresh PvE Easy re-queue.
   Re-run selection for the second generation. Keep it running through its first
   level-0 wave. The driver records distinct engine/allocator/end objects and old
   engine closure. Test two-session/stale-clock paths at integration tier separately.
10. Pull the original runtime log to `RUN/client-runtime.txt` before force-stop.
    Inspect the video/screenshots and write a private `video-review.json` identifying
    the evidence hashes/timestamps for `siege_rendered`, `super_rendered`,
    `results_rendered` and `hall_return`. Set a boolean true only after viewing the
    original client. The evaluator requires these visual reviews for LW3/LW5/LW6.
11. Put `STOP` in RUN, wait for graceful driver exit and screenrecord verification,
    then run `device_session.py cleanup attempt-1`. It restores every original
    document/config and neox.xml, compares packages/NPKs and the guest, removes
    overlays and writes `live/device_integrity-attempt-1.json`. Confirm both gateway
    ports are free. Compare retained DB rows/migration fingerprints and restore its
    entry running/stopped state. Record service checks in a separate sanitized JSON
    with booleans `db_rows_unchanged`, `db_migrations_unchanged`,
    `db_entry_state_restored`, `gateways_stopped`, `ports_free`.
12. Evaluate without touching the device:

    ```powershell
    .venv\Scripts\python.exe analysis/phase7j2-continuous-waves/evaluate_live_continuous.py RUN attempt-1 --integrity analysis/phase7j2-continuous-waves/live/device_integrity-attempt-1.json --services SERVICES_JSON
    ```

    The result is a fresh phase-local `live-acceptance-attempt-1.json`. A false or
    absent live gate stays false. In particular, LW5 integration proof does not
    substitute for a missing original-client super proof. LW1 delivery outliers
    retain their calibrated interval and matching bytes; never refit the clock.

Known limits: sight, building-trigger edges and missile flight remain INFERRED;
native crowding is UNKNOWN. Original dedicated-server parity is never claimed.
