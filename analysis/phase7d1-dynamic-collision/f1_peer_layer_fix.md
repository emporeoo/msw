# F1: authoritative peer layer positions

The client NotifySetParentTile receiver applies the supplied x/z to its mapper,
then reads back the corrected point. A stale peer spawn coordinate can therefore
undo early movement. Idle opcode 12 suppression makes a stopped peer especially
vulnerable because another movement snapshot may never follow.

Each connection now emits its own current pre-reparent point at both intro
deadlines, 1000 ms for layer 3 and 7000 ms for layer 0. Its peer receives the exact
same encoded packet through the existing coordinator queue. AI notifications stay
local and are filtered out of fanout. A paired client receives nine local packets
plus one peer packet per deadline. Single-client behavior remains ten local packets.
Crossing both deadlines in one update preserves layer 3 then layer 0 ordering.

Three regressions cover moved peers at both deadlines, a stopped peer with idle12
silent, and crossed deadlines without repeated AI notifications. Existing
single-client layer/collision fixtures remain unchanged.

`f1-pair-02` passed with two original clients and retained backend players. Human12
first applied genuine joystick input 2140 ms after 228. Its layer-0 packet used
(-438,-486), rather than its (-520,-495) spawn; both clients received that same
packet. Exactly 20 unique unit/layer notifications per client, no duplicate AI,
zero receiver tracebacks and zero dropped frames were observed. Both human models
rendered and both moved. Final own residuals were 0.5173204824 and 0.0949096680.
After peer closure, the primary produced 16 positions, 388 pongs and 43 clock syncs.
Early movement was not disabled. The first setup attempt was rejected because a
privacy overlay covered Accept. See `f1_live_validation.json` and checkpoint 01.
