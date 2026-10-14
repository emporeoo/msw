# Development-only unblock decision

No emulator or game files were modified in this pass.

Seven relevant indirect control modules were decoded into the separate runtime-version tree. The direct login and network modules are not entries in the updater delta, and the updated switch/login enums/UI prompt methods checked here do not change the observed barrier.

The observed failure is narrowly identified: UniSDK callback `err_code=10`, global code `1002`, leaves the channel unauthenticated, while server-selector UI returns early and starts SDK login. Server 18 is selected by the no-UID default-region path. A local document row cannot bypass either gate.

The smallest plausible diagnostic override would need to be scoped to this test runtime and this callback, allow the normal login-stage continuation without setting a fabricated identity, and select only server 950104 immediately before `DoEnterGame`. It must preserve the production row and leave every other SDK error on its original path.

That change is not safely implementable with the currently verified mechanisms:

- The working document hook changes server-list data, not Python control flow.
- The existing manual-selection marker does not bypass the SDK login check.
- A document script/NPK overlay loader and precedence for a newly authored override were not verified.
- The existing decoder is one-way; no compatible 3.23.1327 script compiler/NPK writer is present in the project tooling.
- The displayed shutdown notice is separate from the Python prompt mapping, so suppressing or bypassing it at the SDK boundary is not yet understood.

Do not patch the native library or fake a login. The next reversible prerequisite is a matched-runtime, developer-authored hook path whose load precedence is demonstrated with a no-op marker. Then a single `err_code=10` / `1002` diagnostic branch and an explicit 950104 selection can be added and backed up as separate document artifacts. Until that path exists, no hook should be staged.
