# Coverage refusals through animation and coroutine actions

2026-10-23, Sol1 correction to independent finding R1. Awaiting another reviewer.

INFERRED replacement-server coverage policy: UnsupportedCombat represents missing
coverage or an invalid authority/domain, so action dispatch must propagate it.
It must not turn into a logged successful animation event or completed coroutine.
This is the same boundary already used by the source post-add event adapter.

KitAnimations.advance rethrows this exception and stops later events in that call.
KitCoroutines.run cancels the failed body's timer, removes its active task and
rethrows without setting is_stop or resuming a waiting parent. Earlier side effects
remain. There is no transactional rollback or automatic recovery claim. Other
generator/runtime exceptions retain their pinned source logging and continuation
or unfinished-parent semantics. Teardown still releases retained handles.

CONFIRMED: five new tests reproduce failure on the sealed incoming snapshot and
pass after correction. They cover ordinary animation actions, unsupported scaled
yields across the action bridge, immediate generator-body refusals, delayed nested
refusals and generator refusals through the animation bridge. Existing ordinary
exception tests remain byte-identical and pass in the389-case focused suite.

Evidence: development-callback-refusals-sol1.json, sol1-sol2-review-entry.json and
test_callback_refusals_sol1.py. Production successors use register_c.py; no accepted
test, source pin, historical golden, tolerance or geometry approval changed.
