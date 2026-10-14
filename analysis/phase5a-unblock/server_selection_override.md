# Normal selection state for 950104

The existing document append hook reads the development row after successful
formal HTTP discovery:

```text
950104 Phase5A_DEV pub dev5a 192.168.1.42:22104
```

Original server 18 remains in discovery and the valid list. No unrelated service
host was changed. No manual-selection 7758521 marker was needed in this run.

The override wraps `game_ui.dialog.login.login_main.Panel.SetLoginEntryInfoByRegion`.
When 950104 is admitted, it verifies that its complete cluster gate pool is
exactly `[('192.168.1.42', 22104)]`, then calls the real `SetLoginEntryInfo(info,
False)` and `ShowLoginEntry`. Thus login_entry, login_server_info,
login_entry_name, and the panel's current entry all follow normal UI state.
Missing development rows use the original region method.

The wrapper around DoEnterGame reasserts that row and refuses entry unless the
scoped SDK failure was observed. ConnectGate itself remains responsible for
constructing the normal transport from existing client config. Its additional
guard only verifies the selected row and endpoint before calling the original
function. ConnectGate arguments were not hardcoded as an alternative path.

Runtime discovery/selection refreshes repeatedly report valid_server=[18,950104]
and auto_select=950104 from 11:15:59 onward, including refreshes after SDK failure.
The original random cluster/gate code chooses `dev5a`, whose pool contains exactly
one gate. The original UDP attempt and original TCP retry both reach the same
endpoint. See live_evidence.txt and live_rerun.json.

The hook changes no saved account/server number. No UID was invented. The document
append row and all code overrides were removed, and all document bytes restored
to the initial snapshot after capture.
