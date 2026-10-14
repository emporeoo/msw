# All revival-only scripts

All 21 source files were inspected as text. Their confirmed virtual paths are absent from the complete 11,485-input original manifest. “New” is relative to that global reference, not proof of authorship or of a new revival-specific technique. Embedded Taiwan patch filenames span several builds. [revival_only.json](revival_only.json) provides absolute paths, source hashes and verified function-line evidence for every row.

Original behavior for each row is **no corresponding script in the supplied original**. The following describes the overlay source and its likely role. Functionality is high confidence at the named source level; exact provenance, intended build integration and runtime success are unknown.

| Virtual filename | Blob | Confirmed behavior / likely reason for inclusion | Backend relevance |
| --- | --- | --- | --- |
| `gcore/spells/eqp_yaolan.py` | 068924c3 | Healing/shield callbacks, charge acceleration, temporary HP and speed buffs. Equipment simulation. | Gameplay rules, not auth or profile substitution. |
| `gcore/spells/eqp_liangzi.py` | 0a9b2efa | Recurring shields and cooldown reset on hero damage. Equipment simulation. | Gameplay only. |
| `gcore/spells/eqp_hp_guanghuan.py` | 34dcb258 | Area trigger and timed health-dependent buff selection, with death/rebirth handling. Equipment aura. | Gameplay only. |
| `gcore/spells/eqp_huoshen.py` | 666dc97c | Spell/attack event effects, extra damage and periodic area damage. Equipment simulation. | Gameplay only. |
| `gcore/spells/eqp_lianzhu.py` | 82bac339 | Attack-effect ratios trigger slowing and caster healing with melee/ranged variants. Equipment simulation. | Gameplay only. |
| `gcore/spells/eqp_dev_buff.py` | 90ebc04c | Monster/boss kills and allied-distance conditions add a stacking buff. Equipment simulation. “dev” alone does not mean a developer helper. | Gameplay only. |
| `gcore/spells/eqp_lengjing.py` | c7668cf2 | Chooses a low-health ally, applies shields and redirects a fraction of damage to caster. Equipment simulation. | Gameplay only. |
| `gcore/spells/eqp_xueqing.py` | cf17b0b1 | Marks an enemy after a debuff, reacts to allied damage and grants speed/healing on eligible kills. Equipment simulation. | Gameplay only. |
| `gcore/spells/pilihuo_passive_defend.py` | 933e0bf3 | Tracks marked victims and reacts to speed buffs. Alternate ability implementation. | Exact mode assignment unknown; no login/server bypass. |
| `gcore/spells/pilihuo_spl1_defend.py` | 9d388228 | Projectile crash damage to first and nearby targets, followed by buffs. Alternate ability implementation. | Exact mode assignment unknown. |
| `gcore/spells/pilihuo_spl3_defend.py` | 6ea7d36f | Achievement tracking and movement/position/effect state for a multi-step ability. | Exact mode assignment unknown. |
| `gcore/spells/pilihuo_spl3_1_defend.py` | 936c4729 | Completes triangular movement/target selection, damages targets and adjusts cooldown. | Exact mode assignment unknown. |
| `gcore/spells/pilihuo_spl4_defend.py` | f45c4891 | Finds marked targets, force-moves, then applies damage/buffs on animation hit. | Exact mode assignment unknown. |
| `gvisual/spells/xingjue_atk.py` | a3f7c5e4 | Resolves a muzzle effect and places it at a model socket. Visual support for changed attack code. | Visual behavior only. |
| `gvisual/spells/pilihuo_spl4.py` | ba2a88c0 | Auto-selection ranks targets by health and presence of a configured buff. Visual targeting support. | Gameplay targeting, not matchmaking. |
| `game_ui/dialog/prepare/personal_custom/tianmu.py` | 537f7166 | Reads player cosmetic ownership/buffs, previews effects, invokes activation/deactivation wrappers and opens preview. | Requires player data; activation uses ordinary server methods. |
| `game_ui/dialog/prepare/personal_custom/prepare_tianmu_head.py` | 75f2278f | Builds a current-player loading card and updates hero/skin. Cosmetic preview UI. | Uses existing profile, does not create one. |
| `game_ui/dialog/prepare/personal_custom/prepare_fake_loading.py` | b9f838e5 | Ten fixed preview cards, selected cosmetic effect and guide completion. Cosmetic loading preview. | Dummy display data only; guide flag can be saved through player machinery. No battle/match creation. |
| `game_ui/dialog/vs/tianmu_ctrl.py` | b808aa71 | Member/faction effects, loading-card frames and timed cooldown. Cosmetic loading controller. | Depends on member state; launches through combat UI; excludes watch/replay/reconnect. |
| `game_ui/components/tianmu_ui.py` | bcdae32b | Launch notification and show/stop UI callbacks. Cosmetic notification bridge. | NotifyServer uses local or network dispatch according to existing sync mode. |
| `both/utils/tianmu_util.py` | ce2751a8 | Collects cosmetic IDs, preloads effects and selects screen positions; excludes several map/mode classes. | Member/cosmetic data dependency; no fake authentication or RPC response. |

The files form three coherent groups: eight equipment modules, five alternate combat-ability modules plus two visual helpers, and six Tianmu cosmetic/UI helpers. Their likely inclusion is feature/build compatibility with the different Taiwan source set. It is not possible to distinguish ordinary vendor patch additions from revival-author additions using these two archives alone.

There is no revival-only login manager, account manager, server-list provider, transport implementation, synthetic online PlayerAvatar, fake lobby initializer or mock matchmaking service in this 21-file set. The highest-signal offline gate removals are in a modified existing login UI file, not a new script.
