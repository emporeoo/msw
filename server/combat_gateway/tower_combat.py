"""Match-owned tower combat: source targeting, firing, damage and destruction (7I-1).

Everything here runs inside the single authoritative ``MatchRuntime`` frame, under
``CombatDamage.lock``, and reuses the established journal, GUID allocator, building
lifecycle, hero death/reborn path and economy. There is no tower clock, no second HP store
and no separate delivery queue.

Recovered-source shape implemented here (``gcore/systems/building_system.py``), in the
``CoreGameUpdateFrame`` order bullets -> timers -> triggers -> ``UpdateFrame_Buildings``:

* ``AddSpellForBuilding`` / ``InitBuildingTriggers`` install the warn trigger (``shape[0]``)
  and the attack trigger (``shape[1]``) and subscribe the guard-town hook.
* ``UpdateFrame_Buildings`` runs once per frame for every tower whose enemy set is not
  empty: with a ready cooldown, ``FindAttackTargetInEnemySet`` picks the target and the
  tower either starts the ``ACTIVATE_NEED_TIME`` timer or calls ``StartFire``.
* ``StartFire`` sets ``1 / min(atk_speed, MAX_ATK_SPEED) * 1000`` as the cooldown and creates
  a smart-guided bullet. The bullet's arrival callback runs ``MissileHitCallback``.
* ``MissileHitCallback`` applies the stack ratio of ``buff_id[0]`` (``max_amount`` 3, 3000 ms
  refresh timer), deals ``damage[4]`` with the ``_AddtionDamage`` merge of ``damage[5]``
  (the attack spell is ``spell_type`` NORMAL, so ``ON_ATK_DAMAGE`` fires), then adds a stack.
* ``CreateBuildingImpl`` -> ``_ModifyBuildingDefenseAttr(tower, False)`` **adds** the
  ``bd_damage_reduce`` ``pctr`` while no soldier is in the tower, and the passive
  ``common_add_buff`` adds the opening 180 s ``damage_reduce`` ``pctr`` buff.
* ``_OnTownBeforeTakeDamage`` appends ``real_damage * (1 - user_defined[1])`` for a hero
  attacker outside the tower's attack area while no soldier is present.
* ``_OnEnemyHeroMakeDamageInTower`` records hate heroes for the next targeting pass.
* ``OnBuildingDie`` removes the tower spell, its trigger sets and, for tier-1 towers, the
  cure.

Bullet flight is reconstructed from the source ``missile`` speed along the straight line
at fire time; native flight timing stays UNKNOWN.
"""
from dataclasses import dataclass, field
from collections import deque
import json
import math
from pathlib import Path
import re

from .building_entities import unit_ref
from .combat_damage import UnsupportedCombat
from .hero_select import notify_frame

DATA = json.loads(Path(__file__).with_name('tower_data.json').read_text())
REWARDS = json.loads(Path(__file__).with_name('tower_reward_data.json').read_text())
STRUCTURES = json.loads(Path(__file__).with_name('structure_data.json').read_text())
CONSTS = DATA['constants']
RESIST_COEF = CONSTS['RESIST_COEF']
MAX_ATK_SPEED = CONSTS['MAX_ATK_SPEED']
HERO_RADIUS = CONSTS['HERO_RADIUS']
ACTIVATE_NEED_TIME = CONSTS['ACTIVATE_NEED_TIME']
ST_INACTIVE = CONSTS['ST_INACTIVE']
ST_ACTIVATING = CONSTS['ST_ACTIVATING']
ST_FIRE = CONSTS['ST_FIRE']
DAMAGE_PHYSIC = CONSTS['EDamageType']['PHYSIC']
DAMAGE_REAL = CONSTS['EDamageType']['REAL']
UNIT_TYPE_HERO = CONSTS['EUnitType']['HERO']
UNIT_TYPE_BUILDING = CONSTS['EUnitType']['BUILDING']
SUB_TYPE_TOWER_1 = CONSTS['EUnitSubtype']['BUILDING_TOWER_1']
TOWER_SUB_TYPES = frozenset((CONSTS['EUnitSubtype']['BUILDING_TOWER_1'],
                             CONSTS['EUnitSubtype']['BUILDING_TOWER_2'],
                             CONSTS['EUnitSubtype']['BUILDING_TOWER_3']))
DAMAGE_ENHANCE_AD = CONSTS['EDamageEnhanceType']['AD']
DAMAGE_ENHANCE_MAX_HEALTH = CONSTS['EDamageEnhanceType']['MH']
SPELL_TYPE_NORMAL = 1
# ``modInitAttrFromProto`` adds a plain proto ``attr`` to the ``ATTR_DICT`` default
# (``'org'``, ``is_add=True``), so a tower's ``pene_phy_percent -0.5`` is 1.0 - 0.5.
ATTR_DEFAULTS = DATA['attr_defaults']

# Bullet protocol. The create/destroy opcodes follow the recovered ``both/opcode.py``;
# ``NotifyCreateBullet`` carries the ``EBulletData``-keyed dict ``Action_CreateBullet`` builds.
BULLET_DATA = CONSTS['EBulletData']
# ``mapper.BULLET_TYPE_SMART_GUIDED`` is a native constant: the ARM64 image's int-constant
# table (0x0276b628) pairs GUIDED 1, STRAIGHT 2, SMART_GUIDED 3 (review record
# ``analysis/phase7i1-tower-combat/native_bullet_types.json``; CONFIRMED static data).
BULLET_TYPE_SMART_GUIDED = 3
# Derive a tower spell GUID from the tower's identity so start-up never consumes the
# shared match GUID stream that sealed goldens and cure allocation depend on.
SPELL_GUID_BASE = 900000
EXPLODE_ARRIVED = CONSTS['EExplodeType']['ARRIVED']
EXPLODE_BLOCK = CONSTS['EExplodeType']['BLOCK']
OP_CREATE_BULLET = 601
OP_DESTROY_BULLET = 602
# ``_OnEnemyHeroMakeDamageInTower`` subtracts the attacker's unit radius. The hero mapper
# radius is the native dynamic-obstacle radius (``dynamic_mapper_data.json``); INFERRED.
HERO_UNIT_RADIUS = 2.0
DAMAGE_PROTO_INDEX_HERO = 4  # ``DAMAGE_PROTO_INDEX[EUnitType.HERO]``
ADDITION_PROTO_INDEX = 5     # ``_AddtionDamage``'s ``proto_index``


