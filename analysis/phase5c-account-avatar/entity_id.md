# AccountAvatar entity ID

Active IdManager aliases IdManagerImpl_ObjectId. bytes2id passes the protobuf
bytes directly to bson.objectid.ObjectId. The active ObjectId constructor accepts
any 12 raw bytes without parsing a prefix, type tag, timestamp, account or session.
It also accepts 24-character hex at the Python boundary, but id2bytes serializes
the canonical 12 bytes. The gateway deliberately allows only that canonical form.

Chosen development ID: raw ASCII `MSW5CACC0001`, 12 bytes, hex
`4d5357354341434330303031`. Its runtime string is that same 24-character hex.
ASCII is only a convenient deterministic byte choice, with no protocol meaning.
The timestamp layout in generated BSON IDs is not validated on incoming IDs or
read by the creation path. UID/SDK/deviceid remain distinct from this entity key.
connect_server's entityid is empty on fresh connections, and create_entity does
not compare its ID with deviceid, UID, authmsg or a session value.

EntityManager stores the ObjectId as a dictionary key. addentity refuses to
replace an existing key when override=False. The live send therefore requires
an observed empty registry and creates exactly one object in a fresh process.
Later entity_message/destroy_entity must use the identical canonical ID. Do not
reuse it for simultaneous accounts or persistence. Neither is part of this gate.

Evidence: source_evidence.json, active c62300e0 IdManager, 45d4c765 ObjectId,
e6eb25df EntityManager, 4e3a1e41 ClientEntity and 2a773c5f AsioUdpGateClient.
