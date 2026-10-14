# Endpoint discovery

## Confirmed startup path

`init.init` sets `REPLACE_ASYNC=True`, `USE_KCP=True` ([eeffbb3c.py:25](D:/projects/superwar/recovered-client/original/py/eeffbb3c.py:25)). Launcher finish imports `main_game` and calls `GameStart` ([99c08887.py:36](D:/projects/superwar/recovered-client/original/py/99c08887.py:36)). `main_game.InitClientEntityClass` registers the client classes and RPC names, then calculates the receive indices ([e24e9435.py:202](D:/projects/superwar/recovered-client/original/py/e24e9435.py:202)). Login UI startup calls `GotoLoginStage`, `InitLoginStage`, `GotoLoginStage2`, `LoginChannel`, then `RequestHttpData` ([76eb299e.py:201](D:/projects/superwar/recovered-client/original/py/76eb299e.py:201)).

`RequestHttpData` computes `http_prefix`, `http_postfix`, obtains `server.list`, and requests `account_control.list` ([76eb299e.py:358](D:/projects/superwar/recovered-client/original/py/76eb299e.py:358)). A nonempty parsed list lets `UpdateFrame` call `RefreshLoginServerEntry` and switch HTTP -> WAIT ([76eb299e.py:257](D:/projects/superwar/recovered-client/original/py/76eb299e.py:257)). Server validity depends on build, audit mode, account-control entries, server type and region. Selection populates `login_server_info`. The login button runs account/session/agreement/region checks, then `DoEnterGame -> TryConnectServer -> CheckDeviceLimit -> DoTryConnectServer -> ConnectGateTryUseAcceleration -> ConnectGate` ([c58a65d3.py:263](D:/projects/superwar/recovered-client/original/py/c58a65d3.py:263), [76eb299e.py:805](D:/projects/superwar/recovered-client/original/py/76eb299e.py:805)).

## URL construction

`both.url_consts.PACKAGE` is native `game3d.get_oversea_package()` on a client; mainland uses `g104.update.netease.com`, Taiwan/global use `g104na.update.easebar.com` ([886bd78e.py:7](D:/projects/superwar/recovered-client/original/py/886bd78e.py:7)). Android formal builds use HTTPS even though the list request passes `use_admin=True`: admin_host is selected only in the internal/no-SSL branch ([76eb299e.py:322](D:/projects/superwar/recovered-client/original/py/76eb299e.py:322)).

`gbform`/`twform`: empty prefix and postfix, so `/server.list` and `/account_control.list`. `cnform`/`testform`: prefix `cn_`, empty postfix. Inner builds: `inner_`, empty postfix. Other builds: prefix `pl/`, postfix `<build>_`. Document file `week520` can override prefix to `preview_`, `preview_cn_`, `inner_` or empty. These are confirmed conditionals, not observed installed values ([76eb299e.py:287](D:/projects/superwar/recovered-client/original/py/76eb299e.py:287)).

No live discovery response was requested. Exact historical production gate IPs/ports are not recoverable from a URL constant. No `conf/server.list` or `conf/account_control.list` matched the tested path hashes in the two original packages or the revival script package. This is a named-entry search, not proof that no alternate resource path exists.

## Server list format

Incoming text is stripped and must end with `QWJq7w9y9&V%` ([a089f1de.py:8](D:/projects/superwar/recovered-client/original/py/a089f1de.py:8)). The marker is a fixed footer check, not a cryptographic signature. Each usable line is split on literal single spaces and contains:

```
<integer server_no> <name without spaces> <type> <cluster_id> <host>:<integer port> [more gates...]
QWJq7w9y9&V%
```

Types recognized by the parser: `pub`, `pri`, `pro`, `gbform`, `gbpro`. Selection adds further restrictions; a parsed row is not necessarily selectable. Duplicate server numbers retain the first name/type and append gates by cluster. Extra whitespace can produce empty arguments. Address parsing uses `split(':')` and takes elements 0/1, so supply IPv4 or a hostname, not a literal IPv6 address ([92744fad.py:52](D:/projects/superwar/recovered-client/original/py/92744fad.py:52)).

Only after that footer check, `<get_doc_dir()>/server_list` is appended. It needs no own footer. It cannot rescue an absent/invalid HTTP response. Appending a duplicate server/cluster does not remove remote gates. The document path is native and platform dependent; it has not been resolved on an Android installation.

`DoTryConnectServer` honors an existing cluster ID when present, otherwise chooses geographically with a special India branch, then randomly chooses a gate tuple. Original Pharos is inactive because `PharosEnabled` always returns False. Original `NATTRANSFER=False` disables NAT redirection. `protector.FixIPV6` returns the host/port unchanged on Android ([76eb299e.py:839](D:/projects/superwar/recovered-client/original/py/76eb299e.py:839), [9a11f3f6.py:281](D:/projects/superwar/recovered-client/original/py/9a11f3f6.py:281), [c60787ab.py:33](D:/projects/superwar/recovered-client/original/py/c60787ab.py:33)).

## login_gs_name and packaged config

`genv.login_gs_name` starts as None. A returning account restores `local_config.last_login_gs_name`; that value is saved from `genv.player.gs_name` after actual login. The server may update it through `RefreshLoginEntry(entry, gs, cid, pid, is_new)` ([76eb299e.py:630](D:/projects/superwar/recovered-client/original/py/76eb299e.py:630), [76eb299e.py:964](D:/projects/superwar/recovered-client/original/py/76eb299e.py:964), [d25f6b0e.py:188](D:/projects/superwar/recovered-client/original/py/d25f6b0e.py:188)). It is an internal destination string. An empty fresh destination allows server-side selection; its routing semantics are not reconstructed beyond that boundary.

`ReadClientConfig` selects `conf/pub.conf` only when script header first element equals 1, otherwise `conf/local_test.conf`, then reads JSON via native `C_file.get_res_file`. Both entries are in original `res.npk`: IDs `68b54784` and `07b9f86b`, raw length 264, packed length 195, compression flag 3. Native archive reader case 3 calls Oodle. Packed and EXPK-decoded bytes are preserved in `config/`; they have not been expanded into JSON. `enforce_encryption`, `zipped_channel`, `loginkeypath` remain unknown for the packaged client ([76eb299e.py:1197](D:/projects/superwar/recovered-client/original/py/76eb299e.py:1197)).

HTTP fallback is separate: failed Python HTTP requests can fetch HTTPDNS mappings and replace DNS with a returned address. The HTTPDNS fallback IPs in `http_request_mgr.py` are not game gates. DNS-only redirection must account for this retry path ([fb119976.py:38](D:/projects/superwar/recovered-client/original/py/fb119976.py:38), [fb119976.py:99](D:/projects/superwar/recovered-client/original/py/fb119976.py:99)).
