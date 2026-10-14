# Scoped SDK continuation

Static source identities: `game_hall/channel_util.py` (7167455b) and
`game_hall/login_stage.py` (76eb299e), plus login_main (c58a65d3). None is replaced
by the installed 3.23.1327 updater delta. They were read as data, never imported,
executed, edited, recompiled, or copied onto the emulator by project tooling.

Observed chain: automatic Google chooser canceled -> offered guest path -> SDK
service-shutdown notice -> user dismisses notice -> netease_global
LoginCallback.onFailure(code=1002, minor_status=102, shutdown message) -> Python
LoginCb(10). The SDK callback evidence is in sdk_callback_evidence.txt. The notice
origin is narrowed to the SDK-provided callback message; upstream remote/local
or cached generation remains unknown. No SDK service or identity was recreated.

The original success branch builds genv.account_info from UIN, SESSION, SDK/device
and channel fields, sets LAST_CHANNEL_LOGIN_TIME, calls LoginChannelSuccCb, then
TryEnterGame. LoginChannelSuccCb sets has_login_channel, resets account_login_region,
refreshes selection, and runs the normal region/cache checks. On failure 10, those
calls are absent, and generic Python prompt 4607 would be displayed. IsLogin is
`channel.is_login and channel.get_prop_str('UID') != ''`. Selector and Enter Game
both stop when that check is false.

The project-owned override intercepts only error 10, string SDK code '1002',
netease_global, LOGIN stage, and the validated single development gate row. It
refuses interception if UID, UIN, or SESSION is nonempty. It sets only a
process-local diagnostic flag and invokes existing LoginChannelSuccCb/TryEnterGame.
Its IsLogin wrapper grants only the Python continuation guard under that flag
and during LOGIN. Native channel.is_login stays false. BuildChannelInfo, SDK float
buttons, game-server success, avatar creation, and the later authentication flow
are not invoked as synthetic successes. Other SDK callback errors retain their
original callback.

The required pre-transport state is a selected valid gate, continuation through
the Python SDK guard, and the original entry prerequisites. The normal agreement
UI was accepted for this test and its resulting document file was later removed.
No account UID/token was required before this first RPC. Runtime logs record both
as empty at DoEnterGame. The captured connect_server carries a transport-generated
deviceid and empty entityid, authmsg, dstn, matching the fresh transport path.

This bypass does not establish a usable SDK account or authorize later identity
handling. The entire hook was removed after first-RPC capture. Source:
../../dev-overrides/src/unblock.py. Captures and cleanup are separate evidence.
