"""Phase 7I-1 tower-combat contracts.

Every numeric expectation is produced by ``tower_oracle`` from the pinned tables, never by
reading the implementation's own result object. Historical test files are not touched.

The independent review replaced the delivered contracts that encoded source misreadings:
penetration, the execute addition, stack limits, tower defence, tower armour, the guard-town
share, warm-up re-arming, the tower-kill record and the production attack path. See
``analysis/phase7i1-tower-combat/FINAL_REVIEW.md``.
"""
import importlib.util
import json
import math
from pathlib import Path
from types import SimpleNamespace
import unittest

from server.combat_gateway.attack_input import receive
from server.combat_gateway.combat_damage import ActionContext, UnsupportedCombat
from server.combat_gateway.hero_lifecycle import well_position
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_phase7f2_attack import attack

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7i1-tower-combat'


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ORACLE = _load('phase7i1_tower_oracle', PHASE / 'tower_oracle.py')
FIXTURE = _load('phase7i1_fixture', PHASE / 'fixture.py')
DATA = json.loads((ROOT / 'server/combat_gateway/tower_data.json').read_text())
ATTACK = json.loads((ROOT / 'server/combat_gateway/basic_attack_data.json').read_text())
TOWER = FIXTURE.BUILDING_TIER_1_LANE_1          # faction 1, 4063, radius 80
ENEMY_TOWER = FIXTURE.BUILDING_TIER_1_LANE_1_ENEMY  # faction 2, 4066, radius 80
ENEMY_HERO = 16
HUMAN = 11
ACTIVATE = DATA['constants']['ACTIVATE_NEED_TIME']


def names(runtime, start=0):
    return [name for _, _, name, _ in runtime.journal[start:]]


def drive(runtime, until, step=66):
    now = (runtime.last_seen_ms or 0) or 0
    while now + step <= until:
        now += step
        runtime.advance_to(now)
    if now != until:
        runtime.advance_to(until)


def step(runtime, ms=66):
    runtime.advance_to((runtime.last_seen_ms or 0) + ms)


def frame(engine, runtime):
    """Advance until exactly one more combat frame has run."""
    tick = engine.tick
    while engine.tick == tick:
        step(runtime, 33)


def place(engine, guid, x, z):
    hero = engine.heroes[guid]
    hero.x, hero.z = x, z
    return hero


def near(engine, tower_guid, guid, offset=30.0):
    building = engine.towers.buildings.units[tower_guid]
    return place(engine, guid, building['x'] + offset, building['z'])


def pinned(guid_or_unit, engine=None):
    unit_id = engine.towers.buildings.units[guid_or_unit]['unit_id'] if engine else guid_or_unit
    tower = DATA['towers'][str(unit_id)]
    return tower, DATA['spells'][str(tower['atk1'])]


def expected_hit(engine, tower_guid, hero, amount):
    tower, spell = pinned(tower_guid, engine)
    stack = DATA['buffs'][str(spell['buff_id'][0])]
    main, addition = ORACLE.tower_hit_damage(tower, spell, hero.armor, hero.max_health, amount,
                                             stack['max_amount'], DATA['attr_defaults'])
    return main + addition


def opening_protections(engine, tower_guid):
    tower, _ = pinned(tower_guid, engine)
    rows = []
    for passive in tower['passive_buffs']:
        for buff_id in passive['buff_id']:
            buff = DATA['buffs'][str(buff_id)]
            rows += [(a['value'], 0, buff['max_duration']) for a in buff['attr']]
    return tower['bd_damage_reduce'], rows


def human_at_tower(engine, runtime, tower_guid=ENEMY_TOWER, gap=None):
    """Bind the human's attack owner and stand it ``gap`` outside the tower's model radius."""
    building = engine.towers.buildings.units[tower_guid]
    radius = engine.towers.buildings.mapper_buildings[tower_guid]['model_radius']
    gap = ATTACK['distance'] * .5 if gap is None else gap
    hero = engine.heroes[HUMAN]
    movement = Movement(hero.guid, hero.actor_guid, building['x'] + radius + gap,
                        building['z'], 36)
    engine.attacks.bind_owner(movement)
    runtime.register_lane(movement, 1)
    place(engine, HUMAN, movement.x, movement.z)
    return hero, movement


def send_attack(engine, movement, guid):
    return receive(attack(movement, SimpleNamespace(guid=guid)), movement, engine)


