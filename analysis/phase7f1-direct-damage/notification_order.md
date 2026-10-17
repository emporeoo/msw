# 7F-1 notification contract

CONFIRMED from pinned recovered client source and server tests. This is a replacement
server reconstruction, not original dedicated-server parity.

| Stage | Notification | Supported wire values |
|---|---|---|
| Fixture | 245 | Ordinary 4039, type 4/subtype 42, actor 0; base health 122600; ordinary mod template; root layer |
| First separate frame | 252 | Hit `(hero,target,0,7,100,false,false,false,true)`; absolute health row `(target,1126)` |
| Second separate frame | 252 | Same hit fields; absolute health row `(target,1026)` |
| Exact lethal | 253 | Extension-43 hero/target refs; absolute health 0, type 7, damage 1026; same flags |
| Award | 258 | Extension-43 hero; current EXP 52, total EXP 52 |
| Ordinary death/release | 248 | Hero ref, target ref, false, gold map, EXP map, true, false, false, false |
| Following scheduler advance | 249 | Extension-43 target ref |
| Later sync | 235 | Hero gold and total gold 33800; own soldier bounty 3800; opposing heroes' enemy bounty 3800 |

Gold map: GUID-string key with `((338,338),38)`. EXP map: GUID-string key with `52`.
Python-2 string keys use the established byte-string wire representation. Assists
are the internal soldier branch's empty list, not an additional 248 argument.

The action carries source spell metadata for provenance. Its explicit type-7 base
input is controlled instrumentation. It does not execute the source attack formula,
animation, spell module, or organic player attack command.

The scheduler applies controlled actions, flushes cached damage, then drains deaths.
Deletion resumes on the next strictly later scheduler advance, including when peers
poll the same match tick. Event journals have independent delivery cursors; frame
delivery happens after shared and combat locks are released.

Same-frame nonlethal followed by exact zero produces immediate 253, then the frame's
252 with the victim's final absolute HP, then 258/248. Overkill keeps signed HP in the
252 health row until death normalizes it. A further hit before death is applied and
can queue another candidate; the dead guard permits only one payout/release/deletion.
After death, damage is an explicit `already_dead` no-op. No 255 substitutes for damage.

Source anchors: `0e910edd.py:8-88`, `977033b8.py:376-434,690-709`,
`51b65e1b.py:61-80`, `6832c884.py:724-858,913-1105,2449-2477`,
`01913d0a.py:515-564,658-668,752-817,889-903`, and `b5abcd99.py:488-520`.
