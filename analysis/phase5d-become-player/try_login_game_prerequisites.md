# TryLoginGame preparation and prerequisites

AccountLogic.login is the client preparation routine. TryLoginGame is its outgoing
entity RPC, not a separate local client function. The original preparation routine
ran; the outgoing RPC did not run or send in this experiment.

Active account_login_logic.py is selected from the base OBB and matches the
original blob. device_util.py and device_info.py are updater replacements and
were recovered only under private/active-source, with selection and hashes in
source_evidence.json. The active versions add SDK OAID and dynamic DeviceInfo
attribute packing. Recovered source/bytecode was never executed or staged.

## Reads before the region guard

In order: GetDeviceInfo; genv.account_info; client/engine/device/build/match
versions; resign flag; bundle ID; login channel; language; timezone and UTC offset;
country code; optional super_account_login; package; GetSauthJson; login_entry
and optional auth.u for logging; GetDebugKey; GetLocationCodeByUid; optional
intranet_login; switches.OVERSEA and the resolved region. Account_info is mutated
in place with the metadata before the guard. There is no separate username read.

| Field/read | Origin and classification | This run / acceptance at this boundary |
| --- | --- | --- |
| account entity ID and server proxy | Server-provided, already valid | AccountAvatar ID and proxy verified before promotion |
| genv.account_info | SDK/account-flow provided map, already valid as a map | Initially {}, accepted by local metadata preparation |
| auth.u / SDK UIN | SDK-provided identity; missing locally accepted for logging | auth.u absent; UID and UIN empty; no direct identity guard in login |
| auth.t / SDK SESSION | SDK-provided token; absent locally accepted | Missing; no local crypto/auth verification before request |
| c_v | Runtime-provided | 3.23.1327 |
| e_v | Derived from game3d.get_engine_version | 3.23.0 |
| d_i | Locally derived, SDK/native/profiling metadata | Successfully packed active DeviceInfo; full raw map stays private |
| b_v | Derived from GetBuildVersion -> game3d.get_build_version | gbform |
| m_v | Runtime both.versions.match_version | '1' |
| r_s | Runtime genv.is_resign | false |
| b_i | Runtime genv.bundle_id, empty accepted | '' |
| l_c | SDK distribution_channel, fallback channel.name | g104naxx2gb@google_play |
| lang | Runtime switches.LANG | en |
| time_zone | Locally derived game3d timezone for OVERSEA | GMT+08:00 |
| time_zone_offset | Runtime gtime.utczone_offset | 28799; recorded as returned, not normalized |
| country_code | IP-country cache, fallback native country | MY; this is separate from login region |
| super_account_login | Runtime optional default | false |
| login_package | Derived native package | global |
| sauth | SDK-provided SAUTH_JSON; empty also allowed by local code | Present, 479 bytes; native login remains false |
| debug_key | Local optional Documents/7758521 contents | File absent, source-backed result '' |
| region | Local account-region selection/cache/default, required nonzero for OVERSEA | 0; exact pre-request blocker |
| intranet_login | Runtime optional default | false |
| login_entry / selected server number | Discovery/UI provided, used in log and gate selection | 950104 / Phase5A_DEV |
| login_gs_name | Cached/server-refresh provided, unused in login body | None; transport destination also empty |
| login_step / stage | Startup/UI/FSM state, no equality guard in login | WAIT(2)/LOGIN(0) at entry, HTTP(1)/LOGIN(0) after reset |

GetDeviceInfo reads SDK properties SDC_LOG_UDID, TRANS_ID, SDC_LOG_APP_CHANNEL,
ORIGIN_GUEST_UID, DEVICE_ID, SDC_LOG_DEVICE_MODEL, SDC_LOG_MAC_ADDR,
SDC_LOG_DEVICE_HEIGHT/WIDTH, SDC_LOG_OS_NAME/VER, IS_EMULATOR,
SDC_LOG_APP_VER/NETWORK/ISP, OAID and BOUND_TYPES. It also reads
launcher.drpf.FIRST_UDID, channel_util.TDID, profiling CPU/video card, protector
memory, render driver version, native outlaw-device flag/app name/IP/network,
clogic version, gdevice_level score/level/high level/benchmark, SDK performance
score, and switches for memory/emulator/resolution/performance. pharos_ip is
read from genv.pharos_data only when genv.use_pharos_login is true; otherwise
it is empty and nat_server=false. proto comes from USE_KCP, observed 'False'
after natural TCP fallback. Optional gip_info country/city/client-IP reads
have an exception fallback to empty strings. DeviceInfo supplies defaults,
ClientUnpack accepts the map, and Pack consumes those attributes plus active OAID.
These are runtime/locally derived or SDK-provided values, not server avatar fields.
An empty SDK string here is not a missing AccountAvatar init requirement.

The selected SDK channel exists, so the channel branch is the active path.
The recovered no-channel fallback has questionable channel.udid access; it was
not exercised or used as a workaround. No external SDK was recreated.

## Reads after the guard, not exercised as request preparation

A nonzero region would first store country_code in LocalData('before_login'),
read country/package again, and conditionally consult gtime.Sec and the historical
2020 AIDAO interval for CN/HK/MO UI behavior. It then reads login_is_new and,
only if true, new_login_entry. The normal branch uses entry=0, pid='', is_new=False;
the new-entry branch uses new_login_entry, pid='', is_new=True. Both read
is_audit, hotfix_version, intranet_login, self.server and use the account ID
through the proxy. These values are already valid runtime state here:
login_is_new=false, new_login_entry=None, is_audit=false, hotfix_version=0.
The code sets self.is_doing_login=True only after the call.

## Source-predicted outgoing request

IGateService.entity_message index 3, mobile.server.EntityMessage, account target
ID, reliable=True, inner TryLoginGame salt-0 index 1900374146. Parameters is
MessagePack with ten top-level fields: auth, entry, pid, is_new, sauth, debug_key,
is_audit, region, hotfix_version, intranet_login. auth contains the map described
above, plus whatever normal account flow supplied. No separate typed protobuf
TryLoginGame message exists in this path.

This description is static evidence, not a captured request. No compressed
request bytes or raw login frame exist for this experiment. Client-side tolerance
of absent u/t or an SDK string does not establish server authentication acceptance.

The smallest additional local state to reach the outgoing call is a deliberately
selected, nonzero existing ERegionCode through the original region/default API,
while preserving this runtime's metadata and unaltered SAUTH_JSON. A UID is not
strictly necessary for this local guard if the original default-region fallback
is populated. That continuation was not applied or live validated here. It
belongs to the next bounded task; no further promotion was sent.
