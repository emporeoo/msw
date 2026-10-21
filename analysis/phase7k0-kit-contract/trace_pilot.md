# Hero Training trace-oracle pilot

**Verdict: NO-GO as an unconditional tier-T non-geometric sequence oracle.**

> **Opus review note.** The verdict stands, with corrected reasons (`review_checks.json`, `trace`).
> 1001's extra event 92 is `ECbEvent.ON_DELETED_BUFF` (INFERRED enum reading): an ambient buff expiry
> interleaved with the cast, not spell nondeterminism. The 36240/36200 mana difference is regeneration.
> 1014's same-level pairs are exactly equal in names, events and encoded HP/mana. The decisive limits are
> timing (StopForceMove 372-404 ms and SpellEnd 1615-1651 ms after SpellStart for 1001) and the absence of
> any causal filter for ambient events. Same-level, name-order comparison remains a useful diagnostic.
The pass-through capture is useful for notification-order diagnostics and typed receiver samples.
It does not replace native geometry evidence, and it is not proof of dedicated-server behavior.

CONFIRMED: four natural casts of 1001's 100121/spl2 and four of 1014's 101411/spl1. Scarlet Witch
was chosen at preflight as the lowest-residual ranged hero in 7K-3's batch, with hero ID breaking the
tie. Both pilots used original selection, learning and cast buttons, normal cooldown waits, no GM
button, no state staging, no RNG seed and no changed opponent. The default opponent matched the
selected hero. Only one skill per pilot was sampled, mostly without contact with the opponent.

The observer records `NotifyAll`, `NotifyOne`, `NotifyFaction`, `NotifyServer` and `eventPublish`,
core tick, sequence, HP, shield totals, buff IDs, cooldowns, level and position. It calls the original
methods unchanged, reinstalls after the client's class reload, and keeps raw data private. The initial
online observer did not survive the gameplay class reload; gateway receipts, not that incomplete
trace, are the online-input authority. The repaired observer captured both training pilots.

| Pilot | Natural levels at the four starts | Own-unit notification names in the 2-second window |
|---|---|---|
| 1001 / spl2 | 1, 2, 2, 4 | SpellStart, PlaySpellImpl, StartForceMove, StopForceMove, DelImmune, SpellEnd |
| 1014 / spl1 | 1, 1, 2, 2 | SpellStart, PlaySpellImpl, DelImmune, SpellEnd |

These name sequences are stable across all four casts per hero. Full own event sequences are not:
1001's second cast additionally contains event **92**, while the third cast at the same level does
not. No event was removed to produce a passing comparison. HP/mana encoded in SpellStart also vary:
1001's same-level casts have mana 36240 versus 36200. Scarlet Witch's health/mana changes with natural
levelling. The exact samples, types, ticks and state are in reproducible `trace_pilot.json`.

INFERRED: notification-name order can provide a cheap per-cast sanity check. UNKNOWN: whether a
source-defined causal event filter, naturally controlled hit scenario or later owner-authorized staging
could yield a full stable oracle. This pilot does not authorize such staging or invent a filter now.

Capture cost is practical for diagnostic samples: the actual matches lasted a few minutes each and
yielded four casts; final raw traces total about 14.6 MB for 37,000-plus records. End-to-end cost is
higher because of original login/selection and a fresh backup/restoration for each match. Leaving
local Training sent `LeaveCombatGame`, which the current hall gateway rejected because it had no
ended online match. The next pilot used a fresh restored session; production was not widened to fix it.

Both device restorations verify all 113 documents, neox configuration, original APK/OBB/native/NPKs
and retained guest byte-identically. Training geometry is deliberately excluded from `CONTRACT.md`.
