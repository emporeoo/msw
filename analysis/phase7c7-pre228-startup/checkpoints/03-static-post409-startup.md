# Checkpoint 03 — static helper units and boss UI state

Three one-shot static constructors exist between 409 and 228. All use
`CreateServerUnit(unit_id, faction, 999, 999, 1)` → 245 with wire x/z/yaw
`999.0, 999.0, 1.0` (Py2 `round` returns floats), visibility `[True, True]`
(no-fog rule, same INFERRED mask as 7C-6), actor 0, `summoner_spells []`.

| GUID | Unit | Faction | Source | Base health | Notes |
|---|---|---|---|---|---|
| 63 | 4086 Planet Devourer | F1 | MapBuildingBoom.LearnBoomSpell | 0 | BUILDING 6 / BUILDING_GOD 67, learns 208001 `spl1` |
| 64 | 4099 Planet Devourer | F2 | same | 0 | same |
| 65 | 2085 God | NEUTRAL | RuleSystem.InitGameStart `God_Id` | 99999 | atk1 205100, phy_armor 99999 |

Spell 208001 (`boom_tower`) has no `SpellLearn` hook: learning is server-only. It is
cast only from `OnUnitBeforeDies` when a faction's piece count reaches the boom
threshold — gameplay, never before 228. No periodic behavior starts.

Deferred per unit: `NotifyAddImmune` (template 102), `ON_CREATE_UNIT` subscribers,
passive casts (none exist on these protos). This matches the 7C-6 policy for building
immunity. GUIDs 63–65 continue the isolated allocator (INFERRED).

Live (pregame-02): client unit_dict 50 → 51 → 52 → 53; `building_dict` stays 40
because the client's `AddUnit` excludes BUILDING_GOD exactly as source says. All three
units have models, positions (999, 999) and health 0/0/99999.

Boss UI: three 591 set combat-detail spawn times (big 398000, small/heibao 248000,
ori 1208000 ms); three 556 register minimap boss heads 10007/10008/10009. Each value
was read from the live client after its receiver completed.
