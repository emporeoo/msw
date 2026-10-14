# Phase 5B readiness

Not ready. Phase 5A has not reached the gate and supplied no real transport or RPC evidence. Do not implement login responses.

When Phase 5A is unblocked, repeat the original passive capture against `192.168.1.42:22104`, stop before any reply, and record the exact first UDP datagram, natural TCP fallback and first complete RPC. Only then audit the matched ARM64 session/encryption behavior and decide whether the first method is `seed_request` or `connect_server`.
