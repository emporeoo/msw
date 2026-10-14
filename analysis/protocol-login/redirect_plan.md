# Development server redirection plan

The preferred topology is `Android emulator/device -> isolated LAN -> development PC -> capture/test gate`. Determine the PC's reachable LAN address and choose a development port at test setup; no production endpoint or dev port is invented here. `127.0.0.1` on a phone points to the phone. Emulator host aliases differ by emulator and must be established for the actual target.

## Preference order and feasibility

| Method | Evidence | Practical decision |
| --- | --- | --- |
| Script/config override | Document `server_list` append hook; local list branch; `ReadClientConfig` resource lookup | First choice if discovery already supplies a valid footer and an isolated selectable dev entry can be used. |
| Existing script/resource overlay | NpkImporter reads `.nxs`; launcher mounts document packages, including a script fix loader | Use a separate dev overlay if full local discovery/forced destination or transport choice is required. Verify source version, NeoX bytecode encoding, loader precedence and updater behavior first. Recovered `.py`/normalized `.pyc` are not proven drop-in `.nxs` replacements. |
| DNS/hosts | Python discovery hostname plus explicit SSL wrapper with `CERT_NONE` | An isolated test DNS/TLS service is a viable plan if app data cannot be overridden. Installed TLS behavior and HTTPDNS fallback must be observed. Changing Windows hosts does not change a phone's DNS, and literal gate IPs cannot be redirected by DNS. |
| Local proxy/forwarding | Host/port passed to KCP/TCP native socket, separate HTTP stack | A LAN/router destination mapping can forward literal addresses. Preserve both UDP and TCP where required; a generic HTTP proxy does not carry KCP. |
| APK/native patch | No evidence it is required | Defer. No APK was patched or rebuilt in this phase. |

## Concrete config route

1. Use an emulator snapshot or backed-up app data. Record the installed package/build, script-header version and runtime `get_doc_dir()`; none of those Android values was observed in this phase.
2. If discovery is functional, add one local row to `<doc_dir>/server_list` with a distinct dev server number/name, a suitable server type, one cluster and exactly one `<PC_LAN_IP>:<DEV_PORT>`. Select that entry explicitly. Region automatic selection can replace it, so inspect the selected tuple before connecting. If overriding a duplicate server number, append semantics leave other gates in the random pool.
3. If discovery is absent, the local append hook alone cannot work. Prepare a separate dev resource/script override using the existing package mechanism. Set `IS_LOCAL_HTTP=True` and provide **both** `conf/server<postfix>.list` and `conf/account_control<postfix>.list` with the fixed footer. `RequestHttpData` still schedules remote account-control data afterward; the dev overlay must keep that subsequent failure from clearing the local result. Only a plan is provided here.
4. A narrow `ConnectGate` dev override can enforce the actual host/port after selection and override the in-memory `client` flags for a cleartext observation experiment. To choose TCP, set `USE_KCP=False` and recalculate immediately before gate construction because `DoEnterGame` and `InitLoginStage` reset it to True. Such a variant changes the transport/config under test; retain an original KCP run for comparison.
5. Prove that the dev config/module is actually loaded before relying on it. The source establishes document package use at [c1043fb2.py:775](D:/projects/superwar/recovered-client/original/py/c1043fb2.py:775) and a script package loader at [c1043fb2.py:1312](D:/projects/superwar/recovered-client/original/py/c1043fb2.py:1312). These do not establish loose-file precedence for arbitrary config files.

## DNS fallback route

On an isolated emulator network, resolve only the confirmed formal discovery hostname to the PC, and supply TLS on port 443 serving the exact server-list/account-control paths. The recovered `httplib.HTTPSConnection` and `DNSHTTPSConnection` call `ssl.wrap_socket` without cert requirements; recovered `lib/ssl.py` defaults to `CERT_NONE` ([6bfb9352.py:759](D:/projects/superwar/recovered-client/original/py/6bfb9352.py:759), [fb119976.py:51](D:/projects/superwar/recovered-client/original/py/fb119976.py:51), [9ceb412f.py:582](D:/projects/superwar/recovered-client/original/py/9ceb412f.py:582)). This supports a self-signed test endpoint statically. Installed library/overlay changes and legacy TLS negotiation remain untested. A working initial response avoids HTTPDNS retry bypassing the test resolver. Do not serve or alter unrelated patch/auth services.

Keep the original SDK/auth state when observing the real login request. The gate request itself precedes SDK auth transmission, but UI checks may prevent reaching it. No synthetic authentication bypass is implemented or promised.

APK rebuilding appears avoidable for the first observation, conditional on app-data access or isolated DNS/TLS. A fully local repeatable path has not been proven yet. Rollback is restoring the emulator snapshot/app data and test-network routing.
