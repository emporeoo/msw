# Current 7G-2B open gates

The owner approved RESCOPE decisions 1-3. Codex implemented the narrow C1-C3
supersession and exact golden contract; latest full run passes 605/604/N1 after
two earlier frozen 603/602/N1 runs and the live watcher fix.
The ten combined-run fixture errors were traced to a leaked inherited mock
clock, reproduced with the captured value and contained in the versioned runner.
See [CONTINUATION.md](CONTINUATION.md) for current evidence and attribution.

- **L0/L1 observed, review pending:** after a tested Codex watcher fix and an
  explicit one-attempt extension, the separate guest rehearsal and 180 s economy
  run passed. Exact receiver correlation covers all required milestones; four
  device restores and final retained DB integrity pass. EXP is a small UI ring;
  exact remainders come from original receiver state, not a numeric HUD counter.
- **Opus review complete:** SOUND WITH REQUIRED FIXES ([FINAL_REVIEW](FINAL_REVIEW.md)).
  The seal candidate is accepted, and the documentation/evidence fixes are applied.
- **F1, owner-accepted limitation (carried to 7K):** the source owner-only
  `NotifyUISpellCooldown` on an attack-speed cooldown rescale is not emitted
  (CONFIRMED). It is reachable through a kill or salary level-up while the attack
  cooldown is pending. INFERRED effect: a few-millisecond stale client attack-button
  cooldown. No complete UI-cooldown parity is claimed. Reconsider it during 7K's
  skill/cooldown work.
- **Disclosed deviations (F3–F5):** the rescale is equal on the integer tick grid but
  not bitwise. The integer kill EXP is a project byte-compatibility choice (source would
  send a float). Health regen covers heroes only (no supported-path effect).
- **Publication (F8), resolved:** `supersession_proposal.md` is redacted with owner
  approval. The unredacted original is git-ignored and private, and the active runner
  never reads it. See [closure/redaction_record.json](closure/redaction_record.json) and
  [closure/DEPENDENCIES.md](closure/DEPENDENCIES.md). All carried architecture/transport
  gates remain.

**BOUNDED-COMPLETE** (FINAL_REVIEW Part C). The original unresolved text below describes
the earlier rejected pass and is preserved as history; its original bytes are archived.

---

# Original DeepSeek unresolved items (historical)

Labels: **CONFIRMED** = read in accepted code/tests or recovered source/data;
**INFERRED** = reconstruction policy; **UNKNOWN** = unresolved.

## Open gates (blocking closure)

| # | Item | Status |
|---|---|---|
| B1 | Three accepted-test premises invalidated by salary; four failing assertions (C1–C3 in [supersession_proposal.md](supersession_proposal.md)) | **Owner rejected the supersession: the milestone is rejected as scoped and must be re-scoped.** Nothing edited; the failures stand by decision |
| B2 | Original-client live proof of gold/EXP/level-up inside the stock 180 s boundary | **Attempted, blocked.** The client never sends a gate login frame: after `connect_reply` it does an HTTPS account lookup, gets a 773-entry list, and returns to the title with no account. Needs an owner decision on supplying an identity; see proposal §4 and [live_attempt.json](live_attempt.json) |

## Evidence-tier limits

* Gold, EXP, level-up, growth, regeneration and spell points are **CONFIRMED** at source
  and test tier only. No live tier exists for 7G-2B: four attempts reached the gate
  connect reply but never a login frame or a match.
* Regeneration **cannot** be proved live in the current supported path: heroes stay at
  full HP/mana/resource because nothing damages them on the supported flow. It is
  source/test tier by construction, not by omission.
* 92 `NotifySpellLvState` content is identical at levels 1, 2 and 3 (source-derived), so a
  live observer can see the packet but not a content change before level 4.
* `fake_level` is 0 by client default and nothing on this path assigns it (**CONFIRMED**
  default; whether an external host ever sets it is **UNKNOWN**).
* 255/256/262 float payloads are float32 on the wire because `notify_frame` uses
  `use_single_float=True`. Authoritative server state is exact. Whether the original
  dedicated server used float64 is **UNKNOWN**.

## Documented ordering deviations

* **235 position:** source order is 235 → 58 (hit FX) → 261 → death drain. 7G-2A placed
  235 after the combat block and the sealed traces pin that; 7G-2B keeps it and flushes
  the combined 261 after 235. Relative to salary this matches source.
* **Growth-key order:** source iterates a Python 2 `lv` dict (**UNKNOWN**). This project
  orders by attribute notify code, then name.
* **261 unit order:** source iterates a Python 2 dict (**UNKNOWN**). This project uses
  ascending unit GUID.
* **Average-level rounding:** Python 3 `round`; unreachable tie with ten heroes.
* **Late joiner / reconnect:** a late lane replays the whole journal from cursor 0. This is
  the 7G-2A INFERRED policy, unchanged and still belongs with reconnect work.

## Carried from earlier phases (unchanged)

* **N1**: peer leaves before the 1 s / 7 s intro transitions — intentional expected
  failure.
* **F2 remainder**: WAN send backpressure / queue policy.
* **F4**: per-gateway send order relies on the single hall-loop owner thread; no general
  multi-flusher claim.
* **F5**: the 7G-1 `final_manifest.json` does not verify against the current manifests.
  Accepted as a documented historical-seal exception; not rewritten here.
* **F10**: post-disconnect `gateway.poll` still advances `MatchEnd` outside the runtime.
* **Production capture boundary**: the stock combat gateway closes `entry`/`sync`/`move`
  at **180 s**. Not widened.
* UDP/KCP, reconnect, D1–D3, full fog/AOI, journal compaction, arbitrary geometry and
  concurrent production matches.

## Not implemented (out of scope)

* Hero death/respawn (7H-1); tower/monster level timers (7I-1/7L); spells, casting and
  incoming 124 handling (7K); computer-hero learning/AI (7M); item shop; multiplayer
  expansion; ranked/progression/MMR; reconnect; WAN backpressure; Phase 7N/8 work.
* No distance salary bonus, no invented gold cap, no new bounty, no SQL persistence of
  economy state.

## Model-policy choices made here

* **Attribute-model validation replaces the level-1 guards.** A caster whose cached level,
  attack or maximum values were changed without level-up growth no longer matches its own
  model and stays rejected. This is what keeps the accepted 7F-2 "unsupported caster
  state" cases failing closed while a genuine level 2/3 hero works.
* **The 7F-1 controlled direct-damage fixture keeps a level-1 bound.** `apply_direct_damage`
  passes `level_transition=False`; live paths pass `True`. The fixture is not reachable
  from live gameplay.
* **EXP-pool bonus is implemented but provably zero.** The reward precondition still
  refuses a non-empty `exp_soldier_pool`, and nothing fills it.
* **Integer EXP preserved at ratio 1.0.** The newbie ratio multiplication is skipped when
  it is exactly 1.0 so the accepted level-1 kill reward keeps its integer wire type.
* **Growth applied as a batch per level-up.** Source applies attributes one at a time; the
  triggers involved (max HP, max mana, attack speed) do not interact, so the batch is
  equivalent and the emitted 255/256/261 values are identical.