def tower_spell_guid(tower_guid):
    return SPELL_GUID_BASE - tower_guid


class UnsupportedTower(UnsupportedCombat):
    """A tower branch this milestone deliberately does not implement."""


@dataclass(frozen=True)
class TowerRow:
    """Pinned tower template plus its level, the carrier ``CalcAttackerDamage`` reads."""
    unit_id: int
    faction: int
    level: int
    attr: dict
    attr_lambda: dict
    bd_damage_reduce: float

    @property
    def attack_speed(self):
        return float(self.attr['atk_speed'])

    @property
    def attack_damage(self):
        return calc_lambda(self.attr_lambda['atk_damage'], self)

    @property
    def phy_armor(self):
        return calc_lambda(self.attr_lambda['phy_armor'], self)

    @property
    def pene_phy_percent(self):
        return ATTR_DEFAULTS['pene_phy_percent'] + float(self.attr.get('pene_phy_percent', 0.0))


def calc_lambda(node, unit):
    """Evaluate one pinned tower lambda against ``unit``.

    Only the two structural shapes present in the tower protos are supported: a constant,
    and ``base + step * int(level / 2)``. Anything else fails closed rather than guessing.
    """
    if isinstance(node, (int, float)):
        return float(node)
    text = node['lambda']
    if not isinstance(text, str) or ':' not in text:
        raise UnsupportedTower('unsupported tower lambda: %r' % (text,))
    body = text.split(':', 1)[1].strip()
    level = getattr(unit, 'level', 0)
    if ' if ' in body or ' else ' in body or 'max(' in body or 'min(' in body:
        raise UnsupportedTower('unsupported tower lambda shape: ' + text)
    if 'int(level / 2)' not in body:
        return float(body)
    head, tail = body.split('+', 1)
    step, _ = tail.split('*', 1)
    return float(head.strip()) + float(step.strip()) * int(level / 2)


@dataclass
class TowerStack:
    """``buff_id[0]``: amount capped at ``max_amount``, removed ``max_duration`` after the
    last add (``EBuffAmountTimerType.REFRESH_TIMER``, the default)."""
    buff_id: int
    add_per: float
    max_amount: int
    max_duration: int
    amount: int = 0
    expires: int | None = None

    @property
    def ratio(self):
        return 1 + self.amount * self.add_per

    def add(self, now):
        self.amount = min(self.amount + 1, self.max_amount)
        self.expires = now + self.max_duration

    def expire(self, now):
        if self.expires is not None and now >= self.expires:
            self.amount, self.expires = 0, None


@dataclass
class TowerSpell:
    """One tower's started attack spell and its per-tower mutable combat state."""
    tower_guid: int
    spell_id: int
    spell_guid: int
    attack_radius: float
    warn_radius: float
    buff_index: int
    reduce_ratio: float
    stack: TowerStack
    target_guid: int | None = None
    active_state: int | None = None  # ``KEY_ACTIVE`` absent until the first target
    activate_timers: list = field(default_factory=list)
    cd_time: float = 0
    hero_enemy_set: dict = field(default_factory=dict)
    soldier_enemy_set: dict = field(default_factory=dict)
    total_enemy_set: dict = field(default_factory=dict)
    hate_heroes: list = field(default_factory=list)
    is_in_bd_state: bool = False
    weak_defense_attr: bool = True
    bd_damage_reduce: float = 0.0
    protection: list = field(default_factory=list)  # [(pctr value, expires)]
    attacks: int = 0
    hits: int = 0
    last_damage: dict | None = None
    bd_state_guid: int | None = None


@dataclass
class Bullet:
    """One guided tower bullet in flight (reconstructed arrival)."""
    guid: int
    tower_guid: int
    target_guid: int
    created: int
    due: int


class TowerTarget:
    """A live tower as a hero basic-attack victim.

    The building record and ``BuildingEntities.hp`` stay the only authority; this is the
    attribute view ``BasicAttack``/``_apply_health`` read and write.
    """
    tower_target = True
    unit_type = UNIT_TYPE_BUILDING
    layer = 0
    in_different_space = False
    shield = 0
    health_callbacks = ()
    fatal_proxy = before_kill_proxy = None
    invincible = immune_damage = immune_physical = False
    immune_health_pct = 0
    selectable = visible = True
    no_select = in_grass = False
    immune_attack_select = immune_special_attack_select = immune_spell_select = False
    active_combat_effects = ()

    def __init__(self, towers, guid):
        self.towers = towers
        self.guid = guid
        record = towers.buildings.units[guid]
        mapper = towers.buildings.mapper_buildings[guid]
        self.unit_id = record['unit_id']
        self.faction = record['faction']
        self.x, self.z = record['x'], record['z']
        self.model_radius = float(mapper['model_radius'])
        self.sub_type = towers.sub_type(guid)
        self.max_health = towers.max_hp(guid)
        self.armor = towers.row(guid).phy_armor
        self.exclusive_owner = self.last_damage_spell = self.immediate_source = None
        self.be_attacked = {}
        self.take_total_damage = self.take_hero_total_damage = 0
        self.last_take_damage_tick = 0
        self.take_damage_recent = deque()
        self.take_damage_detail = {}

    @property
    def is_dead(self):
        record = self.towers.buildings.units.get(self.guid) if self.towers.buildings else None
        return record is None or bool(record.get('is_dead'))

    @property
    def health(self):
        return self.towers.buildings.hp[self.guid]

    @health.setter
    def health(self, value):
        # ``unitDie`` floors a dying unit at 0, as for heroes.
        self.towers.buildings.hp[self.guid] = max(0.0, value)


