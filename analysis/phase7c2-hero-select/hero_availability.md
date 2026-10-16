# Online availability

CONFIRMED active MatchIdProto6.hero_select_type=aitrain; MapHeroSelectProto
inherits test/default and uses SET2. InitSelectHeroPool reads allhero through
GetMapHeroList, which intersects MapHeroListProto with GetOpenHeroList.
InitSelectOwnHeros exposes the resulting set to the human with own type0 when
unowned, except pay_hero_list. Minimal persisted profile owns no heroes.

Installed public pool:91. Human available entries:87, each value0. Excluded
pay-only IDs:1054,1057,1121,1122. This is temporary mode permission, not ownership.
Server sends the explicit lists in 1400; UI's InitHeroList uses that selection
model. Existing hall public open_heroes data remains available as originally
staged by practice=True, but the new pool is independently derived from the
online path. Extraction is config_audit.py; hashes are source_evidence.json.
