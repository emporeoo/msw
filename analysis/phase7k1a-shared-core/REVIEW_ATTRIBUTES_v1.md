# Independent attributes and buff review v1

2026-10-22. Parent paused production/tool changes for this snapshot. Read-only except this report. No recovered code execution, DB, native probe, client/device, full phase suite, staging or commit.

**Verdict: REQUIRED CORRECTIONS before exposing attribute buffs through live abilities.** Numeric modifier/service tests are useful, but cleanup and fail-closed paths are incomplete. The existing recall-only allowlist must remain unchanged until these are resolved and legacy damage consumers are integrated.

## Verification

32 focused offline tests passed: test_kit_attributes 9, test_cooldown_amounts 8, test_kit_core_v2 15, zero failures/errors/skips/expected failures (4.762 s). Used `.venv\Scripts\python.exe -X utf8` with unittest. These do not establish full regression or live gameplay behavior.

Read the pinned modifier decompile, attribute triggers, mod_system, buff_system, and death removal source as text. The new extraction pins resolve mod_data, attr_trigger and AttrProto by hash; attribute notification codes cover every extracted default. The decompiler's collection/mutex fallthrough is known unreliable. I did not independently redisassemble the normalized Python-2 bytecode, so the entire modifier implementation is **not independently bytecode-confirmed** by this pass. Hand arithmetic tests support the tested operations; no dedicated-server/native geometry parity is claimed.

## Findings

### A1 (P2): ordinary attribute buffs survive death

CONFIRMED: KitCore.died ends the current spell but does not clear other buffs. Offline reproduction: add real 100161 for 10000 ms, call core.died(11), then buff 100161 and effective damage_reduce=0.8 both remain. Neither 100161 nor 100162 has force_reserve_on_died. Recovered death_system._DeathRemove calls buff_system.ClearAllBuff, which deletes ordinary buffs and retains only explicitly reserved hero buffs.

This can retain mitigation or other temporary attributes across death/rebirth until expiry. Existing recall cleanup happens through recall SpellEnd and does not solve general buff death cleanup. Implement source-ordered death removal for ordinary buffs, preserve explicit reserve semantics, and cover modifiers/notifications/timers and rebirth. Keep client effects and stats consistent.

### A2 (P2): deletion can lose the buff record before modifier removal refuses

CONFIRMED: add_buff preflights ON_BEFORE_MODIFY_ATTR/ON_AFTER_MODIFY_ATTR hooks only when creating the buff. If an unsupported/replacing hook is subscribed after addition, del_buff pops the buff before calling attributes.modify to remove its changes. A refusal there leaves a live modifier without a buff record for subsequent removal.

Reproduction: add 100161; register ON_BEFORE_MODIFY_ATTR callback replacing removal with a speed/val modification; call del_buff. UnsupportedCombat is raised for the unported speed trigger, but kit.buffs is now empty while effective damage_reduce stays 0.8. A later timer callback finds no buff and cannot recover it. The callback itself is project-authored scratch code, not recovered execution.

Preflight removals against the current hook/trigger state before popping or emitting effects; reject unported lifecycle hooks symmetrically on both add/remove, and make a multi-attribute update transactional with respect to known unsupported branches. Addition's current prepare loop validates individual unmodified snapshots only; it does not guarantee that later attribute triggers/callbacks cannot fail after a prior change has committed. Do not claim general atomic buff mutation from the one unsupported-speed test.

### A3 (P2): cd_reduce retiming ignores can_cd_reduce=False

CONFIRMED: KitAttributes._trigger computes max_real_cd as int(base*(1-new)) for every active slot, while StartSpellCooldown itself honors can_cd_reduce=False. Source attr_trigger obtains max_real_cd through spellGetMaxCooldownReal, which also honors that flag. Thus the reset and reduction calculations use different maxima in the port.

Offline isolated reproduction uses existing 100121 with only can_cd_reduce temporarily set False: start 6000 ms cooldown at tick0, advance tick to2000, modify cd_reduce from0 to0.2. Source trigger arithmetic yields remaining 4000*(1-0.2)=3200 ms; port leaves4400 ms. Recovered real QWER rows with this flag exist, including 111811-111815, so this is not an impossible generic configuration. None of those heroes is enabled by this test.

