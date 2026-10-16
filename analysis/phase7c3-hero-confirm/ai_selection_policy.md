# Deferred temporary AI selection

CONFIRMED active BaseSelectHero/SelectHero(normal) owns AI choices. EnterPeriod
starts all10 member selections and notifies1402; subsequent period updates call
AISelectHeroLikeMan. Ordinary PvE initial select delay is2..5s. Re-picks use1..3s,
chance sequence0.4/0.2/0, lane conflict checks, and confirmation2..5s after choice.
Single-play has a separate6s..80%-of-remaining timing branch; match6 uses PvE.

Pool isbenefitaihero intersected with public select pool. Normal mode shuffles
remaining lanes per faction and chooses a permitted hero in the remaining lanes.
Same-faction duplicates are forbidden; opposite factions may repeat. Cosmetics
can be requested at selection and forged at confirmation, independent of human1452.

The human Lock Hero request has no AI-pick prerequisite. Live1453 was captured
with all9 AI heroes0. AI picks/timers/randomness are therefore deferred by the
explicit milestone policy. No bot account, PlayerAvatar, SQL row, credential or
profile is created. A future completion stage needs deterministic tests even if
its runtime follows the original random lane policy.
