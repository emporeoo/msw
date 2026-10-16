# Phase 7C-2 starting boundary

Reuse guest2 / PvE Clash Easy / match6 and --stage bootstrap. Phase7C-1 has accepted
the single NotifyInitCombatGame223 edge, ending at visual INITCOMBAT2. No additional
login result or empty rebuild is necessary to get there.

Next work: source-trace the complete roster and hero_select_info for the static
'aitrain' configuration before one tested NotifyStartHeroSelect1400 response.
That handler enters SELECTHERO3 and opens the original hero UI. Audit any required
player/AI slots and ownership data; do not invent persisted bot accounts. Current
initialization includes only the real human at faction1/position0 and no AI.

Read REPORT.md, bootstrap_state_map.md, bootstrap_candidates.md and next_boundary.json.
Source selection includes active notify/member/const/opcode patches. Original
server CombatService adapter and full AI policy remain unavailable; no opaque
value, crypto, native patch or external service blocks the proven init edge.

Keep each reply evidence-backed, run the full156-test suite before new live sends,
and stop before loading/synchronization. --stage observe reproduces the75s passive
LOGIN wait. Original --stage session retains the3s Phase7B capture behavior.
