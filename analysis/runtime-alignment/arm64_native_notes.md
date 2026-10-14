# ARM64 native identity and analysis limits

- Installed package: `com.netease.g104na.gb`, versionCode 164, versionName 3.23.0.
- PackageManager `primaryCpuAbi`: `arm64-v8a`.
- Installed library: `/data/app/~~pAExwvea4r3lOx8zvTrfjA==/com.netease.g104na.gb-a9luHAe4OALLC4PocjpMcg==/lib/arm64/libclient.so`.
- SHA-256: `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
- The pulled library hash matches `extracted-apk/lib/arm64-v8a/libclient.so`.

The Ghidra MCP connection still has the older `armeabi-v7a/libclient.so` open (SHA-256 `08cbbe407ac2bb579d2993157ecefe748e03a1311a55da99e81064fd67a2c5e9`). Its exposed tools do not include opening or importing a different program. I did not reuse ARMv7 addresses as ARM64 evidence. No ARM64 function addresses or semantics are claimed in this report.

The SDK callback and ConnectGate path are visible in the unchanged script layer; the SDK shutdown popup presentation and active native session behavior still require matched-build native/SDK inspection. No native patch was attempted.
