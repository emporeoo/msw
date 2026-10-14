# SDK, UID and region continuation

The obsolete SDK diagnostic continuation supplies no SDK identity. Native
is_login=false, UID='', UIN='', SESSION=''; genv.account_info is initially {}.
No new UID, username, session, token, region or auth string was assigned for
Phase 5D. The existing Phase 5A bypass was used only for the known shutdown
error and dev endpoint selection.

Normal BuildChannelInfo obtains UIN -> auth.u, SESSION -> auth.t, DEVICE_ID ->
auth.d, channel.udid -> auth.ud, plus payment/login/distribution channels,
platform, SDK version, profiling model and channel-specific optional parameters.
IsLogin separately tests native is_login and SDK UID. GetUid reads UIN, not UID.
The scoped shutdown continuation does not call BuildChannelInfo, which explains
the empty account map. No human-readable username field is required or read by
the audited promotion/preparation path.

GetSauthJson returns '' when HasChannel is false; otherwise it returns the
SDK's SAUTH_JSON property without validation. **This runtime returned a nonempty
479-byte SDK-generated JSON string**, despite its empty identity and failed SDK
login. See sdk_observation.json for shape/hash and empty-field evidence. Its raw
value stays in private/live-runtime-final.txt. It was preserved exactly. This
is not evidence of authenticated SDK login, and it was not an invented token.

GetLocationCodeByUid uses this priority order:

1. Without genv, read GetDefaultLocationCode.
2. A truthy genv.account_login_region is returned directly.
3. Otherwise read genv.account_info.get('u'). If empty/missing, return the default.
4. With a UID, use genv.account_region_dict[uid] if present.
5. Otherwise CommonData('region', uid).region_code, default 0, converted to int.

GetDefaultLocationCode reads DataQueue('location_info_default') and converts the
result to int; any exception returns 0. The backed-up location_info_default.mq
is empty. Runtime account_login_region=0, account_region_dict={}, no auth.u;
the actual lookup returned 0. Therefore the failure is **the unresolved region**,
not a thrown UID or SAUTH exception. OVERSEA=True causes the early exit.

The original SetChooseLocationByUid first assigns account_login_region, then
requires a UID before saving its cache, default and updating regional state.
Normal LoginChannelSuccCb resets account_login_region=0 and runs the normal
selection/IP-region flow. With no UID, CheckChooseLocationByUid returns true
without assigning a region. These routines explain how the SDK bypass can reach
the gate while still failing account login preparation.

SetDefaultLocation(code) uses the original DataQueue push_int API. A deliberately
selected existing nonzero ERegionCode is structurally sufficient for the local
no-UID fallback and does not require weakening the guard or forging authentication.
The active constants include MAS=4. This runtime's country_code='MY' does not
automatically set that region. The local login guard itself checks only truthiness;
arbitrary integers would pass that guard but are not evidence-backed region values.
Any next experiment should use an explicit existing regional choice via the
original API, preserve/restore the queue, and label it development state.

A deterministic development UID is not needed to pass this local guard when
the default-region path is available. Its authentication meaning would remain
unknown, so no placeholder UID was added. Empty account auth and the existing SDK
string are locally tolerated before sending; downstream server rules remain
unknown. No cryptographic/session token was fabricated and no SDK recreation
is justified by this boundary.

We stopped after the first promotion and the original region-reset state.
No region was set, no login response implemented, and no second promotion sent.
