# Guest SDK shutdown path

## Observed result

The installed runtime log records a UniSDK login callback with `return=10` and global login code `1002`. The callback is tagged as `netease_global`. The visible screen reports that service for the game has stopped. The exact visible sentence is absent from the extracted APK's byte content in ASCII and UTF-16 scans.

The phrase and code identify an SDK-layer failure, but do not establish whether the message was hardcoded in SDK code outside the APK scan, supplied by a remote SDK service, or derived from cached/configured status. No SDK response capture was available, so the origin remains unknown.

## Static callback chain

1. `game_hall.login_stage.LoginChannel()` initializes the channel and calls `StartLogin(0)` when the channel exists and is not logged in.
2. `game_hall.channel_util.StartLogin()` calls `social.get_channel().login()`.
3. `InitChannel()` registers `channel.login_callback = LoginCb`.
4. `LoginCb(10)` does not take the success branch. It also does not take the special retry branch for code 12. For code 10 it calls `gui.Prompt(4607)`.
5. Prompt 4607 maps to `NT_LOGIN_UNKNOWN_ERR` and generic retry text. It is not the service-shutdown sentence shown in the SDK overlay.
6. Since the success branch does not run, `LoginChannelSuccCb()` and `TryEnterGame()` are not called. `LoginChannelSuccCb()` normally sets `has_login_channel` and refreshes login selection.
7. The server selector has a second gate: `AreaButtonClicked()` calls `StartLogin(0)` and returns when a channel exists but is not logged in. The server list UI is therefore not opened.

The exact control-flow barrier is the failed SDK callback (`err_code=10`, SDK code `1002`) leaving the channel unauthenticated, combined with the selector's `not IsLogin()` early return. The screenshot, runtime log and static source agree on this sequence.

The updater delta does not replace `channel_util.py` or `login_stage.py`. Seven changed indirect control modules were recovered separately. `switches.py` keeps `ENABLE_CHOOSE_SERVER_2=True` and `ENABLE_PHAROS=False`; only unrelated loading/Tianmu top-level flags differ. The changed generic GUI `Prompt` method is identical to the base source. The login error callback therefore matches the recovered source behavior; there is no evidence that build 3.23.1327 changed this barrier.

## Identity and continuation

Static flow shows `ConnectGate()` is called after a non-null selected gate and `DoEnterGame()`. Its constructor uses the client config and the gate endpoint before the later login result path. This supports a transport-only diagnostic without inventing an identity, but does not prove that an empty account can produce a valid first RPC or proceed beyond it. No SDK token, account identity or protocol response was fabricated.

The service sentence is not in the game's Python prompt table. The available evidence does not distinguish a remote SDK shutdown status from local SDK/native presentation or cached status. Do not treat the generic Python prompt as the source of the shutdown sentence.
