# Deterministic development AI selection

CONFIRMED: all9 AI need picks/locks. Both factions use normal selection. Pool is
benefitaihero intersected with public pool, minus bans and forbidden duplicates.
Same-faction duplicates are forbidden; opposite factions may repeat. Source
SelectHeroInLeftLines uses remaining primary lanes, per-position lane preference,
then non-human lanes and finally human lanes. Position is global1..10.

Replacement policy fixes shuffled preference to[1,2,3,4,5], chooses lowest eligible
hero ID in that lane, and fixes initial delay2s plus250ms per AI (2..4s). Each
confirms2s after its pick. Random re-picks are omitted; these timings and no random
re-pick are permitted outcomes, not original server seed/scheduler parity. Choices
are independent of GUIDs. Human1001 uses primary lane1, allied AI cover2..5.

Each AI receives1405 status1 then1406 status2 using EXT47 and hero_info{}. Optional
proficiency/skin/talent/summoner forging is deferred at this loading boundary.
No AI accounts, ownership, social state, profile or SQL writes. Installed primary
hero lanes are extracted without executing recovered code from active HeroUnitProto.
