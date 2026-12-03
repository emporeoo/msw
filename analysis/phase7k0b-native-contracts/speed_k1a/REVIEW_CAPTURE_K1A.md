# Independent post-capture review: speed oracle

2026-10-24. Same separate read-only reviewer. No edits, device, ADB, DB or native work.

Verdict: **SOUND WITHIN MEASURED BOUNDS, with report wording to fix** (applied in REPORT.md).

1. CONFIRMED: capture binds to frozen inputs and staged overlay (`check` passes; frozen
   54e7de7d…d9ef and observer.nxs a5503bf8…67af recomputed; `after/` copy identical).
2. CONFIRMED: 88 rows, no errors, run_env 0, native hash; max axis error 0 over 2×4840
   positions; repetitions identical; log line 377 `PHASE7K1A_SPEED_ORACLE_DONE 88 0`.
3. CONFIRMED: SetSpeed 81/81 and SetParentTile 4/4 True per repetition.
4. INFERRED wording: "GX candidate on the measured fixtures" is the right label; the test
   discriminates (constant-36 differs in 28/44). Required: (a) CONFIRMED only on the 44
   fixtures; (b) list SetNoObstacle, classes, steering/walkable 999, fresh mapper, 34.5;
   (c) state the consumer domain explicitly (StaticMapper with final rounded speed; not
   SpeedSpecialModify, AI/soldier, dynamic collisions); (d) floor and wall-sliding sampling.
5. CONFIRMED: restoration consistent (113 documents, neox identical, packages, removed files
   within allowlist, MuMu running before/after, ADB off before/after). Freeze-before-device
   ordering is INFERRED from file times plus hash binding. A second device `emulator-5554`
   was listed; every helper command targeted `127.0.0.1:16384`.

No native contract, GB bound or milestone approved by the reviewer.