Use one source-compatible max-real cooldown helper for both retiming arithmetic and StartCD. Respect passive and per-spell reduction eligibility and current source maximum overrides. Add an eligible/ineligible retiming test before the service is used by other kits.

## Integration assessment

CONFIRMED: actual 100161/100162 pure damage_reduce pctr rows stack to0.64 and expire to0.8 then1 in the existing test; KitDamage consumes those values. Recall still passes its focused checks. Existing notify-only buffs remain a narrow subset.

INCOMPLETE: legacy basic attacks, towers and wave damage do not consume all new general attribute modifiers. The parent explicitly identified this gate. A buff-service unit test with KitDamage cannot justify live mitigation while another incoming damage path ignores it. Do not add attribute-buff abilities to live allowlists until every reachable affected damage path consumes the same effective attributes or fails closed before mutation.

Safest next sequence within checkpoint C:

1. Fix A1/A2 cleanup and refusal atomicity; add death, callback-subscription-after-add and multi-attribute refusal cases using source-derived rows where available.
2. Fix A3 with a shared cooldown calculation path and preserve source notification order.
3. Centralize effective attribute reads at existing damage consumers with flag-off behavior unchanged, then verify physical/magic/real reduction and immunity interactions across hero/basic/tower/wave paths. Independently review that integration before enabling a buff ability.
4. Verify lifetime/cancellation across death, rebirth and match shutdown with existing historical contracts preserved; run the latest full suite under a fresh label.

Other limits: direct attribute hook replacement is intentionally source-sequential and can alter which attributes change. General callback semantics, lethal max-health modification, modifier persistence, equipment interaction and derived attribute synchronization need consumer-specific coverage. This report does not grant any geometry bound or reduce assignment coverage.

## Exact reviewed hashes (SHA-256)

```text
024cb44fd623144725e93cd58411dc1fcd77f77770bf1c41736f9547d591d15a  server/combat_gateway/kit_attributes.py
2ef581be46c4e93a4368cfa584b1025f5c8b66b62675298dfdb5e078e8425168  server/combat_gateway/kit_core.py
e9ad40945161becf6981ea7568a5ea9c309f8d7b26eb4febf712d2f7e19f6d09  server/combat_gateway/kit_core_data.json
436cd3ce227c5e7841e7ccea08981901727bb03bcea35681c2bce926f2d7e064  server/combat_gateway/match_economy.py
cf231858e6a8e39a054373ee0ff4d0bb9e20fd2d2effb432a194db64f8736c91  analysis/phase7k1a-shared-core/test_kit_attributes.py
5512d93bc0d402d3ab7e6dcbca718bc8f07de3a42d933a02265bd7b6744ec871  analysis/phase7k1a-shared-core/extract_core_data.py
b7413218ecadaf4d9ae1e54ee46ce4ffb4f7bfea5d74d32ae3401da71a164d04  analysis/phase7k1a-shared-core/test_cooldown_amounts.py
18dc4be2370acea2946f4b679546b6199a402280a3d563629449e06fdf65d711  analysis/phase7k1a-shared-core/test_kit_core_v2.py
c341ae8e83a06a81c1f0b9bb67b2192aa74a3d3d96a562dcb30ff6232d417172  recovered-client/original/py/84b05cb8.py
b9ec3b5005f8783a96bf20079d0636c1698362612ee12ba2be7e9478ae7bb30f  recovered-client/original/py/3bf1b4b8.py
1b7a7747eb3de8bc0481adf8863a49cbeadc8ea567e818d21ab124c57f94cf60  recovered-client/original/py/6832c884.py
cf89176aab9f390888dc27403727d5887713a75519a160fe68047a679bf382b7  recovered-client/original/py/f3484e0b.py
4216204488469a4650b74322d364bad2b0b1897cac8cc18408937a9e00956177  dump/script-decoder/p4-folded-constants-v1/original/py/4bf6b2f4.py
94f72d9e1302f77d7b3afb7a0c82c4b4f4812d820c7f3c4b1de1fa51102b6642  dump/script-decoder/p4-folded-constants-v1/original/py/51b65e1b.py
```
