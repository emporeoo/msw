# Stable minimal HallUI proved

Iteration 3 completes Phase 6A. 181.018s host connection observation; 34 original
post-entry samples span 165.581s of device wall time. These clocks are separately
labeled. Gate status 5 / con_type 1, original HallUI loaded, player registered,
FSM [11,1,16,5], enter_hall_status='entered', entry coroutine finished,
common loading hidden and hall_waiting=false throughout the sampled steady state.

Original GetHallActivityCb completed once with []; 18 HallPong callbacks completed
with the actual incoming times; UpdateServerTime completed once after the 120s
source timer. One GetHallActs per session, no activity timeout or critical data
retry. Pongs are periodic heartbeat work, not retries. Final sampled ping is 36ms.
Settings opened through the native input/UI path, appeared in original panel
registry, then closed and returned to visible hall. Native SDK privacy overlay
was confirmed through its ordinary UI. No match/practice button was used.

25 outgoing frames / 512 application bytes: five proven login frames and 20 hall
frames. Actual compressed streams in both directions inflate exactly to every
recorded frame. No transport reset/schema failure/native patch. All 51 Phase 5
tests unchanged; 60 total tests pass including full hall CLI/socket regression.

The deadline closed the gateway intentionally. Legacy capture retained the label
'next_rpc_captured' from its last traffic event, despite 181s observation. Exact
logs are preserved; reporting was fixed and socket-tested after the live run.
Subsequent HOSTED/disconnect/prompt are expected harness shutdown, not instability
during the observation. No fourth live iteration was needed.

Shop async timeout, SDK product 404, missing-auth.u warning and unavailable
combat-server probes are optional/future limitations. They did not prevent hall
entry, responsive settings or sustained hall connection. See stable_hall_state.json,
runtime_samples.json, response_catalog.json, validation.json and cleanup.json.