class TowerCombat:
    """Tower start-up, targeting, firing, damage and destruction for one match."""

    def __init__(self, combat, buildings):
        self.combat = combat
        self.buildings = buildings
        self.lock = combat.lock
        self.levels = None
        self.spells = {}
        self.bullets = []
        self.results = []
        self.targets = {}
        self.closed = False
        self.frame_count = 0
        self.started_at = 0
        self.faction_kill_building_info = {1: 0, 2: 0}
        self.structures = None
        if combat.waves is not None and combat.waves.scheduler is not None:
            buildings.building_die_subscribers.append(combat.waves.scheduler.on_building_die)

    # -- construction and source start-up -----------------------------------

    def _record(self, tower_guid):
        record = self.buildings.units.get(tower_guid)
        if record is None:
            raise UnsupportedTower('unknown building')
        return record

    def row(self, tower_guid):
        record = self._record(tower_guid)
        pinned = self.pinned(tower_guid)
        if pinned is None:
            raise UnsupportedTower('no pinned tower row for unit %s' % record['unit_id'])
        level = self.levels.levels[tower_guid] if self.levels is not None else pinned['base_level']
        values = ({key: mod.result for key, mod in self.levels.mods[tower_guid].items()}
                  if self.levels is not None else pinned['attr_lambda'])
        return TowerRow(pinned['unit_id'], record['faction'], level,
                        pinned['attr'], values, pinned['bd_damage_reduce'])

    def spell_row(self, tower_guid):
        key = str(self.pinned(tower_guid)['atk1'])
        return DATA['spells'].get(key) or STRUCTURES['spells'][key]

    def pinned(self, guid):
        key = str(self._record(guid)['unit_id'])
        return DATA['towers'].get(key) or STRUCTURES['buildings'].get(key)

    def start_objectives(self):
        from .structure_combat import StructureCombat
        with self.lock:
            if self.structures is not None:
                return
            for guid, record in sorted(self.buildings.units.items()):
                if self.sub_type(guid) in (61, 64):
                    self._start_tower(guid, record, self.combat.tick)
            self.structures = StructureCombat(self)
            if self.combat.tower_levels_enabled:
                from .tower_levels import TowerLevels
                self.levels = TowerLevels(self)

    def sub_type(self, tower_guid):
        return self.buildings.catalog[tower_guid]['sub_type']

    def is_tower(self, tower_guid):
        return (tower_guid in self.buildings.catalog
                and self.buildings.catalog[tower_guid]['sub_type'] in TOWER_SUB_TYPES)

    def start(self, now):
        """``CastPassiveSpellInborn`` -> ``tower_atk.SpellStart`` -> ``AddSpellForBuilding``.

        Doors, gods, wells and the base are outside 7I-1; the source skips doors and gods
        here and the remaining subtypes are 7I-2 scope.
        """
        with self.lock:
            if self.closed:
                raise UnsupportedTower('tower combat is closed')
            # Buff timers run on the match clock (``combat.tick``); ``now`` is the caller's
            # origin, which the live gateway passes as an absolute value.
            self.started_at = self.combat.tick
            started = []
            for guid, record in sorted(self.buildings.units.items()):
                if not self.is_tower(guid) or record.get('is_dead'):
                    continue
                started.append(self._start_tower(guid, record, self.started_at))
            if started:
                self.results.append(dict(event='start', tick=now,
                                         towers=[spell.tower_guid for spell in started]))
            return started

    def _start_tower(self, guid, record, now):
        pinned = self.row(guid)
        spell = self.spell_row(guid)
        if spell.get('spell_type') != SPELL_TYPE_NORMAL:
            raise UnsupportedTower('tower attack spell is not a normal attack')
        warn = calc_lambda(spell['shape'][0]['data1'], pinned)
        attack = calc_lambda(spell['shape'][1]['data1'], pinned)
        buff_key = str(spell['buff_id'][0])
        stack_buff = DATA['buffs'].get(buff_key) or STRUCTURES['buffs'][buff_key]
        state = TowerSpell(
            tower_guid=guid, spell_id=self.pinned(guid)['atk1'],
            spell_guid=tower_spell_guid(guid), attack_radius=attack,
            warn_radius=warn, buff_index=4, reduce_ratio=spell['user_defined'][1],
            stack=TowerStack(spell['buff_id'][0], spell['user_defined'][0],
                             stack_buff['max_amount'], stack_buff['max_duration']))
        # ``CreateBuildingImpl``: ``weak_defense_attr = True`` then
        # ``_ModifyBuildingDefenseAttr(tower, soldier_in=False)``, which *adds* the
        # ``bd_damage_reduce`` ``pctr`` (and REAL immunity) and clears the flag. The
        # creation-time ``NotifyUnitMod`` precedes any client and is not replayed.
        if pinned.bd_damage_reduce:
            state.bd_damage_reduce = pinned.bd_damage_reduce
            state.weak_defense_attr = False
        # Passive ``common_add_buff`` (``SpellStart`` adds each buff to the tower itself):
        # the opening ``damage_reduce`` protection with its ``max_duration``.
        for passive in self.pinned(guid).get('passive_buffs', ()):
            for buff_id in passive['buff_id']:
                buff = DATA['buffs'][str(buff_id)]
                for attr in buff['attr']:
                    if attr['attr_name'] != 'damage_reduce' or attr['attr_type'] != 'pctr':
                        raise UnsupportedTower('unsupported tower passive attr')
                    expires = now + buff['max_duration'] if buff['max_duration'] else None
                    state.protection.append((attr['value'], expires))
        if record['faction'] == 1:
            state.protection.append((STRUCTURES['buffs']['100161']['attr'][0]['value'], None))
        self.spells[guid] = state
        # The 7E-1 tower-spell ownership hook, populated by the real start-up path.
        self.buildings.register_tower_spell(guid, state.spell_id)
        return state

    # -- per-frame ``CoreGameUpdateFrame`` slice -----------------------------

    def update_frame(self, now, heroes):
        """Bullet arrival, timers, triggers, then one ``UpdateFrame_Buildings`` pass."""
        with self.lock:
            if self.closed:
                raise UnsupportedTower('tower combat is closed')
            self.frame_count += 1
            if self.combat.game_over:
                return []
            self._advance_bullets(now)                 # ``UpdateFrame_Bullet``
            self._run_timers(now)                      # ``UpdateFrame_TimerMgr``
            if self.levels is not None:
                self.levels.resume(now)
            if self.structures is not None:
                self.structures.update(now)
            self._refresh_enemy_sets(heroes)           # ``UpdateFrame_Trigger``
            self._update_buildings(now)
            return self.results

    def advance_bullets(self, now):
        with self.lock:
            if not self.closed and not self.combat.game_over:
                self._advance_bullets(now)

    def advance_timers(self, now):
        with self.lock:
            if not self.closed and not self.combat.game_over:
                self._run_timers(now)
                if self.levels is not None:
                    self.levels.resume(now)
                if self.structures is not None:
                    self.structures.update(now)

    def refresh_triggers(self, heroes):
        with self.lock:
            if not self.closed and not self.combat.game_over:
                self.frame_count += 1
                self._refresh_enemy_sets(heroes)

    def update_buildings(self, now):
        with self.lock:
            if not self.closed and not self.combat.game_over:
                self._update_buildings(now)

    def _update_buildings(self, now):
        for guid in sorted(self.spells):
            spell = self.spells[guid]
            if self._record(guid).get('is_dead') or not spell.total_enemy_set:
                continue
            if now >= spell.cd_time:
                self._update_tower(spell, guid, now)
            spell.hate_heroes.clear()

    def _update_tower(self, spell, guid, now):
        target = self._find_attack_target(spell)
        previous = spell.target_guid
        spell.target_guid = target['guid'] if target else None
        if spell.target_guid != previous:
            self.results.append(dict(event='target', tower=guid, tick=now,
                                     previous=previous, target=spell.target_guid))
        if target is None:
            return
        if spell.active_state == ST_FIRE:
            self._start_fire(spell, target, now)
        elif spell.active_state in (None, ST_INACTIVE):
            spell.active_state = ST_ACTIVATING
            due = now + ACTIVATE_NEED_TIME
            spell.activate_timers.append(due)
            self.results.append(dict(event='activating', tower=guid, due=due, tick=now))

    def _run_timers(self, now):
        """``_DelayActiveTower`` timers and the stack buff's refresh timer."""
        for guid in sorted(self.spells):
            spell = self.spells[guid]
            spell.stack.expire(now)
            due = [t for t in spell.activate_timers if t <= now]
            if not due:
                continue
            spell.activate_timers = [t for t in spell.activate_timers if t > now]
            if spell.active_state == ST_ACTIVATING:
                spell.active_state = ST_FIRE
                self.results.append(dict(event='active', tower=guid, tick=now))

    def _refresh_enemy_sets(self, heroes):
        """Rebuild the source enemy sets from authoritative positions each frame.

        The source feeds these sets from native radius triggers; this project evaluates the
        same membership from authoritative state (INFERRED: the ``80 + HERO_RADIUS`` bound
        and per-frame polling stand in for the native trigger). A leave clears the current
        target, and an empty set returns the tower to ``ST_INACTIVE`` so the next entry
        waits the full warm-up again.
        """
        for guid in sorted(self.spells):
            spell = self.spells[guid]
            record = self._record(guid)
            had_enemies = bool(spell.total_enemy_set)
            spell.total_enemy_set = {}
            spell.hero_enemy_set = {}
            spell.soldier_enemy_set = {}
            if not record.get('is_dead'):
                for hero in heroes:
                    if hero['faction'] == record['faction'] or hero.get('is_dead'):
                        continue
                    if hero.get('unit_type', UNIT_TYPE_HERO) != UNIT_TYPE_HERO:
                        continue
                    if self._within(spell, record, hero):
                        spell.total_enemy_set[hero['guid']] = hero
                        spell.hero_enemy_set[hero['guid']] = hero
                for soldier in self.combat.wave_units.values():
                    if soldier.faction == record['faction'] or soldier.is_dead or soldier.health <= 0:
                        continue
                    row = dict(guid=soldier.guid, faction=soldier.faction, x=soldier.x,
                               z=soldier.z, unit_type=4, sub_type=soldier.sub_type)
                    if self._within(spell, record, row):
                        spell.total_enemy_set[soldier.guid] = row
                        spell.soldier_enemy_set[soldier.guid] = row
            if self.combat.waves is not None:
                self._soldier_defense_state(spell)
            if spell.target_guid is not None and spell.target_guid not in spell.total_enemy_set:
                spell.target_guid = None
            if had_enemies and not spell.total_enemy_set:
                spell.active_state = ST_INACTIVE

    def _within(self, spell, record, unit):
        return (math.hypot(unit['x'] - record['x'], unit['z'] - record['z'])
                <= spell.attack_radius + HERO_RADIUS)

    def _can_select(self, spell, unit):
        """``_TowerCanSelectUnit`` for a hero victim.

        Alive and in faction sight. ``CANNOT_BE_SELECTED`` and ``TOWER_SELECT`` immunity
        are represented by the hero's selectability flags, and ``IsInSightOfByFaction`` by
        the pinned ``sight_day`` distance on this no-fog map; both are INFERRED proxies.
        """
        hero = self.combat.heroes.get(unit['guid']) or self.combat.wave_units.get(unit['guid'])
        if hero is None or hero.is_dead or hero.health <= 0:
            return False
        if (hero.no_select or not hero.selectable or hero.immune_attack_select
                or hero.immune_spell_select or hero.in_different_space):
            return False
        if hero.guid in self.combat.wave_units:
            return self.combat.wave_visible(self._record(spell.tower_guid)['faction'], hero)
        record = self._record(spell.tower_guid)
        mapper = self.buildings.mapper_buildings.get(spell.tower_guid) or {}
        sight = float(mapper.get('sight_day') or 0.0)
        return math.hypot(hero.x - record['x'], hero.z - record['z']) <= sight

    def _find_attack_target(self, spell):
        """``FindAttackTargetInEnemySet`` restricted to the 7I-1 hero-only sets.

        A current target that is no longer selectable falls through to the hate heroes and
        then the nearest hero. The decompiled text places ``return spell.target_unit``
        after the ``if/elif``; the following ``fake_hero`` use shows it is the ``else``
        arm (INFERRED from the control flow).
        """
        record = self._record(spell.tower_guid)
        heroes = spell.hero_enemy_set
        soldiers = spell.soldier_enemy_set
        if not heroes and not soldiers:
            return None
        if spell.target_guid in heroes and self._can_select(spell, heroes[spell.target_guid]):
            return heroes[spell.target_guid]
        for guid in spell.hate_heroes:
            if guid in heroes and self._can_select(spell, heroes[guid]):
                return heroes[guid]
        if soldiers:
            if spell.target_guid in soldiers and self._can_select(spell, soldiers[spell.target_guid]):
                return soldiers[spell.target_guid]
            candidates = [row for row in soldiers.values() if self._can_select(spell, row)]
            if not candidates:
                return None
            return min(candidates, key=lambda row: (
                -CONSTS['SELECT_SOLDIER_PRIORITY'].get(str(row['sub_type']), CONSTS['DEFAULT_PRIORITY']),
                (row['x'] - record['x']) ** 2 + (row['z'] - record['z']) ** 2))
        best, best_distance = None, 0.0
        for guid in sorted(heroes):
            hero = heroes[guid]
            if not self._can_select(spell, hero):
                continue
            distance = (hero['x'] - record['x']) ** 2 + (hero['z'] - record['z']) ** 2
            if best is None or distance < best_distance:
                best, best_distance = hero, distance
        return best

    def on_hero_make_damage(self, attacker, victim):
        """``_OnEnemyHeroMakeDamageInTower`` for every tower the attacker stands in.

        Subscribed on the hero's enemy-set entry, so only towers that hold the attacker in
        ``hero_enemy_set`` react; the damaged hero must be allied to the tower and inside
        ``attack radius + HERO_RADIUS - attacker.radius``.
        """
        if victim.faction == attacker.faction:
            return
        for guid in sorted(self.spells):
            spell = self.spells[guid]
            record = self._record(guid)
            if (record.get('is_dead') or attacker.guid not in spell.hero_enemy_set
                    or victim.faction != record['faction']):
                continue
            distance = math.hypot(victim.x - record['x'], victim.z - record['z'])
            if distance > spell.attack_radius + HERO_RADIUS - HERO_UNIT_RADIUS:
                continue
            self.mark_hate(spell, attacker.guid)

    def mark_hate(self, spell, hero_guid):
        """Hate bookkeeping: replace only a missing, dead or non-hero current target."""
        current = self.combat.heroes.get(spell.target_guid) if spell.target_guid else None
        if current is None or current.is_dead:
            spell.target_guid = hero_guid
        spell.hate_heroes.append(hero_guid)

    def _start_fire(self, spell, target, now):
        """``StartFire``: cooldown then a smart-guided bullet."""
        hero = self.combat.heroes.get(target['guid']) or self.combat.wave_units.get(target['guid'])
        if hero is None or hero.is_dead:
            return
        self._start_cooldown(spell, now)
        spell.attacks += 1
        record = self._record(spell.tower_guid)
        bullet_guid = self.buildings.guids.allocate()
        speed = float(self.spell_row(spell.tower_guid)['missile'][0]['speed'])
        due = now + max(1, int(math.ceil(
            math.hypot(hero.x - record['x'], hero.z - record['z']) / speed * 1000)))
        bullet = Bullet(bullet_guid, spell.tower_guid, hero.guid, now, due)
        self.bullets.append(bullet)
        self._emit_create_bullet(spell, record, bullet, hero)
        self.results.append(dict(event='fire', tower=spell.tower_guid, target=hero.guid,
                                 tick=now, bullet=bullet_guid, due=due))

    def _start_cooldown(self, spell, now):
        attack_speed = self.row(spell.tower_guid).attack_speed
        if attack_speed < 1e-07:
            raise UnsupportedTower('tower attack speed collapsed')
        # ``total_tick_time + 1 / min(...) * 1000``: the source keeps the fraction.
        spell.cd_time = now + 1.0 / min(attack_speed, MAX_ATK_SPEED) * 1000

    def _emit_create_bullet(self, spell, record, bullet, hero):
        """``Action_CreateSmartGuidedBullet(tower, spell, 0, 0, target)`` -> ``NotifyCreateBullet``.

        The live client reads ``bullet_info[EBulletData.BULLET_TYPE]``; the delivered
        string-keyed dict raised ``KeyError: 21`` in ``CreateVisualBullet`` for every bullet.
        The source position is the caster (``ProcCommonBulletInfo``), so none is sent.
        """
        info = {
            BULLET_DATA['BULLET_TYPE']: BULLET_TYPE_SMART_GUIDED,
            BULLET_DATA['TARGET_UNIT_GUID']: hero.guid,
            BULLET_DATA['CASTER_GUID']: spell.tower_guid,
            BULLET_DATA['FACTION']: record['faction'],
            BULLET_DATA['SPELL_ID']: spell.spell_id,
            BULLET_DATA['BULLET_GUID']: bullet.guid,
            BULLET_DATA['SFX_PROTO_IDX']: 0,
            BULLET_DATA['BULLET_PROTO_IDX']: 0,
        }
        self.combat.events.append(('NotifyCreateBullet', notify_frame(info, OP_CREATE_BULLET)))

    def _advance_bullets(self, now):
        """Arrival => ``MissileHitCallback``; bullets whose target died are blocked."""
        remaining = []
        for bullet in self.bullets:
            if bullet.due > now:
                remaining.append(bullet)
                continue
            hero = self.combat.heroes.get(bullet.target_guid) or self.combat.wave_units.get(bullet.target_guid)
            spell = self.spells.get(bullet.tower_guid)
            if (hero is None or hero.is_dead or spell is None
                    or self._record(bullet.tower_guid).get('is_dead')):
                self._emit_destroy_bullet(bullet, EXPLODE_BLOCK)
                self.results.append(dict(event='bullet_blocked', tower=bullet.tower_guid,
                                         target=bullet.target_guid, tick=now))
                continue
            self._missile_hit(spell, hero, bullet, now)
            self._emit_destroy_bullet(bullet, EXPLODE_ARRIVED)
        self.bullets = remaining

    def _emit_destroy_bullet(self, bullet, explode_type):
        self.combat.events.append(('NotifyDestroyBullet',
            notify_frame(bullet.guid, explode_type, True, False, OP_DESTROY_BULLET)))

    def _missile_hit(self, spell, hero, bullet, now):
        """``MissileHitCallback`` for a hero victim."""
        if hero.guid in self.combat.wave_units:
            self._soldier_missile_hit(spell, hero, bullet, now)
            return
        protos = self.spell_row(spell.tower_guid)['damage']
        ratio = spell.stack.ratio
        main, addition = self.tower_damage(spell, hero, protos[DAMAGE_PROTO_INDEX_HERO],
                                           protos[ADDITION_PROTO_INDEX], ratio)
        amount = main + addition
        entry = dict(event='hit', tower=spell.tower_guid, victim=hero.guid, tick=now,
                     bullet=bullet.guid, proto_index=DAMAGE_PROTO_INDEX_HERO,
                     stack=spell.stack.amount, ratio=ratio, damage=amount, main=main,
                     addition=addition)
        spell.hits += 1
        spell.last_damage = entry
        if not self.combat.game_over:
            entry['result'] = self.combat.apply_tower_damage(spell, hero, amount, shield_addition=addition)
        # ``Action_AddBuffByIndex(spell.caster, spell, 0)``: one more stack after the hit.
        spell.stack.add(now)
        self.results.append(entry)

    def _soldier_defense_state(self, spell):
        soldier_in = bool(spell.soldier_enemy_set)
        if spell.bd_damage_reduce and spell.weak_defense_attr != soldier_in:
            spell.weak_defense_attr = soldier_in
            org, calc = 1000, int(self.damage_reduce(spell.tower_guid, self.combat.tick) * 1000)
            packed = org if org == calc else (org, calc)
            self.combat.events.append(('NotifyUnitMod', notify_frame(
                unit_ref(spell.tower_guid), {30: packed}, 260)))
        if not self.is_tower(spell.tower_guid):
            return
        active = not soldier_in and bool(spell.hero_enemy_set)
        if active == spell.is_in_bd_state:
            return
        spell.is_in_bd_state = active
        buff_id = self.spell_row(spell.tower_guid)['buff_id'][2]
        if active:
            spell.bd_state_guid = self.buildings.guids.allocate()
            self.combat.events.append(('NotifyAddBuff', notify_frame(
                unit_ref(spell.tower_guid), unit_ref(spell.tower_guid), buff_id,
                spell.bd_state_guid, -self.combat.tick, 0, 1, spell.spell_id, False, None, 661)))
        else:
            self.combat.events.append(('NotifyDelBuff', notify_frame(
                unit_ref(spell.tower_guid), buff_id, spell.bd_state_guid,
                unit_ref(spell.tower_guid), 662)))
            spell.bd_state_guid = None

    def _soldier_missile_hit(self, spell, soldier, bullet, now):
        index = CONSTS['DAMAGE_PROTO_INDEX'][str(soldier.sub_type)]
        proto = self.spell_row(spell.tower_guid)['damage'][index]
        row = self.row(spell.tower_guid)
        damage = sum(self._soldier_bonus(part, row, soldier, now)
                     for part in proto.get('target_bonus', ()))
        damage += sum(self._soldier_bonus(part, row, soldier, now)
                      for part in proto.get('self_bonus', ()))
        amount = max(int(max(damage, 1) * (1 - calc_victim_resist(soldier.armor, row.pene_phy_percent))), 1)
        entry = dict(event='hit', tower=spell.tower_guid, victim=soldier.guid, tick=now,
                     bullet=bullet.guid, proto_index=index, stack=0, ratio=1,
                     damage=amount, main=amount, addition=0)
        spell.stack.amount, spell.stack.expires = 0, None
        spell.hits += 1
        spell.last_damage = entry
        if not self.combat.game_over:
            entry['result'] = self.combat.apply_tower_damage(spell, soldier, amount)
        self.results.append(entry)

    def _soldier_bonus(self, part, row, soldier, now):
        node = part['power']
        power = calc_soldier_power(node, now) if isinstance(node, dict) else float(node)
        source = int(part['source'])
        if source == -50:
            return soldier.max_health * power
        if source == 20:
            return row.attack_damage * power
        raise UnsupportedTower('unsupported soldier tower bonus')

    # -- damage model ------------------------------------------------------

    def tower_damage(self, spell, hero, proto, addition_proto, ratio):
        """One tower attack against a hero: ``(main, addition)``.

        Main: ``Action_DealDamage`` -> ``DealDamage`` for a building attacker. The
        ``self_bonus`` (``1 x AD``) scaled by the stack ``base_dmg_ratio``, ``max(.., 1)``,
        then ``_CalcVictimResist`` with the tower's effective ``pene_phy_percent`` and
        ``max(int(..), 1)``. The ``attacker.is_building`` branch skips the victim's
        defensive multipliers, and ``_CalcBuildingRatio`` does not apply.

        Addition: ``_AddtionDamage`` -> ``Action_AdditionDamage(damage[5])``, a REAL
        ``target_bonus`` of the victim's max HP at the same ratio, ``max(int(..), 1)``,
        merged into ``extra_damage_list`` and added as ``int(real + addition)``.
        """
        row = self.row(spell.tower_guid)
        damage = 0.0
        for part in proto.get('self_bonus', ()):
            damage += self._bonus(part, row, hero)
        for part in proto.get('target_bonus', ()):
            damage += self._bonus(part, row, hero)
        damage = max(damage * ratio, 1)
        resist_reduce = calc_victim_resist(hero.armor, row.pene_phy_percent)
        main = max(int(damage * (1 - resist_reduce)), 1)
        if self.combat.kits is not None:
            from .kit_damage import KitDamage
            main = KitDamage(self.combat.kits).physical_attack(
                self.combat._tower_caster(spell.tower_guid), hero, damage,
                building=True, pene_percent=row.pene_phy_percent)
        if addition_proto.get('type') != DAMAGE_REAL:
            raise UnsupportedTower('unsupported tower addition proto')
        addition = 0.0
        for part in addition_proto.get('target_bonus', ()):
            addition += self._bonus(part, row, hero)
        addition = max(int(max(addition * ratio, 1)), 1)
        return main, addition

    def _bonus(self, part, row, hero):
        power = calc_lambda(part['power'], row) \
            if isinstance(part['power'], dict) else float(part['power'])
        source = int(part['source'])
        kind = abs(source) // 10
        if source < 0:
            if kind == DAMAGE_ENHANCE_MAX_HEALTH:
                return hero.max_health * power
            raise UnsupportedTower('unsupported target bonus source %s' % source)
        if kind == DAMAGE_ENHANCE_AD:
            return row.attack_damage * power
        raise UnsupportedTower('unsupported self bonus source %s' % source)

    def damage_reduce(self, tower_guid, now):
        """``damage_reduce``: ``org`` 1.0 times every active ``pctr`` (``1 - value``)."""
        spell = self.spells[tower_guid]
        value = ATTR_DEFAULTS['damage_reduce']
        if spell.bd_damage_reduce and not spell.weak_defense_attr:
            value *= 1 - spell.bd_damage_reduce
        for pctr, expires in spell.protection:
            if expires is None or now < expires:
                value *= 1 - pctr
        return value

    def guard_town_reduction(self, tower_guid, hero):
        """``_OnTownBeforeTakeDamage``: the share of ``real_damage`` appended to the list."""
        spell = self.spells.get(tower_guid)
        if spell is None:
            raise UnsupportedTower('tower has no started spell')
        if spell.soldier_enemy_set or hero.guid in spell.hero_enemy_set:
            return 0.0
        return 1 - spell.reduce_ratio

    # -- hero attacks a tower ---------------------------------------------

    def target(self, tower_guid):
        """The basic-attack victim view of a live, attackable enemy-side tower, or None."""
        if (self.closed or type(tower_guid) is not int
                or not (self.is_tower(tower_guid) or tower_guid in self.spells
                        and self.sub_type(tower_guid) == 61)):
            return None
        record = self.buildings.units.get(tower_guid)
        if record is None or record.get('is_dead') or tower_guid not in self.spells:
            return None
        target = self.targets.get(tower_guid)
        if target is None:
            target = self.targets[tower_guid] = TowerTarget(self, tower_guid)
        return target

    def validate_hero_attack(self, hero, target, *, at_hit, check_range, reach, defaults):
        """``BasicAttack.validate`` for a tower victim (the caster was already checked)."""
        engine = self.combat
        if (self.targets.get(target.guid) is not target or target.is_dead
                or target.health <= 0 or target.guid not in self.spells):
            raise UnsupportedCombat('unsupported tower attack target')
        if target.faction == hero.faction:
            raise UnsupportedCombat('friendly tower damage is unsupported')
        if self._pre_die_list(target.guid):
            # ``InitTowersAttackOrder``: ``NO_SELECT_INVINCIBLE`` until the chain dies (7I-2).
            raise UnsupportedCombat('protected tower (7I-2 protection chain)')
        if (engine.game_over or engine.is_no_die or hero.layer or hero.in_different_space):
            raise UnsupportedCombat('unsupported attack space or game state')
        if (hero.modifiers != defaults or hero.active_combat_effects and
                (engine.kits is None or not engine.kits.effects.damage_supported(hero))):
            raise UnsupportedCombat('unsupported attack modifier or immunity')
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in (
                hero.x, hero.z, target.x, target.z, target.health, hero.health, hero.mana,
                hero.resource)):
            raise UnsupportedCombat('invalid attack numeric state')
        distance = max(0, math.hypot(hero.x - target.x, hero.z - target.z) - target.model_radius)
        outside = distance > 2 * reach if at_hit else distance >= reach
        if outside and check_range:
            raise UnsupportedCombat('hit out of range' if at_hit else 'out of range; chase unsupported')
        return not outside

    def _pre_die_list(self, tower_guid):
        if self.structures is not None:
            return self.structures.remaining.get(tower_guid, []) if tower_guid in self.structures.protected else []
        from .building_entities import STARTUP
        map_id = self.buildings.catalog[tower_guid].get('map_id')
        for row in STARTUP['buildings']:
            if row.get('id') == map_id:
                return list(row.get('pre_die_list') or ())
        raise UnsupportedTower('no pinned building placement')

    def hero_hit_amount(self, hero, target, power):
        """Source ``DealDamage`` for a hero normal attack on a building victim.

        ``CalcTotalBonus`` gives ``AD x power``; ``_CalcBuildingRatio`` passes the AD part
        whole for a normal attack; the attacker is not a building, so the victim's
        ``damage_reduce`` (``bd`` and opening-protection ``pctr``) multiplies first; then
        ``_CalcVictimResist`` on the tower's ``phy_armor`` (hero penetration 0 / 1.0, the
        accepted 7F-2 model) with ``max(int(..), 1)``; ``real_damage = int(..)``; and
        finally ``_OnTownBeforeTakeDamage`` appends ``real * (1 - user_defined[1])``.
        """
        now = self.combat.tick
        if self._pre_die_list(target.guid):
            raise UnsupportedTower('protected building damage')
        damage = hero.attack_damage * power
        damage *= self.damage_reduce(target.guid, now)
        damage = max(damage, 1)
        resist_reduce = calc_victim_resist(target.armor, 1.0)
        real = int(max(int(damage * (1 - resist_reduce)), 1))
        if self.combat.kits is not None:
            from .kit_damage import KitDamage
            real = KitDamage(self.combat.kits).physical_attack(
                hero, target, hero.attack_damage * power, defense=self.damage_reduce(target.guid, now))
        share = self.guard_town_reduction(target.guid, hero)
        if share:
            real = max(real - real * share, 0)
        self.results.append(dict(event='tower_hit', tower=target.guid, attacker=hero.guid,
                                 tick=now, damage=real, health_before=target.health,
                                 damage_reduce=self.damage_reduce(target.guid, now),
                                 guard_share=share, damage_type=DAMAGE_PHYSIC))
        return real

    def after_tower_hit(self, target, attacker_guid):
        """``KillUnit`` for a tower whose HP reached zero through a supported hit."""
        with self.lock:
            if (self.closed or self.combat.game_over or target.is_dead
                    or target.health > 0):
                return False
            if self._pre_die_list(target.guid):
                raise UnsupportedTower('protected building destruction')
            if target.sub_type == 61 and self.combat.match_end is None:
                raise UnsupportedTower('base destruction requires match-end ownership')
            attacker = self.combat.heroes.get(attacker_guid) or self.combat.wave_units.get(attacker_guid)
            detached = (self.combat.soldier_combat.trusted_caster(attacker_guid)
                        if self.combat.waves is not None else None)
            attacker = attacker or detached
            if (self.targets.get(target.guid) is not target or attacker is None
                    or getattr(attacker, 'is_tower', False) or attacker.faction == target.faction):
                raise UnsupportedTower('unsupported tower destruction attacker or target')
            if self.combat.wave_units.get(attacker_guid) is attacker or detached is attacker:
                self.buildings.combat_attackers = dict(self.combat.wave_units)
                self.buildings.combat_attackers[attacker_guid] = attacker
            gold_infos, exp_infos = self._settle_destruction(target, attacker)
            self.results.append(dict(event='tower_killed', tower=target.guid,
                                     attacker=attacker_guid, tick=self.combat.tick))
            self._destroy_tower(target.guid, attacker_guid, gold_infos, exp_infos)
            if target.sub_type == 61:
                end = self.combat.match_end
                if end is None:
                    raise UnsupportedTower('base destruction requires match-end ownership')
                end.kill_base(target.guid, self.combat.tick)
            return True

    def _settle_destruction(self, target, attacker):
        """``_CalcGoldAndExp_Building`` then ``KillTower``, before the lifecycle."""
        heroes = [h for h in self.combat.heroes.values()
                  if h.faction == attacker.faction and not h.is_tower]
        nearby = [h for h in heroes if math.hypot(h.x - target.x, h.z - target.z)
                  <= REWARDS['nearby_distance']]
        gold_infos, exp_infos = None, None
        if self.combat.settlement_salary:
            row = REWARDS['towers'].get(str(target.unit_id),
                                        dict(share_gold=0, assist_gold=0, exp=0))
            gold_infos, exp_infos = {}, {}
            for hero in heroes:
                # Each pool truncates independently in __HeroAddGold.
                gold = int(row['share_gold'] / len(heroes))
                if hero in nearby:
                    gold += int(row['assist_gold'] / len(nearby))
                hero.gold += gold
                hero.total_gold += gold
                self.combat.economy.add_unit_exp(hero, row['exp'])
                gold_infos[str(hero.guid).encode()] = ((hero.gold, hero.total_gold), gold)
                exp_infos[str(hero.guid).encode()] = hero.exp
        from .hero_lifecycle import CONSTANTS
        window = CONSTANTS['make_damage_effect_duration']
        assists = {guid for guid, tick in target.be_attacked.items()
                   if tick + window >= self.combat.tick and guid in self.combat.heroes}
        # INFERRED centre-distance proxy for native Aggregate's circle edge.
        radius = self.spells[target.guid].attack_radius
        assists.update(h.guid for h in self.combat.heroes.values()
                       if not h.is_dead and h.faction != target.faction
                       and math.hypot(h.x - target.x, h.z - target.z) <= radius)
        assists.discard(attacker.guid)
        if attacker.guid in self.combat.heroes:
            attacker.destroy_building_count += 1
            attacker.kill_any_unit_cnt += 1
        for guid in assists:
            self.combat.heroes[guid].assist_building_count += 1
        self.faction_kill_building_info[attacker.faction] += 1
        data = dict(self.faction_kill_building_info, gold_obtain_info=gold_infos)
        # Unlike 461, ``NotifyUIKillTowerEvent`` keeps the base pass-through ``PackParms``,
        # so ``bson_msgpack`` sends the two units as ExtType 43 and the client's
        # ``ext_hook`` resolves them before the kill panel reads ``victim.sub_type``.
        self.buildings._emit('NotifyUIKillTowerEvent', notify_frame(
            unit_ref(attacker.guid), unit_ref(target.guid), data, REWARDS['opcode']))
        self.results.append(dict(event='tower_rewards', tower=target.guid,
            attacker=attacker.guid, tick=self.combat.tick,
            gold={key.decode(): value[1] for key, value in (gold_infos or {}).items()},
            exp_grant=0, assists=sorted(assists),
            faction_counts=dict(self.faction_kill_building_info)))
        return gold_infos, exp_infos

    def max_hp(self, tower_guid):
        self._record(tower_guid)
        return self.buildings.hp_max(tower_guid)

    def _destroy_tower(self, tower_guid, attacker_guid, gold_infos=None, exp_infos=None):
        """Hand the zero-HP tower to the accepted 7E-1 destruction lifecycle."""
        self.on_tower_die(tower_guid, attacker_guid)
        kill = (self.buildings.kill_base if self.sub_type(tower_guid) == 61
                else self.buildings.kill_tower)
        kill(tower_guid, attacker_guid, gold_infos=gold_infos, exp_infos=exp_infos)

    # -- destruction -------------------------------------------------------

    def on_tower_die(self, tower_guid, attacker_guid):
        """``OnBuildingDie`` combat book-keeping.

        The unit transition stays in ``BuildingEntities.kill_tower`` (the accepted 7E-1
        release/cure/248/249 ordering); this only unregisters the tower's combat state.
        A bullet already in flight from this tower is blocked (INFERRED: the native bullet
        outlives its caster, but its callback cannot hit for a dead tower here).
        """
        with self.lock:
            spell = self.spells.pop(tower_guid, None)
            if spell is None:
                return False
            for bullet in [b for b in self.bullets if b.tower_guid == tower_guid]:
                self._emit_destroy_bullet(bullet, EXPLODE_BLOCK)
            self.bullets = [bullet for bullet in self.bullets
                            if bullet.tower_guid != tower_guid]
            self.results.append(dict(event='destroyed', tower=tower_guid,
                                     tick=self.combat.tick, attacker=attacker_guid,
                                     attacks=spell.attacks, hits=spell.hits,
                                     stack=spell.stack.amount))
            return True

    # -- snapshots and teardown -------------------------------------------

    def snapshot(self):
        with self.lock:
            return dict(
                spells={guid: dict(spell_id=spell.spell_id, target=spell.target_guid,
                                   active_state=spell.active_state, cd_time=spell.cd_time,
                                   stack=spell.stack.amount, attacks=spell.attacks,
                                   hits=spell.hits,
                                   damage_reduce=self.damage_reduce(guid, self.combat.tick))
                        for guid, spell in sorted(self.spells.items())},
                hp={guid: self.buildings.hp[guid] for guid in sorted(self.spells)},
                bullets=len(self.bullets), frames=self.frame_count,
                faction_kill_building_info=dict(self.faction_kill_building_info),
                results=list(self.results), closed=self.closed, persisted=False)

    def close(self):
        with self.lock:
            self.closed = True
            if self.levels is not None:
                self.levels.close()
                self.levels = None
            self.spells.clear()
            self.bullets.clear()
            self.results.clear()
            self.targets.clear()
            if self.structures is not None:
                self.structures.close()
                self.structures = None
            self.faction_kill_building_info = {1: 0, 2: 0}
            self.combat = self.buildings = None


def calc_soldier_power(node, now):
    text = node['lambda']
    match = re.fullmatch(
        r'lambda level: ([\d.]+) if core_env.total_tick_time < (\d+) else max\('
        r'([\d.]+), ([\d.]+) - ([\d.]+) \* int\(\(core_env.total_tick_time - '
        r'(\d+)\) / (\d+)\) / (\d+)\)', text)
    if match is None:
        return calc_lambda(node, None)
    opening, boundary, floor, base, step, origin, period, divisor = map(float, match.groups())
    return opening if now < boundary else max(floor, base - step * int((now - origin) / period) / divisor)


def calc_victim_resist(victim_resist, pene_percent, pene=0.0):
    """``DamageSystem._CalcVictimResist``."""
    if victim_resist >= 0:
        active = max(0.0, (victim_resist - pene) * pene_percent)
    else:
        active = victim_resist
    if active >= 0:
        return active / (RESIST_COEF + active)
    return active / (RESIST_COEF - active)
