# Independent hit-accounting review

2026-10-24. Read-only reviewer `/root/review_stop`; root recorded the verdict.
The author has not approved this group or the milestone.

**SOUND WITHIN THE REVIEWED SOURCE DOMAIN. No required fixes found.**

- Independently passed **793/793 focused tests**, including 13 new cases; zero failures, errors or skips.
- Eight additional probes pass: GUID recency/eviction, all three damage immunities, HP floor, nonlethal damage, addition/merge accounting, self damage and soldier-to-hero global deduplication.
- Source fingerprints reproduce. Hit ordering, pending-GUID consumption, five-GUID victim memory, direct-damage bypass and actual removed-HP quantities match recovered source.
- Exactly the three declared production files differ from the latest full snapshot. Index remains empty.

Reviewed production hashes:

```text
combat_damage.py
7208e940524151cfaa6a71eb94f0204de5820cfa41f6c8d52786770b1b11df4f

kit_core.py
a42ed5593eb1a329f4d2db55fb09cd78fd9e8d7e3c9c09090c7a7f009613e88d

kit_damage.py
5fe631de1dc8a44a2fbe3710ac689e9f41579728bfbd11c895eea22040808ec5
```

The retrospective query explanation also reproduces every row: observed-input maximum **0.0000152587890625**, versus frozen-input **0.00048828125**. Trajectory propagation explains part of the discrepancy; remaining arithmetic fidelity is UNKNOWN. No native approval follows.

Fresh full regression remains required before batch verification. No edits, DB/device/native actions or full-suite run performed.