def until(runtime, predicate, limit):
    while not predicate() and (runtime.last_seen_ms or 0) < limit:
        step(runtime)


class StartupTests(unittest.TestCase):
    def test_every_tower_owns_its_source_spell_and_stat(self):
        engine, _ = FIXTURE.full_match()
        towers = engine.towers
        expected = DATA['towers']
        started = {towers.row(g).unit_id for g in towers.spells}
        self.assertEqual(started, {int(u) for u in expected})
        for guid, spell in towers.spells.items():
            row = towers.row(guid)
            tower, spell_row = pinned(guid, engine)
            self.assertEqual(spell.spell_id, tower['atk1'])
            # ``InitBuildingTriggers``: warn = shape[0].data1, attack = shape[1].data1.
            self.assertEqual(spell.attack_radius,
                             float(spell_row['shape'][1]['data1']['lambda'].split(':', 1)[1]))
            self.assertEqual(spell.warn_radius,
                             float(spell_row['shape'][0]['data1']['lambda'].split(':', 1)[1]))
            self.assertEqual(spell.stack.add_per, spell_row['user_defined'][0])
            self.assertEqual(spell.reduce_ratio, spell_row['user_defined'][1])
            self.assertEqual(spell.stack.buff_id, spell_row['buff_id'][0])
            self.assertEqual((spell.stack.max_amount, spell.stack.max_duration), (3, 3000))
            self.assertEqual(spell_row['spell_type'], 1)  # NORMAL: ON_ATK_DAMAGE fires
            self.assertEqual(row.level, 0)
            self.assertEqual(towers.max_hp(guid), towers.buildings.hp_max(guid))

    def test_startup_populates_the_7e1_tower_spell_hook(self):
        engine, _ = FIXTURE.full_match()
        hook = engine.towers.buildings.building_spell_dict
        for guid in engine.towers.spells:
            self.assertEqual(hook[guid], engine.towers.spells[guid].spell_id)

    def test_startup_does_not_consume_the_shared_guid_stream(self):
        """Sealed goldens and cure allocation depend on the accepted GUID sequence."""
        engine, _ = FIXTURE.full_match()
        self.assertEqual(engine.guids.allocate(), 66)
        self.assertEqual(sorted(s.spell_guid for s in engine.towers.spells.values()),
                         sorted(900000 - g for g in engine.towers.spells))

    def test_no_soldier_defence_and_opening_protection_follow_the_source_pctr(self):
        """``_ModifyBuildingDefenseAttr(tower, False)`` *adds* ``bd_damage_reduce``.

        The delivered contract asserted 1.0 (a remove); ``modUpdateAttr``'s fourth argument
        is ``is_add`` and ``UpdateResult`` multiplies ``1 - pctr``. The passive
        ``common_add_buff`` adds a further 180 s ``damage_reduce`` ``pctr``.
        """
        engine, runtime = FIXTURE.full_match()
        for guid in engine.towers.spells:
            bd, protections = opening_protections(engine, guid)
            for now in (0, 179999, 180000):
                self.assertAlmostEqual(engine.towers.damage_reduce(guid, now),
                                       float(ORACLE.tower_damage_reduce(bd, protections, now)))
        self.assertAlmostEqual(engine.towers.damage_reduce(ENEMY_TOWER, 0), 0.3 * 0.4)
        self.assertAlmostEqual(engine.towers.damage_reduce(ENEMY_TOWER, 180000), 0.3)

    def test_non_tower_buildings_do_not_start_combat(self):
        engine, _ = FIXTURE.full_match()
        for guid in engine.towers.buildings.units:
            if guid not in engine.towers.spells:
                self.assertFalse(engine.towers.is_tower(guid))


