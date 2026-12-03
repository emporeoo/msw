# Independent incoming implementer2 review

2026-10-23. Reviewer: continuation3, not the author of the sealed incoming code.
Snapshot: ../phase7-autonomous-foundations/continuation3-incoming-v2.json,
1155 files. All 41 production hashes match tests-implementer2-health-v1.json.
The v1 seal omitted the production README; v2 adds it before any production edit.

Verdict: **SOUND WITH REQUIRED FIX R1 within the inspected source domain**.
This is a partial implementation review, not acceptance of 7K-1A, native consumers,
actual charge/parallel abilities or original dedicated-server behavior.

## CONFIRMED findings

- Incoming health-v1 completed: 1733 run, 1732 successful, N1 sole expected failure,
  644 C and 35 E. Independent unchanged-tree continuation3-incoming-health-v1 reproduces exactly
  1733/1732/N1, with zero other failures/errors/skips/unexpected successes.
- Compared DealDamage/DoModifyHealth and Action_DealDamage against the pinned source,
  and inspected neutral charge/main/cancel/parallel ownership, source immunity and
  control-duration changes against their pinned inventories. Existing native gates
  remain explicit. Synthetic module fixtures do not prove an actual ability.
- Three independently authored health boundary cases pass: health veto retains earlier
  vampire cure; health reduction uses the pre-callback snapshot; nonempty [False]
  fatal-proxy lists suppress later observers and statistics.
- **R1:** passive damage emits NotifyVisionBlown and allocates a sight GUID. The source
  excludes passive, DOT and debuff damage, and honors expose_vision. The fourth
  independent probe fails on the sealed incoming tree. The prepared context suite
  independently reproduces this failure plus eight missing-option/DOT errors.

Failure logs are preserved in Assignment1 private/review-c3-before-v1.txt and
private/context-c3-before-v1.txt. No incoming test, source pin, historical golden,
native bound or approved acceptance criterion was edited.

## Required correction and remaining review

Carry DOT/debuff/text/exposure/nonlethal/extra_info through the actual source damage
path, preserving default wire behavior and numeric producer guards. Validate real
soldier/building integrations as well as hero fixtures. No buff/module activation
or live allowlist expansion follows from accepting a literal DOT row.

The review author will implement R1 and context work. Those changes need another
reviewer and are not approved by this document. Existing native approval, original
client, content-checklist and full-pipeline requirements remain open.
