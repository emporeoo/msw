# PlayerAvatar promotion accepted

CONFIRMED live-1: creation and promotion were encoded with the same persistent
compressor and sent in one sendall, in that order. Source and prior live creation
prove the target and minimum initialization. Actual PlayerAvatar creation at
device 17:39:01.231; original promotion entered 17:39:01.232. No external watcher
poll is inserted between them. received_seq=3 -> 4.

Actual 28-byte plain promotion:
180000000500120c4d53574c4f47494e303030311a0610fedc858b0b

Actual 13-byte persistent-zlib continuation:
42f215dcc5305f01000000ffff

IGateClient.entity_message=5, EntityMessage, id raw MSWLOGIN0001,
Md5OrIndex.index=1487976255 (sint32), parameters/routes omitted, reliable=true
by default. No new wire field or session token. The creation continuation was
164 bytes; the paired write was 177 bytes. Preceding accepted account stream is
74 bytes. Total server bytes=251, total frames=5, player promotions=1.

Original native/Python dispatch called PlayerAvatar.on_become_player; its
original callback completed with the matching proxy/registry, player active,
sequence=4 and ONLINE. No dispatch/schema/initialization exception occurred.
Full timestamps/bytes: private/live-1/player_promotion_sent.json and events.jsonl.