class TargetTests(unittest.TestCase):
    def test_friendly_hero_is_never_targeted(self):
        engine, runtime = FIXTURE.full_match()
        ally = near(engine, TOWER, 11)
        drive(runtime, 4000)
        self.assertEqual(engine.towers.spells[TOWER].attacks, 0)
        self.assertEqual(ally.health, ally.max_health)

    def test_dead_hero_is_not_targeted(self):
        engine, runtime = FIXTURE.full_match()
        hero = near(engine, TOWER, ENEMY_HERO)
        hero.is_dead = True
        drive(runtime, 3000)
        self.assertEqual(engine.towers.spells[TOWER].attacks, 0)

    def test_hero_outside_the_attack_radius_is_not_targeted(self):
        engine, runtime = FIXTURE.full_match()
        near(engine, TOWER, ENEMY_HERO, offset=200.0)
        drive(runtime, 3000)
        self.assertEqual(engine.towers.spells[TOWER].attacks, 0)

    def test_radius_edge_includes_hero_radius_tolerance(self):
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        near(engine, TOWER, ENEMY_HERO, offset=spell.attack_radius + 6.0)
        drive(runtime, 2000)
        self.assertGreater(spell.attacks, 0)

    def test_attack_radius_edge_excludes_beyond_tolerance(self):
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        near(engine, TOWER, ENEMY_HERO, offset=spell.attack_radius + 8.0)
        drive(runtime, 2000)
        self.assertEqual(spell.attacks, 0)

    def test_nearest_hero_is_selected_when_two_are_in_range(self):
        engine, runtime = FIXTURE.full_match()
        building = engine.towers.buildings.units[TOWER]
        place(engine, 17, building['x'] + 60.0, building['z'])
        place(engine, ENEMY_HERO, building['x'] + 10.0, building['z'])
        drive(runtime, 1500)
        self.assertEqual(engine.towers.spells[TOWER].target_guid, ENEMY_HERO)

    def test_valid_current_target_is_retained(self):
        engine, runtime = FIXTURE.full_match()
        building = engine.towers.buildings.units[TOWER]
        place(engine, ENEMY_HERO, building['x'] + 60.0, building['z'])
        drive(runtime, 1500)
        self.assertEqual(engine.towers.spells[TOWER].target_guid, ENEMY_HERO)
        place(engine, 17, building['x'] + 5.0, building['z'])
        drive(runtime, 2000)
        self.assertEqual(engine.towers.spells[TOWER].target_guid, ENEMY_HERO)

    def test_unselectable_current_target_falls_through_to_the_nearest(self):
        """The delivered code returned None here and the tower stopped firing."""
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        building = engine.towers.buildings.units[TOWER]
        first = place(engine, ENEMY_HERO, building['x'] + 10.0, building['z'])
        place(engine, 17, building['x'] + 60.0, building['z'])
        drive(runtime, 1500)
        self.assertEqual(spell.target_guid, ENEMY_HERO)
        first.no_select = True
        until(runtime, lambda: spell.target_guid == 17, 6000)
        self.assertEqual(spell.target_guid, 17)
        fired = [r['target'] for r in engine.towers.results if r.get('event') == 'fire']
        self.assertEqual(fired[-1], 17)

    def test_hate_hero_is_selected_over_a_nearer_hero(self):
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        building = engine.towers.buildings.units[TOWER]
        place(engine, ENEMY_HERO, building['x'] + 60.0, building['z'])
        place(engine, 17, building['x'] + 5.0, building['z'])
        drive(runtime, 200)
        spell.target_guid = None
        engine.towers.mark_hate(spell, ENEMY_HERO)
        target = engine.towers._find_attack_target(spell)
        self.assertEqual(target['guid'], ENEMY_HERO)

    def test_enemy_hero_damaging_an_allied_hero_in_range_draws_the_tower(self):
        """``_OnEnemyHeroMakeDamageInTower`` reached through the production damage path."""
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[ENEMY_TOWER]
        building = engine.towers.buildings.units[ENEMY_TOWER]
        place(engine, 17, building['x'] + 10.0, building['z'])       # nearer, never hit
        human = place(engine, HUMAN, building['x'] + 60.0, building['z'])
        victim = place(engine, ENEMY_HERO, building['x'] + 20.0, building['z'])
        frame(engine, runtime)
        self.assertIn(HUMAN, spell.hero_enemy_set)
        context = ActionContext(human, 100101, 1, True, False, 'phase7i1 hate', None, 'hit')
        with engine.lock:
            engine._apply_health(context, victim, 10, 1, True, True)
        self.assertEqual(spell.hate_heroes, [HUMAN])
        self.assertEqual(spell.target_guid, HUMAN)
        frame(engine, runtime)
        self.assertEqual(spell.target_guid, HUMAN)
        self.assertEqual(spell.hate_heroes, [])

    def test_hate_requires_the_damaged_ally_inside_the_tower_area(self):
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[ENEMY_TOWER]
        building = engine.towers.buildings.units[ENEMY_TOWER]
        human = place(engine, HUMAN, building['x'] + 60.0, building['z'])
        victim = place(engine, ENEMY_HERO, building['x'] + 86.0, building['z'])
        frame(engine, runtime)
        context = ActionContext(human, 100101, 1, True, False, 'phase7i1 hate', None, 'hit')
        with engine.lock:
            engine._apply_health(context, victim, 10, 1, True, True)
        self.assertEqual(spell.hate_heroes, [])


