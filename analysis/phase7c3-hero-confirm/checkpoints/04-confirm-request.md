# Original Lock Hero request captured unanswered

At2026-10-15T05:44:58.257165Z the agent pressed the original visible Lock Hero
button. It emitted NotifyPlayerConfirmSelectHero1453 on gate7:
[BIN human_guid,INT1001,BOOLtrue,INT1453]. No skin, service route or callback ID.

The server verified the accepted hero match, captured the request and froze
dispatch. No1406 response, no authoritativeCONFIRM2 mutation, no later period,
no225. The UI's optimistic Unlock/skin screen is not an authoritative lock.
Both member replicas retainSELECT1. See confirm_request.json and accepted_state.json.

Source confirms true lock would setCONFIRM2 and send1406. Bytecode jumps236->320
over cancellation261..317, correcting misleading decompiled indentation.
Human lock alone would not immediately load with9 unconfirmed AI. All-confirmed
or expiry leadsFINAL_PREPARE20s -> END -> StartLoading225. All are deferred.
Stop boundary met; no additional live attempt belongs to this phase.
