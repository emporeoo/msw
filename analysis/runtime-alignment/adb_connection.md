# ADB connection

Captured 2026-10-14 (Asia/Kuala_Lumpur).

- `adb connect 127.0.0.1:16384` succeeded.
- `adb devices -l` reported `127.0.0.1:16384` as `device`, model `SM_A528B`.
- Port 5555 was not needed.
- The shell ADB daemon could not start from the restricted command context. Running the explicitly requested local ADB command with elevated sandbox access connected successfully.
- No device files were written. `adb pull` created host-side copies under `analysis/runtime-alignment/snapshot/`.

The MSW process was not running during this inventory. The package's selected ABI and installed library path were available from PackageManager; no live `/proc/<pid>/maps` capture was possible.
