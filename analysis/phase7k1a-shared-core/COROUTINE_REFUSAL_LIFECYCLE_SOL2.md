# Refused coroutine lifecycle correction

2026-10-23, Sol2-authored. PENDING INDEPENDENT REVIEW.

The incoming independent review is REVIEW_SOL2_SOL1_SNAPSHOT_V2.md, R1. Its five
new regressions all failed before production edits. The original private failure log
is retained. The existing source ordinary-exception and successful cancellation paths
are unchanged;19 coroutine cases and5 earlier refusal cases pass after correction.

INFERRED replacement-server coverage policy: UnsupportedCombat aborts the failing task
and every waiting ancestor, detaches their callback bindings, removes active tasks,
cancels waits and closes suspended generators without marking successful completion.
Failed handles have force_stop set, so immediate/resume cannot continue them. Refusals
raised by generator cleanup during stop propagate through the same abort path. If abort
cleanup itself raises, it is logged while the original coverage refusal still propagates.
Prior callback side effects remain; no rollback or generic recovery is claimed.

Seven additive lifecycle cases pass, including delayed body refusal followed by stale
handle resume, invalid delay/scaled yields, three-deep failure cleanup and child cleanup
refusal while stopping a parent. Registered in the latest Assignment1 runner without
changing incoming/accepted tests, goldens, source pins or tolerance criteria. Full
regression state belongs in Assignment1 TEST_STATUS.md. No native/device or live exposure
change, and no source/dedicated-server exception parity is asserted.
