# Independent periodic DOT review

2026-10-23. Reviewer: /root/review_c3, owner-authorized sequential read-only agent.
The reviewer made no file, DB, device, ADB, gateway or native change. Production
and current test selection were frozen during review.

Initial verdict: **CHANGES REQUIRED, R3 and R4**. Independent725/725 C cases pass,
zero failures/errors/skips. Six-row DOT data and unchanged100130 extraction regenerate;
all284 incoming analysis Python hashes match. No other verified defect was found in
the inspected exact-row neutral periodic/debuff domain.

## CONFIRMED R3

Timed dead-hero rejection precedes ON_BEFORE_DEBUFF. Source AddBuffFromProto
publishes that event before CheckCanAddBuff, including its dead rejection. An
independent probe with dead target,1021131 and a before-debuff recorder returns
None without visiting the observer. Source eligibility also needs to read state
after that callback, while keeping dead rejection ahead of immunity side effects.

## CONFIRMED R4

Deletion from ON_ADDED_DEBUFF still reaches ON_ADD_DEBUFF and ON_ADDED_BUFF and
returns a released Buff. Source allows both debuff post events, then checks
buff.is_released before _OnAddedBuff and returns. Both target and caster deletion
paths must suppress the final event and return None.

Four additive author-run reproductions in test_dot_review_c3.py fail on the frozen
reviewed code. Private before log: dot-review-c3-before-v1.txt. Original tests and
accepted evidence remain unchanged. Corrections were then independently re-reviewed as recorded below.

This review does not approve whole7K-1A, hero/module/live activation, source parity
with the missing dedicated server, new native contracts or movement-dependent DOTs.

## Independent re-review verdict

**APPROVED within the exact six-row DOT/debuff source/integration domain.**
Reviewer /root/review_c3 independently passed729/729 C, zero failures/errors/skips,
plus four eligibility probes: dead timed silence visits BEFORE_DEBUFF but no
immunity callback; timed nondebuff visits BEFORE_BUFF only; dead indefinite3011610
is admitted but its damage skips dead targets; BEFORE_DEBUFF can clear invincibility.
Six DOT rows and unchanged100130 regenerate;284 incoming Python hashes match.
The reviewer found no remaining verified defect within these bounds and made no
file/DB/device change. R3 now checks dead state after BEFORE_DEBUFF and before
immunity. R4 retains both debuff post events but checks release before ADDED_BUFF.
The author did not approve these corrections. Final full regression is separate:
continuation3-dot-review-v1 PASS1818/1817/N1,729 C/35 E,42 production hashes.
Native, live-client and whole7K-1A acceptance remain open.
