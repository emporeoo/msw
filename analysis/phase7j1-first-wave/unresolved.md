# Phase 7J-1 unresolved items at implementation handoff

2026-10-20. Full 24-soldier first wave implemented. No item below reduces that objective
or creates an approval gate. Tiers and precise residuals are documented in REPORT.md.

| ID | Question | Tier now | Resolution path in 7J-1 |
|---|---|---|---|
| U1 | Full mid routes | CONFIRMED native detours; F1 arithmetic INFERRED | Both factions complete. F1 max residual 0.000030517578125; packed own records exact. No 16-unit fallback. |
| U2 | Native chase | Measured; bounded reproduction INFERRED | Eight-unit gap, 300 ms moving repath; centered stationary residual 2; moving maxima 9.252026280140187 and 6.018140848639504. Native grid/crowding excluded. |
| U3 | CheckMoveLocation | CONFIRMED | Successful PREPARE integer 1; two exact move-to replays. Both distance arguments retain requested point. |
| U4 | Trigger edges | INFERRED | 100 ms polling; building model radius subtracted to allow melee approach/cast. Other edges center distance. Real-grid tower damage test passes. Native physics UNKNOWN. |
| U5 | Faction sight | Lifecycle CONFIRMED; geometry INFERRED | Radius model, refresh/fade 100/350 ms. Full rasterization, height and fog UNKNOWN. |
| U6 | Record order | CONFIRMED bounded oracle | Command issue order versus AddUnit update order reproduced. Wider native pool behaviour UNKNOWN. |
| U7 | Crowding/push-out | UNKNOWN | Outside 7J-1; units may overlap. |
| U8 | Guided flight | INFERRED | Straight-line core bullet; source callback survives caster death. Native RemoveUnit bullet side effects UNKNOWN. |
| U9 | Cooldown/anim rate | CONFIRMED source | Derived/tested: melee 800 ms at rate 1000/900; ranged 1499 ms at rate 1. |
| U10 | Hidden enemy reveal | CONFIRMED original client | AOI-enter/current-state and subsequent visible motion pass. Final acceptance records own measured results. |
| U11 | Active hero sight | CONFIRMED source | 135 for the supported five-hero roster, extracted as data. |
| U12 | Old runner HEAD lock | Resolved | New runner at owner HEAD 7810efd verifies old contracts without executing obsolete HEAD lock. Old bytes unchanged. |
| U13 | Stale canonical commit status | Resolved at completion | Owner committed 7J-0 at 7810efd; HANDOFF/ROADMAP corrected. |
| U14 | Dedicated-server behaviour | UNKNOWN | Never claimed. |

The single-wave cap, later scaling/enhance, special soldiers and continuous waves remain
7J-2. Computer hero AI remains 7M; stationary computer heroes are valid targets and
reward recipients now. Hero kit, jungle, full sight, reconnect, UDP/KCP, N1/F2/F4 and
D1-D3 remain outside scope. No accepted tolerance, test, golden or seal was relaxed.
