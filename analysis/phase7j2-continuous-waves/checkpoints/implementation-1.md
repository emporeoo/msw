# Implementation checkpoint 1

2026-10-21. CONFIRMED baseline: HEAD `213347257fbb61f8634431d24cfa44169bc39489`,
`main`, empty index, tracked tree clean before production changes. Pre-existing untracked
7J-2 research and PvE audit folders are recorded in implementation-entry.json.

Implementation is limited to continuous minion waves. The accepted wave_data.json is
unchanged. An independent replay of the accepted first-wave seal matched v2 byte for
byte (1,480,226 bytes, SHA-256 a30f76957fd9447a315f766f8783ae4a90aaa85d5b3f2d8484ff06aef63b1e42).
The authorized v3 input seal has not yet been written at this checkpoint.

The first full diagnostic runner discovered and ran 967 tests: 963 successful, three
errors, N1 sole expected failure. Two errors were inherited concurrent fixture mocks
leaking through the 7I-2 wrapper names, which the new runner now explicitly cleans
while requiring a Mock. The third was the expected old first-wave input-hash refusal.
No gameplay assertion failed, no tests were excluded, and all records are retained.

The new preflight verifies 2,135 historical analysis/test paths, the inherited 1,886
protected paths, the 154 frozen 7J-0 files, the older content verifiers and all source
manifests without applying older HEAD locks. Operational README changes have a separate
baseline-to-current hash record in pins v3. Pins v1/v2 are preliminary, preserved.

Continuous golden v1 replays twice on a natural 340-second match: 270 creations,
12 siege soldiers, 235 soldier deaths, 9,001 scoped journal records. First-wave prefix
through 37.933 seconds is identical. Natural full-objective lifetime reaches KILL_BASE
at 571.066 seconds, freezes normal gameplay and shuts down once. These are integration
evidence, not original-client proof or dedicated-server parity.

Original-client attempt 1 is active with a fresh 113-document backup, exact installed
ARM64 hash and retained guest. Final performance, full suite and live acceptance remain
pending. No staging, commit, push, DB reset or original package modification.
