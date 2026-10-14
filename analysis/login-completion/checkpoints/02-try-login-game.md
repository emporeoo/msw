# Actual TryLoginGame captured

CONFIRMED live-1, 2026-10-14: C->S IGateService.entity_message gate index 3,
mobile.server.EntityMessage. Target raw MSW5CACC0001, method.index=1900374146,
salt '0'. routes/reliable omitted, reliable defaults true. Parameters is a
MessagePack map, with Python 2 byte strings encoded as MessagePack bin values.

Actual top-level fields: auth, entry=0, pid='', is_new=False, sauth (479 bytes,
unaltered SDK-generated JSON), debug_key='', is_audit=False, region=4,
hotfix_version=0, intranet_login=False. auth has no u/t or other SDK identity.
auth includes c_v=3.23.1327, e_v=3.23.0, b_v=gbform, m_v='1', r_s=False,
b_i='', l_c=g104naxx2gb@google_play, lang=en, time_zone=GMT+08:00,
time_zone_offset=28799, country_code=MY, super_account_login=False,
login_package=global, d_i (45 native/SDK/device fields).

Plain frame length 1841. Exact full protobuf/plain/compressed bytes:
private/live-1/post_reply_capture.json and private/live-1/events.jsonl.
Decoded values including every d_i and SAUTH field: private/actual-login.json.
Runtime at send: private/runtime-records.json and private/live-1-runtime.txt.
Sensitive device/SDK data stays in ignored local evidence.

Original login completed with active account, sequence=2, hall=NORMAL(1),
LOGIN step=3/stage=0, is_doing_login=True. No PlayerAvatar. Gateway deliberately
closed after capture; that disconnect is not a login rejection.

Decoder initially expected Python 3 text keys; live bin keys established the
Python 2 representation. Corrected UTF-8 normalization and added a regression.
No wire values were changed. Next: minimum selected PlayerAvatar initialization.