class AttackTimingTests(unittest.TestCase):
    def test_warm_up_uses_the_source_activate_delay(self):
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        near(engine, TOWER, ENEMY_HERO)
        drive(runtime, 66)
        self.assertEqual(spell.active_state, 1)  # ST_ACTIVATING
        event = next(r for r in engine.towers.results if r.get('event') == 'activating')
        self.assertEqual(event['due'], 66 + ACTIVATE)

    def test_timer_phase_fires_in_the_same_frame_the_warm_up_ends(self):
        """``UpdateFrame_TimerMgr`` precedes ``UpdateFrame_Buildings`` in one frame."""
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        near(engine, TOWER, ENEMY_HERO)
        until(runtime, lambda: spell.attacks, 5000)
        active = next(r['tick'] for r in engine.towers.results if r.get('event') == 'active')
        fire = next(r['tick'] for r in engine.towers.results if r.get('event') == 'fire')
        self.assertEqual(active, fire)
        self.assertGreaterEqual(fire - 66, ACTIVATE)

    def test_leaving_and_reentering_waits_the_warm_up_again(self):
        """An emptied enemy set returns the tower to ``ST_INACTIVE`` (delivered: never)."""
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        hero = near(engine, TOWER, ENEMY_HERO)
        until(runtime, lambda: spell.attacks, 5000)
        near(engine, TOWER, ENEMY_HERO, offset=300.0)
        drive(runtime, (runtime.last_seen_ms or 0) + 2000)
        self.assertEqual(spell.active_state, 0)
        self.assertIsNone(spell.target_guid)
        near(engine, TOWER, ENEMY_HERO)
        mark = len(engine.towers.results)
        before = spell.attacks
        until(runtime, lambda: spell.attacks > before, (runtime.last_seen_ms or 0) + 5000)
        rows = engine.towers.results[mark:]
        entry = next(r['tick'] for r in rows if r.get('event') == 'activating')
        fire = next(r['tick'] for r in rows if r.get('event') == 'fire')
        self.assertGreaterEqual(fire - entry, ACTIVATE)
        self.assertTrue(hero.health < hero.max_health)

    def test_cooldown_matches_the_source_formula_and_is_repeated(self):
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        tower, _ = pinned(TOWER, engine)
        near(engine, TOWER, ENEMY_HERO)
        until(runtime, lambda: spell.attacks >= 3, 20000)
        expected = ORACLE.cooldown_ms(tower['attr']['atk_speed'], DATA['constants']['MAX_ATK_SPEED'])
        fires = [row['tick'] for row in engine.towers.results if row.get('event') == 'fire']
        self.assertAlmostEqual(spell.cd_time, fires[-1] + float(expected), places=6)
        for a, b in zip(fires, fires[1:]):
            self.assertGreaterEqual(b - a, float(expected))
            self.assertLess(b - a, float(expected) + 66 + 1)

    def test_bullet_payload_uses_the_client_ebulletdata_contract(self):
        """Live-found (review-1, and attempt-6 before it): string keys raised ``KeyError: 21``."""
        import msgpack
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        near(engine, TOWER, ENEMY_HERO)
        until(runtime, lambda: spell.attacks, 5000)
        frame = next(f for _, _, n, f in runtime.journal if n == 'NotifyCreateBullet')
        payload = frame.payload if hasattr(frame, 'payload') else frame
        bullet = DATA['constants']['EBulletData']
        native = json.loads((PHASE / 'native_bullet_types.json').read_text())['values']
        fire = next(r for r in engine.towers.results if r.get('event') == 'fire')
        expected = {bullet['BULLET_TYPE']: native['BULLET_TYPE_SMART_GUIDED'],
                    bullet['TARGET_UNIT_GUID']: ENEMY_HERO, bullet['CASTER_GUID']: TOWER,
                    bullet['FACTION']: 1, bullet['SPELL_ID']: spell.spell_id,
                    bullet['BULLET_GUID']: fire['bullet'], bullet['SFX_PROTO_IDX']: 0,
                    bullet['BULLET_PROTO_IDX']: 0}
        self.assertIn(msgpack.packb(expected, use_bin_type=True), bytes(payload))

    def test_bullet_arrival_uses_the_source_missile_speed(self):
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        near(engine, TOWER, ENEMY_HERO, offset=50.0)
        until(runtime, lambda: spell.attacks, 5000)
        fire = next(r for r in engine.towers.results if r.get('event') == 'fire')
        _, spell_row = pinned(TOWER, engine)
        self.assertEqual(spell_row['missile'][0]['speed'], 100.0)
        self.assertEqual(fire['due'] - fire['tick'], 500)


