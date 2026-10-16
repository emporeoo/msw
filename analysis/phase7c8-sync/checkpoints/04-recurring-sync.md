# Recurring 235

CONFIRMED source `61ccb70a.py:CoreGameUpdateFrame` adds delta_time to tick_delta_1000,
checks >=1000, resets to zero (no remainder carry), and sends
`[total_tick_time, SyncGoldPer5Sec(), False, multi_tick_times, 235]`.
Despite its name, SyncGoldPer5Sec is called on every such 1000 ms edge.

`6832c884.py:SyncGoldPer5Sec` returns one five-value row per hero:
`[unit_guid, int(gold*100), int(total_gold*100), int(cur_shangjin_gold*100),
int(cur_enemy_shangjin_gold*100)]`. These are gold/bounty values, not movement state.

The receiver (`b5abcd99.py:NotifyTickTimeSync.RunNotify`) sets multiplier, records the
server tick, applies centi-gold/100 to known heroes, and updates the gold HUD. The
next visual logic update (`aaaea201.py:VisualUpdateFrame`) replaces local total time
with the recorded tick and clears it. It does not reply. Force=True is different:
immediate total-time reset and early return before gold handling.

Tests cover exact decoded payload, accumulator reset/overshoot, ten initial-gold
rows, owner/stale-session rejection, and absence of economy/AI/damage/persistence.
The initial 300 gold is held constant in this movement-only slice. Native original
cadence is inferred from source, not independently measured on an original server.

Separate post-start 801 requires 802 echoing ping time/data to update RTT and
last_back_pong. Entry-only live testing observed 801 without answering it; the sync
stage adds source-backed 802 only after a full passing test run.
