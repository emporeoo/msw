# Original login-success transition

CONFIRMED live: FSM NONE -> ONLINE(11) before EventOnPlayerLogin callback.
At callback entry, genv.player is still absent; at original OnLoginSucc entry,
genv.player is exactly PlayerAvatar MSWLOGIN0001. This proves the original
assignment inside EventOnPlayerLogin rather than an observer assignment.

Original OnLoginSucc entered and returned. auth.u remained absent, so its
source-backed local-account-saving branch returned early with the expected
missing-account warning. No UID/token was fabricated. EventOnPlayerLogin then
continued normally through existing SDK reporting and hall_main.Start.
This task proves development login success, not official authenticated identity
or persistence. The missing-UID local bookkeeping is a documented limitation.

Original hall_main.Start entered and returned. Original GotoUi changed LoginUI
(ui_type=3) to HallUI (ui_type=2), cleared gui.login_ui, and set stage=HALL(1).
At completed UI/hall/event/promotion callbacks: genv.player matches the entity,
status=[11,0,0,0], ONLINE=true, sequence=4. Login_step remains 3; stage/UI/player
FSM are the relevant successor signals. No manually assigned FSM/UI globals.

The screenshot shows HallUI behind the existing SDK privacy-policy overlay.
No attempt was made to dismiss it or continue into lobby work.
Full final records: private/success-runtime-final.json and live-1-runtime.txt.
