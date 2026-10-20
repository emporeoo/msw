# Phase 7J-0 completion

2026-10-20. **READY FOR OPUS REVIEW.** One server-controlled scripted 4039 soldier
visibly walks three segments and stops in the original Android client. This is source
reconstruction using the matched client ARM64 library as the native stand-in, not
proof of the unavailable dedicated server.

The owner's end-to-end authorization is recorded in
`OWNER_DECISIONS_ADDENDUM_v2.md`. It resolves the conflicting B1/sight requirements
without editing the frozen originals. Earlier reports, BLOCKED findings, scope files,
captures, diagnostics and pins remain historical evidence. The dated correction to
DeepSeek's count and waypoint findings remains `ERRATUM_SOL_2026-10-20.md`.

## Acceptance evidence

| Gate | Result and evidence |
|---|---|
| Revised B1 | All 11 native trajectories, including x/y/z/orientation and absence, and all 34 soldier-own WALK/STOP records reproduce exactly. Float32/source-used fields, packed integers, order and emission frames have zero differences. `movement-production-stage-b-2.json`; `replay_movement.py`. |
| Wire and authority | Source-shaped opcode 6 uses the existing match clock, lock, authoritative soldier state and faction journal. Independent byte-packing, ordering, isolation, refusal, death, OVER, teardown and moving attack-range tests pass. `STAGE_B_COMPLETION_2026-10-20.md`; 12 new tests. |
| Staged visibility | Actual receiver order is 245 create, faction-1 143 grant, opcode-6 AOI-enter then idle STOP. The server's later command produces three WALK records then final STOP. Five original `HandleAIMovement` calls and all seven observed notify calls complete. `live-proof-completion-1.json`. |
| Original client | 32 distinct intermediate moving positions span 3.401 s, across three segments. All 32 moving samples show `run`; 736 final stopped samples show `idle`. Final client position is 0.6603063 units from the intended endpoint, within the unchanged 1-unit criterion. Zero Python tracebacks, observer errors or receiver exceptions. |
| Visible proof | The 1600x900 original screen recording contains 600 frames over 19.975878 s. The red soldier visibly walks the three segments, changes direction and settles into idle. The complete movement is in the first eight seconds, with walking approximately 2.0-5.6 s. Original video and derived contact sheet remain ignored/private. |
| Regression | `tests-completion-final-2.json`: **826 run, 825 successful, N1 sole expected failure**. No failures, errors, skips, unexpected successes or new exclusions. All five EQ-1 goldens, 15 current 7I-2 scenarios and inherited component seals pass unchanged. |
| Preservation | All 1,886 protected historical paths and 96 prior public phase files remain unchanged. Exactly the two authorized existing production successors are exercised. Frozen source/tests/goldens/pins remain intact. |
| Restoration | Five fresh device sessions each restore the 113-document inventory, config, APK/OBB/native/NPKs and retained guest byte-identically. The proof video was hash-verified after pulling, then its sole temporary device file was removed. `live/device_integrity-completion-attempt-1.json` through `-5.json`; private `video-capture.json`. |
| Database/services | Two accounts, two players and migration rows match entry hashes. No reset. PostgreSQL returns to its stopped entry state; the gateway processes exit. `environment-completion-after-1.json`; `environment-service-completion-1.json`. |

## What changed

New `server/combat_gateway/ai_movement.py` implements the clear-segment 4039 mover and
explicit fixture entitlement. `combat_damage.py` initializes/removes/clears it;
`match_runtime.py` runs it before the human lanes and journals scoped opcode 6.
No other existing production file changed. No existing test, accepted golden or
historical pin was replaced. No production code automatically creates, grants or moves
the fixture. The analysis driver stages the original approved hero/fixture positions
and issues one path command. The player supplies no movement authority.

The final guard checks the shortcut created by nearest-point trimming as well as the
submitted segments. A synthetic blocked-cell counterexample verifies atomic refusal.
It adds no steering or pathfinding. Final production hashes are the v7 bytes used in
the successful live run and full regression; the final publication manifest adds
documentation and evidence without changing those production bytes.

The existing accepted 245 fixture creation remains intact. New visibility control and
movement use faction scopes. No unconditional movement broadcast, hardcoded native
transition frame, recorded-output lookup, tolerance relaxation, excluded native case,
client-controlled movement or fabricated packet was used.

## Visibility interpretation and explicit deferrals

CONFIRMED source: recovered `7d81771c.py:274-295` grants visibility through
`SetInSightFaction` and faction-scoped `NotifyUnitSight` 143. Client
`4734ca0b.py:593-597` applies the visual entitlement. `32acf5e0.py:171-247` packs player
faction records and discards neutral records before transmission;
`d2fcdf88.py:184-219` consumes opcode 6. The native entry transition requires AOI-enter
before a fresh WALK/STOP. This is the minimum source-supported fixture mechanism.

CONFIRMED existing native evidence: C8-near's frame-6 faction-1 AOI-enter plus fresh
WALK follows sight-mask assignment after the preceding full-grid refresh. C8-far
never acquires faction-1 eligibility and gets no faction-1 WALK/STOP. Faction-2 includes
the mover's own stream and, near only, the observer's entry/STOP. Native raw pool
observations, source-packed player-faction wire records and discarded neutral records
are distinct evidence tiers. Raw AOI path residue is not wire payload. Detailed ARM64
addresses, source configuration/default distinction and record counts remain in
`SIGHT_FINDINGS_2026-10-20.md` and `sight-evidence-final-2.json`.

The implemented entitlement deliberately does **not** compute native sight eligibility
or its refresh timing. Complete native sight-grid/AOI across observer configurations,
full C8 near/far faction-record parity, general visibility/leave/re-entry, minion AI
and waves remain deferred. The exact 11-case comparison covers trajectories and own
WALK/STOP only. It is not complete native record/sight parity. No additional native
differential was needed or run during this completion.

## Live setup attempts and limits

All attempts are retained, including unsuccessful setup. Attempt 1 entered local Hero
Training and cannot count as server proof. Attempt 2 requested unsupported regular
matchmaking mode 110 and was correctly refused. Attempt 3 reached PvE Easy online
selection but timed out before the UI action. Attempt 4 completed genuine UI selection
and verified visibility entry, but the read-only sample timer had fired once before
creation. No path command was issued in attempts 1-4.

The corrected observer reschedules its read-only sampler. Phase-local helpers press
the observed original guest/PvE Easy and selection controls; they do not assign client
gameplay/auth state or synthesize RPCs. Attempt 5 is the actual movement proof: one
server path command, no rocker/movement input, original receiver execution, video and
samples. The established SDK continuation and reversible observer overlay are disclosed;
the APK, native library, archives, original receiver and movement code are unchanged.

Only one live human is claimed. Independent faction-1 journal cursors, cross-match
isolation and negative paths are integration tier. Client interpolation is not compared
bitwise with server positions; native server-mode replay supplies exactness, while
live client samples supply visible-motion/stop acceptance. General dedicated-server
behavior remains UNKNOWN. All prior carried gates remain deferred.

The live phase hook's raw `tick` field is the previous `CombatDamage.tick`, since it
runs before combat advance. `LIVE_TRACE_CLOCK_ERRATUM_2026-10-20.md` preserves and
explains that label; the derived runtime labels are `tick + delta`. The actual
command-to-stop interval is 3667 ms. The raw trace is unchanged, and the independent
native replay and client sample clocks are unaffected.

No staging, commit or push was performed. Independent Opus review and owner Git actions
remain outstanding. Review starts at `COMPLETION_REVIEW_PACKAGE.md`.