class DamageTests(unittest.TestCase):
    def test_damage_follows_the_source_stack_resistance_and_addition_oracle(self):
        """Main ``damage[4]`` plus the merged REAL ``damage[5]``, stack capped at 3."""
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        hero = near(engine, TOWER, ENEMY_HERO)
        dealt = []
        seen = 0
        while spell.hits < 6 and (runtime.last_seen_ms or 0) < 30000:
            frame(engine, runtime)
            if spell.hits > seen:
                seen = spell.hits
                dealt.append(spell.last_damage['damage'])
                hero.health = hero.max_health  # keep the victim alive to observe the cap
        expected = [expected_hit(engine, TOWER, hero, amount) for amount in range(6)]
        self.assertEqual(dealt, expected)
        self.assertEqual(expected[:4], [412, 577, 744, 909])
        self.assertEqual(expected[4:], [909, 909])
        self.assertEqual(spell.stack.amount, 3)

    def test_stack_expires_three_seconds_after_the_last_hit(self):
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        hero = near(engine, TOWER, ENEMY_HERO)
        until(runtime, lambda: spell.hits >= 2, 10000)
        self.assertEqual(spell.stack.amount, 2)
        last = spell.last_damage['tick']
        near(engine, TOWER, ENEMY_HERO, offset=300.0)
        drive(runtime, last + 2900)
        self.assertEqual(spell.stack.amount, 2)
        drive(runtime, last + 3000 + 66)
        self.assertEqual(spell.stack.amount, 0)
        hero.health = hero.max_health
        near(engine, TOWER, ENEMY_HERO)
        before = spell.hits
        until(runtime, lambda: spell.hits > before, (runtime.last_seen_ms or 0) + 5000)
        self.assertEqual(spell.last_damage['damage'], expected_hit(engine, TOWER, hero, 0))

    def test_non_lethal_hit_batches_into_252_and_lethal_uses_253(self):
        engine, runtime = FIXTURE.full_match()
        near(engine, TOWER, ENEMY_HERO)
        drive(runtime, 2000)
        self.assertIn('NotifyDamageList', names(runtime))
        until(runtime, lambda: engine.heroes[ENEMY_HERO].is_dead, 40000)
        self.assertIn('NotifyDamage', names(runtime))

    def test_bullet_notifications_bracket_each_attack(self):
        engine, runtime = FIXTURE.full_match()
        near(engine, TOWER, ENEMY_HERO)
        drive(runtime, 2000)
        self.assertIn('NotifyCreateBullet', names(runtime))
        self.assertIn('NotifyDestroyBullet', names(runtime))
        self.assertLess(names(runtime).index('NotifyCreateBullet'),
                        names(runtime).index('NotifyDestroyBullet'))

    def test_tower_damage_only_rejects_a_different_space_not_a_layer(self):
        """Live-found defect (attempt 4): a PLAYING hero can carry a non-zero layer.

        The source ``DoModifyHealth`` compares no structural layer, so a strict layer
        equality guard raised mid-match and closed the combat connection.
        """
        engine, runtime = FIXTURE.full_match()
        spell = engine.towers.spells[TOWER]
        hero = near(engine, TOWER, ENEMY_HERO)
        hero.layer = 1
        drive(runtime, 3000)
        self.assertGreater(spell.hits, 0)
        self.assertLess(hero.health, hero.max_health)
        hero.in_different_space = 1
        self.assertEqual(engine.apply_tower_damage(spell, hero, 10)['reason'],
                         'different_space')


