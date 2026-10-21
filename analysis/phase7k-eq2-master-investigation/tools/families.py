"""Per-hero primitive sets, mechanic families and a greedy shared-primitive coverage curve.

Static analysis of recovered text and literal data only; nothing recovered is executed.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s  # noqa: E402
import roster as r  # noqa: E402

# Presentation-only primitives: the server must still emit their notifications, but they hold
# no authoritative state (sfx, camera, UI, sound, achievements, health-bar styling).
PRESENTATION_PREFIX = (
    'Action_Create', 'Action_Destroy', 'Action_SetCamera', 'Action_NotifyCamera', 'Action_PauseCamera',
    'Action_StopCamera', 'Action_CustomCamera', 'Action_SetPauseAndPyFlow', 'Action_AddHeroAchievement',
    'Action_HeroAchievement', 'Action_PostSound', 'Action_PostUnitSound', 'Action_SetUISpellPowered',
    'Action_ShowChargeTime', 'Action_NotifySetResBarColor', 'Action_SetBloodbar', 'Action_SetUnitBloodBar',
    'Action_ReplaceBloodBar', 'Action_ResumeBloodBar', 'Action_AddBloodbar', 'Action_DelBloodbar',
    'Action_AddCombatText', 'Action_AddCombatNumber', 'Action_SetModelShader', 'Action_SetShadowVisible',
    'Action_SetWeaponVisible', 'Action_SetFx', 'Action_SetBulletFx', 'Action_SetSocketSfx', 'Action_ResetPointSfx',
    'Action_SetTargetAllSfx', 'Action_UnitModelSetSfx', 'Action_SetBlockWallClipFx', 'Action_RestartBuffSfx')
# ...except these Create* actions, which create authoritative objects.
AUTHORITATIVE_CREATE = {
    'Action_CreateSmartGuidedBullet', 'Action_CreateCrashUnitBullet', 'Action_CreateTrackBullet',
    'Action_CreatePhyAccBullet', 'Action_CreatePhyAccBulletBySourcePos', 'Action_CreateAccStraightBullet',
    'Action_CreateSecondaryBezierBullet', 'Action_CreateBullet', 'Action_CreateAccGuidBullet',
    'Action_CreateTanTanBullet', 'Action_CreateCirclePathBullet', 'Action_CreateSummon', 'Action_CreateSummon3',
    'Action_CreatePet', 'Action_CreateSlowRegion', 'Action_CreateTeleportPortal', 'Action_CreateUnitCrossSight',
    'Action_CreateSubModel', 'Action_DestroyBullet'}
GUIDED = {'Action_CreateSmartGuidedBullet', 'Action_CreateAccGuidBullet'}
OTHER_BULLETS = {
    'Action_CreateCrashUnitBullet', 'Action_CreateTrackBullet', 'Action_CreatePhyAccBullet',
    'Action_CreatePhyAccBulletBySourcePos', 'Action_CreateAccStraightBullet', 'Action_CreateSecondaryBezierBullet',
    'Action_CreateBullet', 'Action_CreateTanTanBullet', 'Action_CreateCirclePathBullet',
    'Action_NotifyBatchCreateBullets'}
HOOK_EVENTS = ('ev:ON_MAKE_DAMAGE', 'ev:ON_TAKE_DAMAGE', 'ev:ON_ATK_DAMAGE', 'ev:ON_UNIT_DIE', 'ev:ON_KILL_UNIT',
               'ev:ON_BEFORE_MAKE_DAMAGE', 'ev:ON_BEFORE_TAKE_DAMAGE', 'ev:ON_ATK_EFFECT_DAMAGE')


def has(a, *names):
    return any(n in a for n in names)


FAMILY_RULES = [
    ('F01 direct target/shape damage', lambda a, f: has(a, 'Action_DealDamage') and has(a, 'Action_SelectTarget')),
    ('F02 guided projectile', lambda a, f: bool(GUIDED & a)),
    ('F03 skillshot/crash/path projectile', lambda a, f: bool(OTHER_BULLETS & a)),
    ('F04 self dash/leap/force move', lambda a, f: has(a, 'Action_ForceMove', 'Action_RockerMove')),
    ('F05 knockback/knockup/pull', lambda a, f: has(a, 'Action_KnockMove', 'Action_KnockMove_One',
                                                  'Action_TrackKnockMove_One', 'Action_BounceMove') or 'knockup' in f),
    ('F06 teleport/blink', lambda a, f: has(a, 'Action_Teleport')),
    ('F07 attribute buff/debuff', lambda a, f: 'buff:attr' in f),
    ('F08 crowd-control effect', lambda a, f: any(x.startswith('effect:') for x in f)),
    ('F09 shield', lambda a, f: 'buff:shield' in f or has(a, 'Action_ModifyBuffShieldValue')),
    ('F10 heal/cure', lambda a, f: has(a, 'Action_DealCure', 'Action_DealDirectCure')),
    ('F11 DoT/tick callback', lambda a, f: 'buff:damage' in f or 'buff:callback' in f),
    ('F12 spell switch/recast/charges', lambda a, f: has(a, 'Action_SwitchSpell') or 'charge' in f or 'amount' in f),
    ('F13 cooldown manipulation', lambda a, f: has(a, 'Action_ResetSpellCooldown', 'Action_ReduceCooldown',
                                                   'Action_ReduceSpellAmountCooldown')),
    ('F14 damage/kill event hooks', lambda a, f: any(e in f for e in HOOK_EVENTS)),
    ('F15 area trigger/zone', lambda a, f: has(a, 'Action_AddTriggerUnit', 'Action_AddTriggerCircle',
                                               'Action_AddTriggerRect', 'Action_CreateSlowRegion',
                                               'Action_AddBulletTriggerRect', 'Action_AddBulletTriggerCircle',
                                               'Action_AddTriggerShield')),
    ('F16 summon/pet/clone', lambda a, f: has(a, 'Action_CreateSummon', 'Action_CreateSummon3', 'Action_CreatePet',
                                              'Action_CloneUnit') or 'summon' in f),
    ('F17 collision-changing obstacle', lambda a, f: has(a, 'Action_AddRadiusObstacle', 'Action_AddRectangleObstacle',
                                                         'Action_AddRectangleObstacleGroup', 'Action_DelObstacle',
                                                         'Action_AddBlockWall', 'Action_RemoveSysPolygonObstacle',
                                                         'Action_RecoverAllSysPolygonObstacle',
                                                         'Action_ReomveObstacleByTileId')),
    ('F18 stealth/sight/grass', lambda a, f: has(a, 'Action_AddSightSpot', 'Action_AddUnitSight',
                                                 'Action_ChangeUnitSight', 'Action_CreateUnitCrossSight',
                                                 'Action_SetUnitVisible', 'Action_QueryGrass', 'Action_GetGrass')
     or bool({'effect:invisible', 'effect:weak_invisible', 'effect:sharesight'} & f)),
    ('F19 control/vehicle/drive move', lambda a, f: has(a, 'Action_SwitchCtrlUnit', 'Action_DriveMove',
                                                        'Action_BindUnit', 'Action_FollowMove', 'Action_CircleMove',
                                                        'Action_WayPointMove', 'Action_StartAI',
                                                        'Action_StartFollowAI')),
    ('F20 layer/different space', lambda a, f: has(a, 'Action_SetParentTile', 'Action_ReleaseLayerTile',
                                                   'Action_SetDifferentSpaceInfo', 'Action_GetDifferentSpaceUnits',
                                                   'Action_SetDifferentSpaceVisible')),
    ('F21 model/transform', lambda a, f: has(a, 'Action_ChangeModel', 'Action_CreateSubModel',
                                             'Action_BindUnitModel') or 'buff:model' in f),
    ('F22 resource (non-mana) mechanics', lambda a, f: has(a, 'Action_ModifyResource', 'Action_ModifyMaxRes',
                                                           'Action_CostResource')),
    ('F23 global event subscription', lambda a, f: has(a, 'Action_SubscribeGlobalEvent',
                                                       'Action_PublishGlobalEvent')),
    ('F24 fake death/reborn/special lifecycle', lambda a, f: has(a, 'Action_RegisterUnitFakeReborn', 'Action_KillUnit')
     or bool({'ev:ON_UNIT_FAKE_DIE', 'ev:ON_DUYE_FAKE_DIE'} & f)),
]


def is_presentation(action):
    return action.startswith(PRESENTATION_PREFIX) and action not in AUTHORITATIVE_CREATE


def hero_sets(h, sc, spells, buffs):
    codes = set(h['scripts']) | set(h['util_scripts'])
    acts, feats = set(), set()
    for c in codes:
        x = sc.get(c, {})
        acts.update(x.get('actions', {}))
        feats.update('native:' + n for n in x.get('native_direct', []))
        feats.update('ev:' + e for e in x.get('events', []) if e.startswith('ON_'))
    for i in h['spell_ids']:
        p = spells[i]
        for k in ('knockup', 'summon', 'knock'):
            if k in p:
                feats.add(k)
        if p.get('is_charge'):
            feats.add('charge')
        if p.get('cooldown_amount'):
            feats.add('amount')
        for fm in p.get('force_move') or ():
            if isinstance(fm, dict):
                feats.add('fm_type:%s' % fm.get('type'))
        for d in p.get('damage') or ():
            if isinstance(d, dict):
                feats.add('dmg_type:%s' % d.get('type'))
    for b in h['buff_ids']:
        feats.update('buff:' + c for c in (buffs[b].get('buff_code_name_list') or ()))
        for e in buffs[b].get('effect') or ():
            if isinstance(e, dict):
                feats.add('effect:%s' % e.get('name'))
    return codes, acts, feats


def main():
    ro = json.loads((s.DATA / 'hero_roster.json').read_text(encoding='utf-8'))
    sc = json.loads((s.DATA / 'spell_scripts.json').read_text(encoding='utf-8'))
    spells, _ = r.merged('SpellProto')
    buffs, _ = r.merged('BuffProto')
    open_ids = set(ro['open_hero']['allhero']['heroes'])
    lists = s.table('game_data/MapHeroListProto.py')[0]
    bai = set(lists['benefitaihero']['heroes'])
    pay = set(lists['pay_hero_list']['heroes'])
    out = {}
    for hid, h in ro['roster'].items():
        if int(hid) not in open_ids:
            continue
        codes, acts, feats = hero_sets(h, sc, spells, buffs)
        auth = sorted(a for a in acts if not is_presentation(a))
        pres = sorted(a for a in acts if is_presentation(a))
        fams = [name for name, rule in FAMILY_RULES if rule(acts, feats)]
        out[hid] = dict(name=h['name'], pinyin=h['pinyin'], lines=h['lines'], scripts=len(codes),
                        spell_rows=h['spell_rows'], buff_rows=len(h['buff_ids']),
                        authoritative_actions=auth, presentation_actions=pres, features=sorted(feats),
                        families=fams, benefit_ai=int(hid) in bai, pay_hero=int(hid) in pay)
    prim = Counter(p for h in out.values() for p in set(h['authoritative_actions']) | set(h['features']))

    def need(k):
        return set(out[k]['authoritative_actions']) | set(out[k]['features'])

    have, order, remaining = set(), [], set(out)
    while remaining:
        best = min(remaining, key=lambda k: (len(need(k) - have), out[k]['lines'], k))
        new = need(best) - have
        have |= new
        order.append(dict(hero=best, name=out[best]['name'], new_primitives=len(new), cumulative=len(have),
                          benefit_ai=out[best]['benefit_ai'], new=sorted(new)))
        remaining.discard(best)
    fam_count = Counter(f for h in out.values() for f in h['families'])
    singletons = sorted(p for p, n in prim.items() if n == 1)
    res = dict(open_heroes=len(out), heroes=out, primitive_frequency=dict(sorted(prim.items(), key=lambda kv: (-kv[1], kv[0]))),
               family_frequency=dict(sorted(fam_count.items())), singleton_primitives=singletons,
               greedy_order=order)
    (s.DATA / 'hero_families.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    print(len(out), 'open heroes;', len(prim), 'distinct authoritative primitives/features;',
          len(singletons), 'used by exactly one hero')
    for k, v in sorted(fam_count.items()):
        print(v, k)


if __name__ == '__main__':
    main()
