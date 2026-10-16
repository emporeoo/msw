# Unresolved and limits

- UNKNOWN: original server verification-code generator, entropy/expiry policy and
  transfer/validation between original hall/combat services. Client behavior is
  confirmed: plain string storage, optional UDID suffix, later reconnect authmsg.
  The deterministic local session label is enough for the captured fresh login.
- UNKNOWN: exact first post-login battle bootstrap and any required callback order.
  No explicit PlayerLoginCombatResult was found. This is the Phase 7C starting audit.
- UNKNOWN: original fresh combat UDP/KCP preference in another runtime state.
  Current development connection is TCP. Natural reconnect code tried KCP after
  the intentional combat close; it was not served or investigated further.
- INFERRED: original server binding of callback stub to gate destination. Client
  forms game_<subid>, routes to callback stub, and CombatSync copies combat_stub
  into subid. The local allocation uses one consistent value, live accepted.
- UNKNOWN: original server AI fill, roster and authoritative match lifecycle after
  login. None is necessary to establish this boundary.
- Residual from Phase 7A: its original app-private crash-handler minidump remains.
  No new native crash, binary modification or Ghidra escalation occurred in 7B.