class TowerKillTests(unittest.TestCase):
    def test_pure_tower_kill_emits_the_source_kill_record_without_bounty(self):
        """``KillHero`` always runs: 461 names the tower; ``_CalcGoldAndExp`` pays nothing."""
        engine, runtime = FIXTURE.full_match()
        hero = near(engine, TOWER, ENEMY_HERO)
        gold = {guid: h.gold for guid, h in engine.heroes.items()}
        start = len(runtime.journal)
        until(runtime, lambda: hero.is_dead, 40000)
        death = [row for row in engine.deaths if row.get('killer_kind') == 'tower']
        self.assertEqual(len(death), 1)
        self.assertEqual(death[0]['attacker'], TOWER)
        self.assertEqual((death[0]['gold'], death[0]['bounty_paid']), (0, False))
        self.assertEqual(death[0]['events'], [DATA_KILL_NORMAL])
        self.assertEqual(death[0]['reborn_ms'], 8000)
        self.assertEqual(engine.faction_kill_info[1], 1)
        self.assertEqual(engine.faction_die_info[2], 1)
        self.assertEqual(hero.death_count, 1)
        sequence = names(runtime, start)
        self.assertLess(sequence.index('NotifyUIKillHeroEvent'), sequence.index('NotifyUnitDie'))
        self.assertLess(sequence.index('NotifyUnitDie'), sequence.index('NotifyRegisterUnitReborn'))
        self.assertEqual({guid: h.gold for guid, h in engine.heroes.items()}, gold)

    def test_recent_hero_damage_takes_the_tower_kill_credit(self):
        """``ExtractAssistsInfo`` hands a non-hero kill to the newest hero damage maker."""
        engine, runtime = FIXTURE.full_match()
        hero = near(engine, TOWER, ENEMY_HERO)
        human = engine.heroes[HUMAN]
        until(runtime, lambda: engine.towers.spells[TOWER].hits >= 3, 10000)
        drive(runtime, max(runtime.last_seen_ms or 0, 4000))
        context = ActionContext(human, 100101, 1, True, False, 'phase7i1 credit', None, 'hit')
        with engine.lock:
            engine._apply_health(context, hero, 1, 1, True, True)
        gold_before = human.gold
        until(runtime, lambda: hero.is_dead, 40000)
        self.assertIsNone(engine.death_drain_blocked)
        death = engine.deaths[-1]
        self.assertEqual(death['victim'], ENEMY_HERO)
        self.assertEqual((death['killer_kind'], death['attacker'], death['immediate_killer']),
                         ('hero', HUMAN, TOWER))
        self.assertGreater(human.gold, gold_before)
        self.assertEqual(human.kill_count, 1)

    def test_tower_kill_registers_reborn_and_returns_at_the_well(self):
        engine, runtime = FIXTURE.full_match()
        hero = near(engine, TOWER, ENEMY_HERO)
        until(runtime, lambda: hero.is_dead, 40000)
        death_tick = hero.death_tick
        until(runtime, lambda: not hero.is_dead, 80000)
        self.assertFalse(hero.is_dead)
        self.assertEqual(hero.health, hero.max_health)
        self.assertAlmostEqual(hero.x, well_position(hero.faction)[0], places=1)
        self.assertAlmostEqual(hero.z, well_position(hero.faction)[1], places=1)
        self.assertGreater((runtime.last_seen_ms or 0) - death_tick, 7000)


DATA_KILL_NORMAL = json.loads((ROOT / 'server/combat_gateway/hero_death_data.json')
                              .read_text())['constants']['kill_event']['NORMAL_KILL']


