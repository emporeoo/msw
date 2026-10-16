# Two real clients with one dynamic world

`dynamic-pair-08` passed using retained independent backend players2/3, actors1/2,
owned units11/12 and distinct Captain1001/IronMan1002 selections through original UI.
Both connections receive the exact same DynamicMapperAssets object and grid lock.
Mutation is applied once per world sequence, then acknowledged by each owner.
Both record the same revisions42/43/44 and active obstacle true/false/true.

Both clients' native queries agree with the server. Neither enters blocked cells
while present/restored. After removal, human11 stops at(-321.634766,-386) and human12
at(-324.185364,-382), both beyond x=-344 and on original clear cells. The evidence
contains genuine owned489 requests only for that connection's unit. Both clients
receive snapshots for both humans, and both human models are observed throughout.

Peer rendering is independently checked against the other owner's authoritative
stopped positions in each phase. Client0 peer residuals are0.066639/0.085358/0.066639;
client1 peer residuals0.030769/0.034760/0.096930. No receiver traceback or control
error occurs. Own native residuals are tabulated in `movement_after_mutation.md`.
There is no repeated snap-back observed within this bounded proof.

After deliberately closing the secondary client, the primary accepts new own input
and continues with11 position packets,60 pongs and7 clock updates. The shared
restored obstacle remains active at revision44. Native and server survivor evidence
is retained in the private survivor capture and control acknowledgement. The
focused shared-registry test also verifies that disconnect cannot reset collision.
The secondary closed after both intro deadlines. A peer that disconnects before the
1 s/7 s deadline may leave the survivor without that peer unit's later layer
transition (N1, expected failure in `test_phase7d1_review.py`).

Three paired dynamic setup attempts were accounted for:06 SDK/launcher/window
failure,07 late privacy overlay,08 accepted with a bounded helper that uses the same
observed original UI controls. No failed setup is counted as movement proof.
Eight total online attempts include F1 and one-human runs; `attempts.json` records
expected/actual behavior, sanitized packet/control summaries and raw evidence hashes.

This establishes two allied humans on healthy local compressed TCP in one bounded
match. Faction-door behavior is native-proven rather than live enemy-faction proof.
No arbitrary matchmaking, duplicate-pick atomicity, WAN backpressure, UDP/KCP loss,
authoritative fog/AOI, damage or original destruction lifecycle is claimed.
