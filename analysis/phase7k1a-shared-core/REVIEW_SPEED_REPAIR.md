# Independent review: Batch 2 speed repair

2026-10-24. Separate read-only reviewer `/root/review_speed_repair`.
The initial verdict below is preserved. Follow-up disposition must be recorded separately.

## Initial reviewer response (verbatim)

Verdict: **REQUIRES ONE FIX before Batch 2 verification.**

CONFIRMED defect: `server/combat_gateway/kit_core.py` assigns `existing.ignore_control_reduce` before replacement attribute preflight. An unsupported speed consumer can therefore refuse after mutating the retained old buff.

Independent reproduction:

1. Add grouped buff 100161 with `ignore_control_reduce=False`.
2. Configure grouped replacement 100162 with speed attribute 1012.
3. Set the lane fountain to an unsupported `SimpleNamespace`.
4. Call `add_buff(..., ignore_control_reduce=True)`.
5. The call raises `UnsupportedCombat('unported fountain speed owner')`, but the retained old buff now has `ignore_control_reduce=True`.

The existing test snapshots shallow-copy buff objects, so their equality checks miss this mutation. Add a deep-state regression, then preflight the unsupported replacement consumer before changing that field.

Source distinction: pinned `AddBuffFromProto` publishes `ON_BEFORE_BUFF` and `ON_BEFORE_ADDED_BUFF` before modifier work. Those callback side effects must remain. Source also assigns the old buff's flag at this point; the finding concerns the replacement server's promised fail-closed unsupported-consumer policy, not source arithmetic or a general transaction requirement. My reproduction had no callback subscribers.

Otherwise, the reviewed repair is sound within its stated bounds:

- Independently reran **42 tests: 42 passed**, zero failures, errors or skips.
- Reproduced the source derivation and its native evidence binding using read-only extraction.
- Confirmed modifier locks still receive `SpeedSpecialModify`, once, before mover rounding.
- Fountain adapter isolates historical movement writes and suppresses duplicate speed notifications.
- Late lane registration synchronizes effective speed before publishing the lane.
- Guarded successors retain original cases and replace only obsolete unaccepted assertions.
- Confirmed `fountain.py` equals HEAD byte-for-byte, SHA-256 `5a6ffad17fb8f50bf11e091c0ace8171642c6436f962baccdd631c0b1e39fdb5`.
- Confirmed original speed and buff-group tests retain their entry hashes.
- Failed `opus-speed-v1` correctly records **1849 run, 1845 successful, three failures plus N1**.

Reviewed production hashes:

```text
kit_speed.py       f021a406d79f16e0fc591b3a04fc84434c22286915bdcd5cbcc02f7a675e6860
kit_attributes.py  a17532ddbf964662629e7063a0685a4a74ab6d4660d871ba4475bb5fadb06c79
match_runtime.py   a771394c3e5fc73849bcb8b857682f112a0be1c762976e005c024711ea462726
kit_core.py        41f937573643b54fc40002942f0e99c5986a507b86216ba1dda4b05cfee89db3
```

No files edited. No full regression, DB, device, gateway or native probe run. Native movement conclusions remain confined to the measured fixtures; this review grants no native domain approval, original-client proof or milestone acceptance.

## Second reviewer response (verbatim)

Verdict: **ONE SYMMETRIC REFUSAL GAP REMAINS.**

Independently reran **45/45 focused tests**, zero failures, errors or skips. The three new regressions pass.

CONFIRMED remaining defect: the new early guard checks only incoming speed attributes. Replacement also removes old attributes.

Reproduction:

- Existing grouped 100161 has speed attribute 1012.
- Incoming higher-ranked 100162 retains its original nonspeed attributes.
- Lane fountain becomes unsupported.
- `add_buff(..., ignore_control_reduce=True)` refuses during preflight of the old speed modifier's removal.
- The old buff remains installed, but its `ignore_control_reduce` flag has changed from False to True.

Validate the speed consumer before retained metadata mutation when either the incoming attributes or the replaced old buff's removal involves speed. Add a deep-state regression for this direction.

CONFIRMED separately: ignored lower-ranked incoming speed correctly returns `None`, retains the existing buff and updates its flag, preserving the recovered source's behavior.

No files edited. No full suite, DB, device, gateway or native run. Prior review bounds remain unchanged.

## Author correction records

Three deep-state cases failed before the first correction and passed afterwards.
The old-speed removal case then failed independently and in the author's additive
regression; after validating incoming plus retained speed changes, all four pass.
Private logs speed-refusal-before/after-v1 and speed-refusal-old-before/after-v1
preserve these results. No pre-add callback side effect is rolled back. Lower-ranked
ignored variants retain their source metadata update and return behavior.
Full speed-repair-v1 passed1858/1857/N1; intermediate speed-repair-review-v2
passed1861/1860/N1. Final independent recheck and fresh full remain required.

## Final reviewer response (verbatim)

Verdict: **SOUND WITHIN THE REVIEWED SPEED-REPAIR SCOPE.**

Both reported retained-buff mutation gaps are resolved. The early guard checks incoming and retained speed attributes before changing metadata, while preserving source pre-add callback order and ignored lower-rank behavior.

Independently verified:

- **46/46 focused tests pass**, zero failures, errors or skips.
- **10 additional adversarial probes pass**: incoming speed, outgoing speed removal and same-id refresh against unsupported fountain ownership, non-neutral `time_rate` and non-neutral `time_scaling`; plus ignored lower-rank behavior.
- Refusals preserve deep buff state, attributes, timers, GUID allocation, event counts and mover speeds in those probes.
- `fountain.py` remains byte-identical to HEAD.

Reviewed correction hashes:

```text
kit_core.py
330ec442cc414e1d5c379edd5c941e6d8e57afeb2becd7f9bf05c12b69602741

test_speed_refusal_review.py
1852a7865db9e8fcc52c559758f952085a00371023ea7f107f9d77d609169af7
```

No remaining actionable defect found in this bounded review. A fresh full regression remains required for this final code. Earlier full results cover their earlier snapshots.

No files edited, full suite run, DB/device/gateway/native actions, native domain approval, original-client proof or milestone acceptance.