class TowerReceptionTests(unittest.TestCase):
    """Hero attacks on a tower through the production input and basic-attack path."""

    def test_client_attack_on_an_enemy_tower_is_queued_and_hits_through_252(self):
        engine, runtime = FIXTURE.full_match()
        hero, movement = human_at_tower(engine, runtime)
        hp = engine.towers.buildings.hp[ENEMY_TOWER]
        frame(engine, runtime)
        start = len(runtime.journal)
        self.assertTrue(send_attack(engine, movement, ENEMY_TOWER)['queued'])
        until(runtime, lambda: any(r['event'] == 'hit' for r in engine.attacks.results), 3000)
        hit = next(r for r in engine.attacks.results if r['event'] == 'hit')
        self.assertTrue(hit['applied'])
        bd, protections = opening_protections(engine, ENEMY_TOWER)
        reduce = ORACLE.tower_damage_reduce(bd, protections, hit['tick'])
        tower, _ = pinned(ENEMY_TOWER, engine)
        armor = float(tower['attr_lambda']['phy_armor']['lambda'].split(':', 1)[1])
        expected = ORACLE.hero_hit_tower(hero.attack_damage, ATTACK['power'], reduce, armor, 0)
        self.assertEqual(hit['requested'], expected)
        self.assertEqual(expected, 8)  # 100 AD x 0.12 x 5/7 in the opening 3 minutes
        self.assertEqual(engine.towers.buildings.hp[ENEMY_TOWER], hp - expected)
        self.assertIn('NotifyDamageList', names(runtime, start))

    def test_after_the_opening_protection_a_hit_takes_the_no_soldier_defence(self):
        engine, runtime = FIXTURE.full_match()
        drive(runtime, 180000 + 66)
        hero, movement = human_at_tower(engine, runtime)
        frame(engine, runtime)
        self.assertIn(HUMAN, engine.towers.spells[ENEMY_TOWER].hero_enemy_set)
        bd, protections = opening_protections(engine, ENEMY_TOWER)
        target = engine.tower_target(ENEMY_TOWER)
        amount = engine.towers.hero_hit_amount(hero, target, ATTACK['power'])
        tower, _ = pinned(ENEMY_TOWER, engine)
        armor = float(tower['attr_lambda']['phy_armor']['lambda'].split(':', 1)[1])
        reduce = ORACLE.tower_damage_reduce(bd, protections, engine.tick)
        self.assertEqual(amount, ORACLE.hero_hit_tower(hero.attack_damage, ATTACK['power'],
                                                       reduce, armor, 0))
        # A level-1 100-AD hit would be int(100 x 0.3 x 5/7) = 21 (the hero has levelled).
        self.assertEqual(ORACLE.hero_hit_tower(100, 1, ORACLE.exact(0.3), 200, 0), 21)

    def test_guard_town_keeps_one_tenth_for_an_attacker_outside_the_area(self):
        """``real - real * (1 - user_defined[1])``; the delivered code kept nine tenths."""
        engine, runtime = FIXTURE.full_match()
        hero = place(engine, HUMAN, 0.0, 0.0)
        frame(engine, runtime)
        target = engine.tower_target(ENEMY_TOWER)
        _, spell_row = pinned(ENEMY_TOWER, engine)
        share = engine.towers.guard_town_reduction(ENEMY_TOWER, hero)
        self.assertAlmostEqual(share, 1 - spell_row['user_defined'][1])
        amount = engine.towers.hero_hit_amount(hero, target, ATTACK['power'])
        bd, protections = opening_protections(engine, ENEMY_TOWER)
        tower, _ = pinned(ENEMY_TOWER, engine)
        armor = float(tower['attr_lambda']['phy_armor']['lambda'].split(':', 1)[1])
        expected = ORACLE.hero_hit_tower(hero.attack_damage, ATTACK['power'],
                                         ORACLE.tower_damage_reduce(bd, protections, engine.tick),
                                         armor, ORACLE.exact(1) - ORACLE.exact(spell_row['user_defined'][1]))
        self.assertAlmostEqual(amount, float(expected))

    def test_friendly_tower_attack_is_refused(self):
        engine, runtime = FIXTURE.full_match()
        hero, movement = human_at_tower(engine, runtime, tower_guid=TOWER)
        frame(engine, runtime)
        send_attack(engine, movement, TOWER)
        frame(engine, runtime)
        command = [r for r in engine.attacks.results if r['event'] == 'command'][-1]
        self.assertEqual(command['result'], 'friendly tower damage is unsupported')
        self.assertEqual(engine.towers.buildings.hp[TOWER], engine.towers.max_hp(TOWER))

    def test_protected_tier_two_tower_is_refused(self):
        engine, runtime = FIXTURE.full_match()
        tier_two = next(g for g, s in engine.towers.spells.items()
                        if engine.towers.sub_type(g) == 632
                        and engine.towers.buildings.units[g]['faction'] == 2)
        hero, movement = human_at_tower(engine, runtime, tower_guid=tier_two)
        frame(engine, runtime)
        send_attack(engine, movement, tier_two)
        frame(engine, runtime)
        command = [r for r in engine.attacks.results if r['event'] == 'command'][-1]
        self.assertEqual(command['result'], 'protected tower (7I-2 protection chain)')

    def test_out_of_reach_tower_attack_chases_into_melee_then_hits(self):
        """``MoveToUnit``: the live client (review-2) attacks from outside melee reach."""
        engine, runtime = FIXTURE.full_match()
        hero, movement = human_at_tower(engine, runtime, gap=ATTACK['distance'] + 10.0)
        frame(engine, runtime)
        hp = engine.towers.buildings.hp[ENEMY_TOWER]
        send_attack(engine, movement, ENEMY_TOWER)
        frame(engine, runtime)
        command = [r for r in engine.attacks.results if r['event'] == 'command'][-1]
        self.assertEqual(command['result'], 'chasing')
        until(runtime, lambda: any(r['event'] == 'hit' for r in engine.attacks.results),
              (runtime.last_seen_ms or 0) + 4000)
        building = engine.towers.buildings.units[ENEMY_TOWER]
        self.assertLess(math.hypot(hero.x - building['x'], hero.z - building['z']),
                        ATTACK['distance'] + 15.0)
        self.assertLess(engine.towers.buildings.hp[ENEMY_TOWER], hp)

    def test_lethal_hit_destroys_the_tower_in_the_accepted_order(self):
        engine, runtime = FIXTURE.full_match()
        drive(runtime, 15000)  # delay-show completes and the tier-1 cure exists
        self.assertIn(ENEMY_TOWER, engine.towers.buildings.cures)
        hero, movement = human_at_tower(engine, runtime)
        hero.health = hero.max_health
        engine.towers.buildings.hp[ENEMY_TOWER] = 5.0  # bounded test fixture: one lethal hit
        frame(engine, runtime)
        start = len(runtime.journal)
        self.assertTrue(send_attack(engine, movement, ENEMY_TOWER)['queued'])
        until(runtime, lambda: engine.towers.buildings.units[ENEMY_TOWER]['is_dead'],
              (runtime.last_seen_ms or 0) + 3000)
        frame(engine, runtime)
        frame(engine, runtime)
        sequence = [n for n in names(runtime, start) if n in (
            'NotifyDamage', 'NotifyUnitDie', 'NotifyShowTowerCureCd', 'NotifyDelUnit')]
        self.assertEqual(sequence[0], 'NotifyDamage')  # 253 lethal
        lifecycle = sequence[1:]
        # 7E-1 accepted order: cure 248, 362, tower 248, then both 249 removals.
        self.assertEqual(lifecycle, ['NotifyUnitDie', 'NotifyShowTowerCureCd', 'NotifyUnitDie',
                                     'NotifyDelUnit', 'NotifyDelUnit'])
        self.assertEqual(engine.towers.buildings.hp[ENEMY_TOWER], 0.0)
        self.assertNotIn(ENEMY_TOWER, engine.towers.buildings.cures)
        self.assertNotIn(ENEMY_TOWER, engine.towers.spells)
        self.assertIsNone(engine.tower_target(ENEMY_TOWER))
        self.assertNotIn(ENEMY_TOWER, engine.attacks.repeat.values())

    def test_hits_to_destroy_match_the_oracle(self):
        engine, runtime = FIXTURE.full_match()
        hero, movement = human_at_tower(engine, runtime)
        frame(engine, runtime)
        target = engine.tower_target(ENEMY_TOWER)
        per_hit = engine.towers.hero_hit_amount(hero, target, ATTACK['power'])
        hp = engine.towers.max_hp(ENEMY_TOWER)
        self.assertEqual(per_hit, 8)
        self.assertEqual(ORACLE.hits_to_destroy(hp, per_hit), 625)
        # After the opening 180 s a level-1 hero needs 239 unanswered hits (no soldiers).
        self.assertEqual(ORACLE.hits_to_destroy(hp, ORACLE.hero_hit_tower(
            100, 1, ORACLE.exact(0.3), 200, 0)), 239)


class TeardownTests(unittest.TestCase):
    def test_game_over_stops_tower_frames(self):
        engine, runtime = FIXTURE.full_match()
        near(engine, TOWER, ENEMY_HERO)
        drive(runtime, 1500)
        attacked = engine.towers.spells[TOWER].attacks
        engine._game_over = True
        drive(runtime, 4000)
        self.assertEqual(engine.towers.spells[TOWER].attacks, attacked)

    def test_close_clears_tower_state(self):
        engine, _ = FIXTURE.full_match()
        engine.towers.close()
        self.assertFalse(engine.towers.spells)
        self.assertFalse(engine.towers.bullets)


class GoldenTests(unittest.TestCase):
    def test_tower_golden_reproduces(self):
        golden = _load('phase7i1_golden', PHASE / 'golden_tower.py')
        candidate = golden.TARGET.read_bytes()
        self.assertEqual(golden.encoded(), candidate)
