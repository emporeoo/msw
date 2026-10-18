# Phase 7G-2A unresolved items

CONFIRMED = read in accepted project code/tests or recovered source/data.
INFERRED = reconstruction policy. UNKNOWN = unresolved. Never original-server parity.

## CONFIRMED

* One `MatchRuntime` per match owns the only `FrameLoop`; sessions hold a cursor and
  drive by supplying time (`match_runtime.advance_to`, `gameplay_start.update`).
* A stale `now_ms` is a no-op; a time before the origin is rejected; a non-int is rejected.
* Up to five frames replay after a stall; the older backlog becomes one lag lump that
  advances the match clock, the match-end deadline and every phase accumulator; exactly
  one 235 is emitted.
* 500 ms phases 3 fires first at total 800 (accumulated 534) and the 1000 ms phase at
  total 1000 on a frame-by-frame drive; both are reserved and emit nothing.
* OVER freezes lanes, lifecycle, combat, phases and 235; the shutdown deadline still
  completes at `>=` after combat TCP closed.
* `flush` sends outside `PairedMatch.lock`; no socket write happens under the paired or
  match lock; the 256-frame failure policy and delivery order are unchanged.
* The peer `ending` write happens on the peer's owner thread inside its inbox callback.
* Movement input is applied under the match lock.
* All 15 golden scenarios reproduce the sealed pre-change bytes exactly.
* 528 tests run: 527 pass, N1 the only expected failure, no errors/skips/unexpected successes.
* A generated frame's bytes are immutable; a later lane-position write cannot change them.
* One accepted test was superseded with owner authorization; its original bytes and hash
  are preserved and the hash-chain update touched only the entries that had to move.
* No salary, EXP, level-up, regen or spell-point behaviour exists.

## INFERRED

* Lane position in the frame order (movement before lifecycle) and match-end timers at
  frame start, per SCOPING §6.3.
* The lag-lump model and the monotonic no-op rule.
* A lane's intro-layer notification carries its position **at the match frame**; the owner
  accepted this semantics and authorized the superseded test premise.
* Keeping the 235 at its accepted intra-update position (frame output, then match-end
  output) rather than the source's later detailed order; that move is a 7G-2B decision.
* `PairedMatch.update_lifecycle` retained as an unreachable direct-call shim.

## UNKNOWN

* Original host scheduler cadence, tie order, and the movement-versus-frame call order.
* Original dedicated-server behaviour for any of this; parity is never claimed.
* `core_env.start_salary_tick` host assignment (out of 7G-2A scope).
* Whether any later phase wants delivery-time projection for lane notifications. Rejected
  here because it makes frame bytes depend on drain order.

## Carried gates (unchanged)

* **N1:** peer leaves before the 1 s/7 s intro transitions; intentional expected failure.
  It was nearly fixed by accident (the layer fan-out initially emitted an `ALL` frame for
  an unbound human); the fan-out now skips unbound humans so N1 still fails as accepted.
* **F2 remainder:** WAN send backpressure/queue policy. Socket I/O is no longer under a lock.
* **F4, UDP/KCP, reconnect, D1–D3, fog/AOI.**
* **Production 180 s combat boundary:** unchanged, not widened.
* Journal compaction: deferred to 7J/7N.

## Resolved owner decision

`server/combat_gateway/tests/test_peer_layers.py::PeerLayerTests::
test_moved_peer_layer_uses_own_authoritative_position_on_both_deadlines` wrote a peer
position between the two sessions' polls and expected it in a frame the match already
generated. **Owner decision 2026-10-18: Option 1**, correct the test premise. The change
splits the position-write pass from the poll pass; original bytes, the diff and every
affected manifest value are recorded in `test_supersession.json` and `historical/`.
No production code changed for it.

## Independent review corrections (Opus, 2026-10-18)

See [FINAL_REVIEW](FINAL_REVIEW.md). The lists above are the implementer's; these
entries correct or extend them.

* CONFIRMED, fixed: the "flush … delivery order unchanged" item holds only under the
  single-owner-thread invariant (every send to a destination runs on its hall loop);
  two concurrent flushers reorder (F4, not reachable today).
* CONFIRMED, fixed: duplicate 236/237/230 to a paired peer at shutdown (F1).
* CONFIRMED, fixed: late lane duplicate computer-tile fan-out and mixed-layer stamping (F2).
* CONFIRMED: paired computer-hero layer state now follows the intro layer (F3).
* CONFIRMED: "hash-chain update touched only the entries that had to move" is true of the
  seven rewritten files, but the 7G-1 `final_manifest.json` seal still records their
  original hashes (F5), and seven historical paths plus one accepted test are modified.
* CONFIRMED: after a session is gone, `CombatGateway.poll` still advances `MatchEnd`
  outside the runtime (accepted 7G-1 socket-closed shutdown; monotonic, same origin).
* INFERRED: a lane registered late drains the whole match journal from cursor 0 (all past
  235s and tiles) rather than the accepted per-session lump; snapshot-for-late-joiners
  belongs with reconnect.
* Carried: F8 workspace changes need an owner decision before staging.

## Closure (Opus, 2026-10-18)

* F8 resolved by owner decision: the `.gitignore` edit and five
  `.codex-remote-attachments/**` deletions are intentional owner changes, excluded from
  the 7G-2A commit.
* F5 accepted: the unmodified 7G-1 `final_manifest.json` pins the original hashes of two
  revised 7G-1 manifests and does not verify against the current files (documented
  historical exception, not a passing check).
* Carried unchanged: F3, F4 (single-owner-thread send order), late-joiner replay, N1,
  180 s boundary, F2 remainder, F4 gate, UDP/KCP, reconnect, D1–D3, fog/AOI, journal
  compaction; dedicated-server parity UNKNOWN; 7G-2B not started.
