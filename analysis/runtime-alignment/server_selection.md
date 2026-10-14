# Server selection state

The runtime log shows `valid_server=[18, 950104]`, followed by `auto_select=18` and the visible entry `SuperWar18`. The `950104` public row was admitted by the existing server-list path. Current ADB inspection found neither `Documents/server_list` nor `Documents/7758521`; both test hooks had been removed after Phase 5A.

The updated `switches.py` keeps `ENABLE_CHOOSE_SERVER_2=True`; updated `both.consts.py` preserves the login server type and login-step enums. Neither indirect update explains a changed selection rule.

The 49-byte `Documents/config` file was safely inspected with zlib decompression and `pickletools` disassembly, without unpickling it. It contains only `last_login_country_code='MY'`; it has no `last_login_server` or `last_login_entry`. `location_info_default.mq` is empty. App-private SharedPreferences could not be read because `run-as` reports that the package is not debuggable.

`AutoSelectLastLoginServer()` returns without selecting a saved server when `account_info` has no `u` field. In the no-UID startup, `GetLocationCodeByUid()` falls back to `location_info_default.mq`; the empty file resolves to region code 0. `SetLoginEntryInfoByRegion()` then applies the region table. The runtime selected 18 in that path. This is an observed default-region selection, not a persisted `last_login_server=18` value.

Clicking the selector before SDK login returns early into `StartLogin(0)`, so the prior `7758521` manual-selection hook alone cannot choose 950104. No endpoint or document state was changed in this run. A safe way to force 950104 requires an established runtime script/config override that acts after the SDK gate; none was verified here.
