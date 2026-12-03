# spl2 expression under the project's 15 Hz cadence (v13 failed, v14 confirmed)

2026-10-22, implementer Opus. Not independently reviewed. Native FPS 30 is what the source
server sets (`combat_env`: `mapper.SetFPS(30)`); its Update cadence is outside recovered
Python. The project scheduler (frame_loop.py) steps at 15 Hz, i.e. Update deltas 66/67 ms.
All OD-A1 force evidence (v1, v7, v9) used 33/34 ms deltas.

| Revision | Session | Result |
|---|---|---|
| v13 | session14 | 12 v9 random casts stepped at 15 Hz. Landings/branches 12/12 exact. **Both frozen trajectory hypotheses FAILED** (quantized and continuous t): native emits one TRANS update per 33 ms sub-step, so two per Update; max residual 6.13 against one-record-per-frame forecasts. Preserved: force_rate_frozen_v13.json, force_rate_comparison_v13.json |
| v14 | session15 | Sub-step model derived from v13 and frozen on 16 fresh seeded casts (seed 97014): sub-steps at every 33 ms multiple up to `elapsed // 33 * 33`, one code-3 record each, the step reaching the duration emits code 3 then 6 at the duration, code 2 on the first Update; frame position = last sub-step. **16/16 within the approved v7 numeric criteria** (max xz 0.000030517578125), zero event-frame errors, landings/branches 16/16, identical repetitions |

Both sessions restored byte-identically (live/device_integrity-force-rate-v13.json, -v14.json).
The 30 Hz evidence is the special case of one sub-step per Update.

Owner confirmation pending (OD-A1a): whether the approved v7 GB criteria for crash-free spl2
casts also cover the project's 15 Hz Update cadence with this sub-step model, as measured
here. Until then the spl2 trajectory is used only off live allowlists (it already is: crash
path uncaptured).
