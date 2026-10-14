# Login findings

CONFIRMED: previous CONNECTED/account creation/promotion packets and persistent
zlib remain the baseline. See Phase 5B, 5C, 5D reports.

CONFIRMED source: TryLoginGameResult handles failures, including its fallback;
there is no normal success branch. PlayerAvatar.on_become_player requests ONLINE
through the status FSM. EventOnPlayerLogin assigns genv.player.

CONFIRMED live: original MAS=4 default selection prevents the region reset.
Actual TryLoginGame is gate index 3, inner 1900374146, ten MessagePack fields,
AccountAvatar target, 1841 plain bytes; live-1 compressed length 1159.
Python 2 string keys/values use MessagePack bin. All actual values and empty
device fields are preserved in private/actual-login.json and the public summary.

CONFIRMED live: SDK UID/UIN/SESSION and auth.u/t remain absent. Original SAUTH
JSON is 479 bytes, preserved unchanged. No crypto validation or SDK recreation.

CONFIRMED live: PlayerAvatar class 1873386716 and ID MSWLOGIN0001 accepted,
received_seq=3, original init and creation/proxy correct. Bootstrap uses server
milliseconds plus five component maps, with compatibility aid/account/role key.

CONFIRMED first lobby request: GetHallActs inner 1110560292, gate index 3,
PlayerAvatar target, empty map, default reliable. Original activity constructor
retries its initial no-proxy request after 100ms. Captured before promotion.
No reply, player promotion or additional live iteration followed.

INFERRED: a tightly ordered creation/promotion pair can reach ONLINE before that
retry; this is source-backed and not live validated. No synthetic success reply
is justified. Native wire dispatch is already proven; no new native patch needed.

UNKNOWN: actual post-promotion success and first hall datasets. Task stopped at
the early lobby data boundary. Socket/entity acceptance alone is not login success.
