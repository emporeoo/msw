# Live trace clock label

2026-10-20. The successful live driver's preserved `server-movement.jsonl` records
`tick=CombatDamage.tick` inside the AI phase. That phase runs before the same frame's
`CombatDamage.advance`, so this field is the preceding combat tick. It is not the
current `MatchRuntime.total_tick` label. The recorded position/records are post-AI-step.

Do not rewrite the raw trace. For this successful sequential live run, the current
runtime frame label is the recorded `tick + delta`. The command was issued outside
the frame at runtime tick 78533; its first updated frame is 78600 and natural STOP is
82200. The server command-to-stop interval is 3667 ms. Native replay emission frames
are separately checked by `replay_movement.py` and need no clock correction.

This corrects an analysis trace label, not the production clock or movement rule.
`live-acceptance-completion-1.json` records the derived labels and the original trace
hash. Original-client position and animation samples use the client's own tick and
independently demonstrate 3.401 s between first and last moving samples.
