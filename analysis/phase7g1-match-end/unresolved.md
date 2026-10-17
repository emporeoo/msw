# Phase 7G-1 unresolved gates

- **Independently reviewed: SOUND WITH REQUIRED FIXES, all fixes applied** (see
  `FINAL_REVIEW.md` and the REPORT closure section). The owner manually handled
  policy prompts. Attempt 4 confirms authentic surrender, 236/237/230,
  OVER/shutdown, direct-230 results, normal hall return and fresh second combat.
  See `live_proof.json`.
- **Capture limit:** the client closed combat TCP 48.641 ms after the OVER report,
  so live no-output evidence covers only that connected window. The only post-OVER
  input was a non-gameplay opcode 1800 voice-state notify, recorded unapplied.
  Rejection of movement/attack input after OVER and the internal freeze guards are
  source/test tier. Shutdown completed live through the socket-closed pending timer.
  No periodic full combat snapshots were emitted after OVER.
- **Second-match screenshot:** proves second-combat entry only; it was captured
  7.777 s after the proof gateway stopped. Six server-side healthy seconds come from
  `second-match-healthy.json`.
- **Production capture boundary (carried):** the production gateway still closes
  `entry`/`sync`/`move` combat after 180 s, before surrender unlocks at 428 s. The
  live proof used the phase-local driver's 1800-second duration. Not changed here.
- **Paired lost-hall teardown:** the review's R1 defect is repaired and covered by
  source/tests; paired match end remains without two-client live evidence.
- **Cosmetic UI, not settlement:** the award panel's 46.73% is the original
  MVPFakeProto/random fallback; Coin Collector is chosen by
  `game_over_award_new.SetBattleAch`'s contribution ranking.
  Neither proves measured ranking, progression or an authoritative award.
- **CONFIRMED source correction:** normal results use 230's `GameOverInfo` directly.
  The continuation prompt corrects acceptance accordingly. No hall result query
  occurred naturally. The reconnect recovery/detail handler remains tested only;
  reconnect is excluded. Do not promote that to a live query claim or inject it.
- **INFERRED/project policy:** bound online human-only eligibility reconstructs an
  unrecovered external `IsPlayerOffline` service. The source freezes the electorate
  at suggestion; a disconnect afterwards waits for the original timeout.
- **UNKNOWN:** external coroutine wake frequency and simultaneous timer ordering.
  The development timer uses logical deadline catch-up; this is explicitly not
  proof of the original scheduler. Only pending match-end timing moved forward.
- **Protocol limitation:** 512 has neither a vote ID nor a timestamp. Old-session
  ownership and closed-vote requests are checked. A stale decision during a later
  open vote on the same ordered TCP session is not distinguishable on the wire.
- **Review non-blocking (carried):** hall `LeaveCombatGame`/`GetCombatGameOverInfo`
  outside an ended match raise and drop the hall connection (reachable on
  reconnect-failure paths); score 2.2 is valid only while k/d/a and resources are
  zero. See `FINAL_REVIEW.md` N1-N7.
- **Carried:** N1, F2, F4, UDP/KCP, reconnect, D1-D3/door-68 geometry/fresh dynamic
  registry, full fog/AOI and concurrent production matches remain outside scope.
  SendGameLoaded has a tested project callback and bounded results/return live
  closure, while original external callback parity remains unknown.
- Original dedicated-server and hall-service parity remain UNKNOWN.
