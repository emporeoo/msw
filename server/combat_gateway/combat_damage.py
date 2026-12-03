"""Bounded source reconstruction: direct damage and one bare soldier death."""
from copy import deepcopy
from collections import deque
from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
from threading import RLock

from .building_entities import unit_ref
from . import hero_lifecycle
from .hero_attributes import HeroAttributes
from .hero_select import notify_frame
from .match_economy import DATA as ECONOMY
from .match_economy import MatchEconomy

DATA = json.loads(Path(__file__).with_name('damage_data.json').read_text())
HERO_COMBAT = json.loads(Path(__file__).with_name('hero_combat_data.json').read_text())

# Phase 7H-1 hero-death constants, all derived in ``hero_death_data.json``.
HERO_CONSTANTS = hero_lifecycle.CONSTANTS
HERO_UNIT_TYPE = HERO_CONSTANTS['unit_type_hero']
STATUS_DIE = HERO_CONSTANTS['unit_status_die']
STATUS_NORMAL = HERO_CONSTANTS['unit_status_normal']
KILL_FIRST_BLOOD = HERO_CONSTANTS['kill_event']['FIRST_BLOOD']
KILL_NORMAL = HERO_CONSTANTS['kill_event']['NORMAL_KILL']
KILL_FACTION_WIPE_OUT = HERO_CONSTANTS['kill_event']['FACTION_WIPE_OUT']
KILL_SINGLE = HERO_CONSTANTS['kill_event']['SINGLE_KILL']
KILL_FACTION_FIRST_BLOOD = HERO_CONSTANTS['kill_event']['FACTION_FIRST_BLOOD']
MAKE_DAMAGE_EFFECT_DURATION = HERO_CONSTANTS['make_damage_effect_duration']
OP_REBORN = hero_lifecycle.opcode('NotifyUnitReborn')
OP_DIE = hero_lifecycle.opcode('NotifyUnitDie')
OP_DEL = hero_lifecycle.opcode('NotifyDelUnit')
OP_REGISTER_REBORN = hero_lifecycle.opcode('NotifyRegisterUnitReborn')
OP_KILL_HERO = hero_lifecycle.opcode('NotifyUIKillHeroEvent')
RES_ENERGY = ECONOMY['constants']['res_types']['ENERGY']
UNIT_TYPE_BUILDING = HERO_CONSTANTS.get('unit_type_building', 6)


class _TowerAttributes:
    """Minimal attribute carrier for a building attacker.

    ``_apply_health`` reads ``attacker.attributes.matches`` only to decide whether an
    attacker is authoritative; towers are validated by their own pinned row instead, so
    this carries the two published values and always matches its own caster.
    """
    __slots__ = ('max_health', 'atk_damage')

    def __init__(self, max_health, atk_damage):
        self.max_health = max_health
        self.atk_damage = atk_damage

    def effective(self, name):
        return getattr(self, name, 0.0)

    def matches(self, hero):
        return True


class UnsupportedCombat(ValueError):
    pass


@dataclass
class HeroState:
    guid: int
    unit_id: int
    actor_guid: int
    faction: int
    x: float
    z: float
    human: bool
    level: int = 1
    gold: float = 300
    total_gold: float = 300
    exp: float = 0
    total_exp: float = 0
    cur_shangjin_gold: float = 0
    cur_enemy_shangjin_gold: float = 0
    layer: int = 0
    in_different_space: int = 0
    is_dead: bool = False
    exclusive_owner: object = None
    support_equipment: bool = False
    reward_proxy: bool = False
    chengjie_penalty: bool = False
    damage_made: int = 0
    burst_damage: float = 0
    make_building_total_damage: float = 0
    make_damage_detail: dict = field(default_factory=dict)
    # ``statistic_comp.statisticMakeDamage``/``statisticTakeDamage`` totals. The source
    # records them under ``_statisticGetUnitRecordType`` (a hero GUID or a unit-type
    # bucket), which the port represents the same way in ``make_damage_detail``.
    make_total_damage: float = 0
    make_hero_total_damage: float = 0
    take_total_damage: float = 0
    take_hero_total_damage: float = 0
    take_damage_detail: dict = field(default_factory=dict)
    take_damage_recent: deque = field(default_factory=deque)
    # ``statistic_comp.statisticMakeCure``/``statisticTakeCure`` totals. ``improve_detail``
    # starts with the three source ``EImproveType`` counters at zero (HERO_CURE/CURE/
    # ADD_BUFF); the achievement counters that consume them are not ported.
    make_total_cure: float = 0
    make_hero_total_cure: float = 0
    make_cure_detail: dict = field(default_factory=dict)
    improve_detail: dict = field(default_factory=lambda: {1: 0, 2: 0, 3: 0})
    be_supported_dict: dict = field(default_factory=dict)
    # ``statisticTakeBuff`` recency maps, read by the source assist resolver.
    take_recent_friend_buff: dict = field(default_factory=dict)
    take_recent_enemy_buff: dict = field(default_factory=dict)
    # ``statisticSetAssistStartTickTime``; only the unported wangrenheiya_passive sets it,
    # so it stays None and the source default window applies.
    assist_start_tick_time: int | None = None
    spell_detail: dict = field(default_factory=dict)
    spell_2_hero_detail: dict = field(default_factory=dict)
    kill_soldier_cnt: int = 0
    kill_any_unit_cnt: int = 0
    health: float = 0
    max_health: float = 0
    mana: float = 0
    max_mana: float = 0
    resource: float = 0
    max_res: float = 0
    death_energy: float = 0
    res_type: int = 0
    unit_type: int = 1
    orientation: float = 0
    current_atk1: int = 0
    attack_damage: float = 0
    attack_speed: float = 0
    attack_enabled: bool = True
    active_combat_effects: bool = False
    control_time_detail: dict = field(default_factory=dict)
    be_controlled_time_detail: dict = field(default_factory=dict)
    buff_reduce_speed_count: int = 0
    combat_status_detail: list = field(default_factory=list)
    last_enter_combat_tick: int = 0
    fake_level: int = 0
    lock_exp: bool = False
    attributes: object = None
    spell_point: int = 0
    spell_lv_dict: dict = field(default_factory=dict)
    spell_up_lv: dict = field(default_factory=dict)
    spell_need_upgrade: list = field(default_factory=list)
    modifiers: dict = field(default_factory=dict)
    # Phase 7H-1 death, hero-kill reward and respawn state. Field names follow the
    # recovered statistic component so the source formulas can be read against them.
    last_damage_spell: int | None = None
    immediate_source: int | None = None
    death_tick: int | None = None
    last_death_tick: int = 0
    last_death_position: tuple | None = None
    be_attacked: dict = field(default_factory=dict)
    kill_count: int = 0
    death_count: int = 0
    assist_count: int = 0
    cur_kill_count: int = 0
    cur_death_count: int = 0
    last_kill_count: int = 0
    left_shangjin: float = 0
    fake_dead: bool = False
    no_regen: bool = False
    invincible: bool = False
    immune_damage: bool = False
    immune_health_pct: float = 0
    status: int = 2
    model_radius: float = 0
    selectable: bool = True
    visible: bool = True
    in_grass: bool = False
    no_select: bool = False
    immune_attack_select: bool = False
    immune_special_attack_select: bool = False
    immune_spell_select: bool = False
    immune_physical: bool = False
    # ``immuneLevel1`` branches of ``damage_system._CheckCanImmune`` represented by this
    # project (magic/true). ``immune_tower`` is refused, not modelled, in kit_damage.
    immune_magic: bool = False
    immune_true_damage: bool = False
    immune_tower: bool = False
    shield: int = 0
    health_callbacks: bool = False
    fatal_proxy: bool = False
    before_kill_proxy: bool = False
    pos_snapshot: deque = field(default_factory=lambda: deque(maxlen=3))
    combo_kill_count: int = 0
    last_kill_tick: int = 0
    enter_combat_status: bool = False
    enter_combat_first_kill: bool = False
    last_make_damage_tick: int = 0
    last_take_damage_tick: int = 0
    # Phase 7I-1: an attacker of unit type BUILDING (a tower) rather than a match hero.
    is_tower: bool = False
    destroy_building_count: int = 0
    assist_building_count: int = 0

    @property
    def armor(self):
        return self.attributes.effective('phy_armor')


@dataclass
class SoldierState:
    guid: int
    faction: int
    x: float
    z: float
    yaw: float
    unit_id: int = 4039
    unit_type: int = 4
    sub_type: int = 42
    level: int = 0
    actor_guid: int = 0
    health: float = 1226
    max_health: int = 1226
    layer: int = 0
    in_different_space: int = 0
    is_dead: bool = False
    invincible: bool = False
    immune_damage: bool = False
    immune_true_damage: bool = False
    immune_health_pct: float = 0
    shield: int = 0
    health_callbacks: bool = False
    fatal_proxy: bool = False
    before_kill_proxy: bool = False
    reward_proxy: bool = False
    fake_dead: bool = False
    death_tick: int | None = None
    status: int = 2
    last_damage_spell: int | None = None
    immediate_source: int | None = None
    exclusive_owner: int | None = None
    credited_killer: int | None = None
    model_radius: float = 2.5
    armor: float = 0
    selectable: bool = True
    visible: bool = True
    in_grass: bool = False
    no_select: bool = False
    immune_attack_select: bool = False
    immune_special_attack_select: bool = False
    immune_spell_select: bool = False
    immune_physical: bool = False
    immune_magic: bool = False
    active_combat_effects: bool = False
    modifiers: dict = field(default_factory=dict)
    # ``DoModifyHealth`` stamps ``last_take_damage_tick`` on every victim, but source calls
    # ``statisticTakeDamage`` only for hero/building/boss victims, so a soldier keeps no
    # take-damage totals, window or attacker recency (damage_system.py:416-426).
    last_take_damage_tick: int = 0


@dataclass(frozen=True)
class ActionContext:
    caster: HeroState
    spell_id: int
    spell_type: int
    is_normal_attack: bool
    is_passive: bool
    origin: str = 'controlled direct action; source spell metadata only'
    cast_guid: int | None = None
    hit_event: str | None = None


class CombatDamage:
    def __init__(self, heroes, human_guids, guids, *, waves_enabled=False, wave_schedule='first', tower_levels_enabled=False,
                 roster_shells=False):
        from .basic_attack import BasicAttack, DATA as ATTACK
        from .static_world import DATA as STARTUP
        self.lock = RLock()
        self.guids = guids
        self.heroes = {}
        if type(roster_shells) is not bool:
            raise UnsupportedCombat('roster shell mode must be boolean')
        self.roster_shells = roster_shells
        roster = None
        if roster_shells:
            roster = json.loads(Path(__file__).with_name('roster_data.json').read_text(encoding='utf-8'))['heroes']
        codes = ECONOMY['constants']['attr_codes']
        for hero in heroes:
            hero_id = str(hero['unit_id'])
            row = (roster if roster is not None else ECONOMY['heroes']).get(hero_id)
            if row is None:
                raise UnsupportedCombat('no source attribute model for hero %s' % hero['unit_id'])
            if roster is None:
                base = STARTUP['unit_templates'][hero_id]['base']
            else:
                initial = row['initial']
                base = {'0': initial['level'], '1': initial['exp'], '2': initial['health'] * 100,
                        '3': initial['mana'], '4': initial['gold'], '5': initial['gold'], '13': initial['resource']}
            attributes = HeroAttributes.from_row(row, base['0'], codes)
            state = HeroState(**{k: hero[k] for k in ('guid', 'unit_id', 'actor_guid', 'faction', 'x', 'z')},
                human=hero['guid'] in human_guids, level=base['0'], exp=base['1'],
                gold=base['4'], total_gold=base['5'], health=base['2'] / 100,
                mana=base['3'], resource=base['13'], orientation=hero.get('yaw', 0),
                max_health=attributes.effective('max_health'),
                max_mana=attributes.effective('max_mana'),
                max_res=attributes.effective('max_res'),
                attack_damage=attributes.effective('atk_damage'),
                attack_speed=attributes.effective('atk_speed'),
                res_type=row['res_type'], unit_type=row['unit_type'], attributes=attributes)
            if state.unit_id == ATTACK['hero_id']:
                state.current_atk1 = ATTACK['spell_id']
            if roster is not None:
                state.current_atk1 = row['basic_attack']['spell_id'] or 0
            state.model_radius = (row['model_radius'] if roster is not None
                                  else HERO_COMBAT['heroes'][hero_id]['model_radius'])
            state.modifiers = dict(ATTACK['defaults'])
            state.pos_snapshot.append((state.x, state.z))
            self.heroes[state.guid] = state
        self.hero_identities = {h.guid: (h.unit_id, h.actor_guid, h.faction) for h in self.heroes.values()}
        self.economy = MatchEconomy(self)
        for hero in self.heroes.values():
            self.economy.init_spells(hero, (roster if roster is not None else ECONOMY['heroes'])[str(hero.unit_id)])
        self.target = None
        # Like `units`/`mapper_units`, empty until a caller registers a unit, so the
        # accepted fixtures and goldens are unchanged when no tower is bound.
        self.attacks = BasicAttack(self)
        # 7K-1A shared spell core; None unless the default-off ``--kits`` flag enables it.
        self.kits = None
        # ``sfx_system`` combined hit-FX buffers: one pending row per target, plus the
        # append list for ``is_coexistence`` rows. Published once per frame as opcode 58.
        self.hit_fx = []
        self.hit_fx_by_target = {}
        self.units = {}
        self.mapper_units = {}
        self.contexts = {}
        self.events = []
        self.event_base = 0
        self.event_consumers = {}
        self.event_factions = {}
        self.event_recipients = {}
        self.scheduled = []
        self.submitted = set()
        self.damage_batch = []
        self.damage_health = {}
        self.death_queue = []
        self.death_drain_blocked = None
        self.pending_delete = []
        self.results = []
        self.deaths = []
        self.tick = 0
        self.closed = False
        self.match_end = None
        self.runtime = None
        self._game_over = False
        self.is_no_die = False
        self.exp_soldier_pool = {1: 0, 2: 0}
        self.settlement_salary = True
        # 7H-1 match-scoped hero-kill accounting and the ordered reborn registry.
        self.is_first_blood = True
        self.faction_first_blood = []
        self.faction_kill_info = {1: 0, 2: 0}
        self.faction_die_info = {1: 0, 2: 0}
        self.reborn = {}
        self.reborn_frames = 0
        # Phase 7I-1: tower combat shares this lock, journal and GUID allocator.
        self.towers = None
        self.tower_levels_enabled = tower_levels_enabled
        from .equipment import Equipment
        self.equipment = Equipment(self)
        from .ai_movement import AIMovement
        self.ai_movement = AIMovement(self)
        self.waves = None
        self.wave_units = {}
        if waves_enabled:
            self.enable_waves(schedule=wave_schedule)
        elif wave_schedule != 'first':
            raise UnsupportedCombat('continuous schedule requires waves')

    def enable_kits(self, *, seed=None):
        """7K-1A: attach the default-off shared spell core (``--kits``)."""
        from .kit_core import KitCore
        from .kit_random import MatchRandom
        with self.lock:
            if seed is not None:
                MatchRandom.validate_seed(seed)
            if self.kits is None:
                self.kits = KitCore(self, seed)
            elif seed is not None and seed != self.kits.random.seed:
                raise UnsupportedCombat('match random seed already selected')
            return self.kits

    def enable_waves(self, *, schedule='first'):
        if self.waves is not None:
            if self.waves.schedule != schedule:
                raise UnsupportedCombat('wave schedule already selected')
            return
        if self.tick or self.closed:
            raise UnsupportedCombat('waves must be enabled at match construction')
        from .wave_spawn import WaveSpawn
        from .wave_sight import WaveSight
        from .soldier_combat import SoldierCombat
        from .soldier_ai import SoldierAI
        self.wave_sight = WaveSight(self)
        self.soldier_combat = SoldierCombat(self)
        self.soldier_ai = SoldierAI(self, self.soldier_combat)
        self.waves = WaveSpawn(self, max_waves=1, schedule=schedule)
        if self.waves.scheduler is not None and self.towers is not None:
            self.towers.buildings.building_die_subscribers.append(self.waves.scheduler.on_building_die)

    def wave_visible(self, faction, unit):
        return self.waves is not None and self.wave_sight.visible(faction, unit)

    def wave_damage(self, attacker, victim, base, spell_id, *, missile=None):
        from .tower_combat import calc_victim_resist
        launched = (self.waves is not None
                    and self.soldier_combat.authorizes_missile(missile, attacker, victim))
        if missile is not None and not launched:
            raise UnsupportedCombat('unregistered launched soldier missile')
        if (self.closed or self.game_over or self.waves is None
                or not launched and (self.wave_units.get(attacker.guid) is not attacker
                                     or attacker.is_dead or attacker.health <= 0)):
            return dict(applied=False, reason='inactive wave attacker')
        if (type(base) not in (int, float) or not math.isfinite(base) or base <= 0
                or spell_id != attacker.atk_spell):
            raise UnsupportedCombat('invalid soldier damage or spell')
        registered = (self.wave_units.get(victim.guid) is victim
                      or self.heroes.get(victim.guid) is victim
                      or self.towers is not None and self.towers.targets.get(victim.guid) is victim)
        if (not registered or victim.is_dead or victim.health <= 0
                or victim.faction == attacker.faction or victim.layer != attacker.layer
                or victim.in_different_space != attacker.in_different_space
                or victim.invincible or victim.immune_damage):
            return dict(applied=False, reason='invalid wave target')
        if getattr(victim, 'tower_target', False):
            if self.towers._pre_die_list(victim.guid):
                return dict(applied=False, reason='protected building')
            base *= self.towers.damage_reduce(victim.guid, self.tick)
        if self.waves.scheduler is not None and victim.unit_type != 1:
            base *= getattr(attacker, 'enhance_ratio', 1.0)
        amount = max(int(max(base, 1) * (1 - calc_victim_resist(victim.armor, 1.0))), 1)
        if self.kits is not None:
            from .kit_damage import KitDamage
            if victim.immune_physical:
                return dict(applied=False, reason='immune_physical')
            amount = KitDamage(self.kits).physical_attack(attacker, victim, base)
        unshielded = amount
        if self.kits is not None:
            amount = KitDamage(self.kits).attack_shields(attacker, victim, amount)
        if isinstance(victim, HeroState) and amount >= victim.health:
            self._tower_death_state(victim)
        context = ActionContext(attacker, spell_id, 1, True, False,
                                'source soldier attack animation or core missile')
        if launched:
            self.soldier_combat.authorize_context(context, missile)
        if victim.guid in self.wave_units:
            from .wave_rewards import validate
            try:
                validate(self, attacker, victim, context)
            except Exception:
                self.soldier_combat.damage_contexts.pop(id(context), None)
                raise
        if self.kits is not None:
            amount = KitDamage(self.kits).attack_shields(attacker, victim, unshielded, commit=True)
        result = self._apply_health(context, victim, amount, 1, True, True,
                                    touch_shield=amount != unshielded)
        if getattr(victim, 'tower_target', False):
            result['tower_killed'] = self.towers.after_tower_hit(victim, attacker.guid)
        if launched and victim.health > 0:
            self.soldier_combat.damage_contexts.pop(id(context), None)
        return result

    def _open(self):
        if self.closed:
            raise UnsupportedCombat('combat state is closed')

    @property
    def game_over(self):
        return self.match_end.is_gameover if self.match_end is not None else self._game_over

    @game_over.setter
    def game_over(self, value):
        if self.match_end is not None:
            self.match_end.is_gameover = value
        else:
            self._game_over = value

    def context(self, hero_guid):
        with self.lock:
            self._open()
            hero = self.heroes.get(hero_guid)
            if hero is None or not hero.human or hero.exclusive_owner is not None:
                raise UnsupportedCombat('attacker must be a registered unsummoned human hero')
            if hero_guid not in self.contexts:
                source = DATA['contexts'].get(str(hero.unit_id))
                if source is None:
                    raise UnsupportedCombat('no pinned spell metadata for attacker')
                self.contexts[hero_guid] = ActionContext(hero, **{k: source[k] for k in (
                    'spell_id', 'spell_type', 'is_normal_attack', 'is_passive')})
            return self.contexts[hero_guid]

    def create_target(self, context, x, z, yaw, *, layer=0):
        with self.lock:
            self._open()
            self._context(context)
            if self.target is not None:
                raise UnsupportedCombat('only one isolated target per match')
            if (any(type(v) not in (int, float) or not math.isfinite(v) for v in (x, z, yaw))
                    or type(layer) is not int or layer != 0):
                raise UnsupportedCombat('invalid fixture position or layer')
            guid = self.guids.allocate()
            target = SoldierState(guid, 3 - context.caster.faction, round(float(x), 2),
                                  round(float(z), 2), round(float(yaw), 2), layer=layer)
            from .basic_attack import DATA as ATTACK
            target.modifiers = dict(ATTACK['defaults'])
            from .static_world import unit_frame
            record = dict(guid=guid, unit_id=4039, faction=target.faction, actor_guid=0,
                          x=target.x, z=target.z, yaw=target.yaw)
            frame = unit_frame(record, DATA['unit_templates'], tile_id=layer)
            self.target = target
            self.units[guid] = target
            self.mapper_units[guid] = dict(x=target.x, z=target.z, layer=layer, moving=False,
                                          radius=DATA['radius'], sight=DATA['sight'])
            self.events.append(('NotifyCreateUnit', frame))
            return target

    def _context(self, context):
        if (not isinstance(context, ActionContext)
                or self.contexts.get(context.caster.guid) is not context
                or self.heroes.get(context.caster.guid) is not context.caster):
            raise UnsupportedCombat('missing, stale or cross-match action context')
        hero = context.caster
        if (hero.unit_id, hero.actor_guid, hero.faction) != self.hero_identities[hero.guid]:
            raise UnsupportedCombat('attacker unit/actor identity no longer matches the match')
        if hero.is_dead or not hero.human or hero.exclusive_owner is not None:
            raise UnsupportedCombat('unsupported attacker state')

    def _reward_state(self, attacker, victim, *, level_transition=False):
        """Source reward preconditions shared by every supported reward path.

        The phase 7F all-heroes-level-1 guard is replaced by an authoritative
        attribute-model check on the attacker: a hero whose cached level, attack
        or maximum values were changed without going through level-up growth no
        longer matches its own model and stays rejected, while a genuine level 2
        or 3 hero from salary growth matches.

        ``level_transition`` is False for the controlled 7F-1 direct-damage
        fixture, which keeps its accepted level-1 contract: that fixture never
        grants enough EXP to level up, so a crossing is still refused. Live paths
        (the organic attack and the soldier death drain) pass True.
        """
        if (not self.settlement_salary or victim.fake_dead or victim.reward_proxy
                or any(h.reward_proxy or h.support_equipment or h.chengjie_penalty
                       for h in self.heroes.values())
                or victim.level != 0 or any(self.exp_soldier_pool.values())):
            raise UnsupportedCombat('unsupported reward state')
        if not attacker.attributes.matches(attacker):
            raise UnsupportedCombat('caster attributes do not match the authoritative model')
        if not level_transition and (attacker.exp < 0
                                     or attacker.exp + DATA['exp'] >= DATA['level_up_exp']):
            raise UnsupportedCombat('hero level transition is unsupported')
        recipients = {attacker.guid}
        for hero in self.heroes.values():
            if (hero.faction == attacker.faction and not hero.is_dead
                    and math.hypot(hero.x - victim.x, hero.z - victim.z) <= DATA['reward_distance']):
                recipients.add(hero.guid)
        if recipients != {attacker.guid}:
            raise UnsupportedCombat('multi-recipient soldier reward is unsupported')

    def apply_direct_damage(self, context, victim, base, *, make_death=True,
                            damage_type=7, bonuses=(), expose_vision=False):
        with self.lock:
            self._open()
            self._context(context)
            if victim is None or victim is not self.target:
                raise UnsupportedCombat('missing, stale or cross-match victim')
            if (victim.unit_id, victim.unit_type, victim.sub_type, victim.actor_guid) != (4039, 4, 42, 0):
                raise UnsupportedCombat('unsupported victim identity')
            if type(base) is not int or not 0 < base <= 2147483647 or damage_type != 7 or type(damage_type) is not int:
                raise UnsupportedCombat('positive integral DIRECT_DAMAGE type 7 required')
            if bonuses or expose_vision or type(make_death) is not bool:
                raise UnsupportedCombat('unsupported damage options')
            if self.game_over or self.is_no_die:
                return dict(applied=False, reason='game_over' if self.game_over else 'is_no_die')
            if victim.is_dead:
                return dict(applied=False, reason='already_dead')
            if victim.guid not in self.units:
                raise UnsupportedCombat('victim is no longer registered')
            if victim.invincible or victim.immune_damage:
                return dict(applied=False, reason='invincible' if victim.invincible else 'immune_damage')
            attacker = context.caster
            if attacker.in_different_space != victim.in_different_space:
                return dict(applied=False, reason='different_space')
            if attacker.layer != victim.layer:
                raise UnsupportedCombat('cross-layer damage is outside the supported fixture')
            if (victim.shield or victim.health_callbacks or victim.fatal_proxy or victim.before_kill_proxy):
                raise UnsupportedCombat('unsupported shield or damage/death interception')
            if (type(victim.immune_health_pct) not in (int, float)
                    or not math.isfinite(victim.immune_health_pct) or not 0 <= victim.immune_health_pct <= 1):
                raise UnsupportedCombat('invalid immune_health_pct')
            self._reward_state(attacker, victim)
            return self._apply_health(context, victim, base, 7, False, make_death)

    def apply_physical_damage(self, cast):
        from .basic_attack import physical_damage
        with self.lock:
            self._open()
            if (self.attacks.casts.get(cast.context.caster.guid) is not cast
                    or 'hit' not in cast.fired or cast.hit_consumed):
                raise UnsupportedCombat('stale physical cast')
            cast.hit_consumed = True
            self.attacks.validate(cast.context.caster, cast.target, at_hit=True)
            targets = [cast.target] + self.attacks.secondary_targets(cast)
            if self.kits is not None:
                return self._apply_kit_physical_damage(cast, targets)
            planned = []
            for target in targets:
                if getattr(target, 'tower_target', False):
                    # Phase 7I-1: a hero normal attack on a building victim.
                    from .basic_attack import DATA as ATTACK
                    amount = self.towers.hero_hit_amount(cast.context.caster, target,
                                                         ATTACK['power'])
                else:
                    amount = physical_damage(cast.context.caster, target)
                if target.guid in self.wave_units:
                    from .wave_rewards import validate
                    validate(self, cast.context.caster, target, cast.context)
                if target.guid in self.wave_units and (target.health < target.max_health * .2
                        or target.health < self.waves.direct_kill_damage):
                    amount = target.health
                if isinstance(target, HeroState) and amount >= target.health:
                    self._hero_death_state(cast.context.caster, target)
                planned.append((target, amount))
            results = []
            for target, amount in planned:
                result = self._apply_health(cast.context, target, amount, 1, True, True)
                result.update(victim=target.guid, secondary=target is not cast.target,
                              damage_sub_type=7 if target is not cast.target else 0)
                if getattr(target, 'tower_target', False):
                    result['tower_killed'] = self.towers.after_tower_hit(
                        target, cast.context.caster.guid)
                results.append(result)
            return results[0] | dict(victims=results)

    def _apply_kit_physical_damage(self, cast, targets):
        from .kit_core import Spell
        from .kit_damage import KitDamage, PHYSIC, SOURCE_DAMAGE_EVENTS
        context, attacker = cast.context, cast.context.caster
        if (context.spell_id != 100101 or type(context.cast_guid) is not int or context.cast_guid <= 0
                or context.spell_type != 1 or not context.is_normal_attack or context.is_passive):
            raise UnsupportedCombat('organic kit damage requires its original normal-attack context')
        spell = Spell(context.spell_id, 'atk1', context.cast_guid, caster_guid=attacker.guid)
        damage = KitDamage(self.kits)
        proto = spell.proto['damage'][0]
        damage._hero(attacker)
        for target in targets:
            damage._victim(attacker, target, spell)
            damage._refuse_subscribers(attacker, target, modeled=SOURCE_DAMAGE_EVENTS)
            damage.core.shields.validate(target)
            damage.vamp_rate(attacker, target, spell, PHYSIC, proto,
                             7 if target is not cast.target else None, consume=False)
            if target.guid in self.wave_units:
                from .wave_rewards import validate
                validate(self, attacker, target, context)
        base = damage.total_bonus(attacker, None, proto, calc_target=False)
        results = []
        secondary_first = True
        for target in targets:
            if target.is_dead or target.invincible or target.immune_damage:
                continue
            sub_type = 7 if target is not cast.target else None
            amount, origin, vamp, critical, touch_shield, without_shield = damage._deal_one(
                attacker, target, spell, base, 1., 0, proto, sub_type=sub_type,
                is_first=True if target is cast.target else secondary_first)
            if target is not cast.target:
                secondary_first = False
            if target.is_dead or target.invincible or target.immune_damage:
                continue
            result = self._apply_health(context, target, amount, PHYSIC, True, True,
                                        is_crit=critical, damage_sub_type=sub_type,
                                        touch_shield=touch_shield, origin=origin,
                                        source_spell=spell, damage_without_shield=without_shield)
            if not result.get('source_suppressed'):
                damage._statistics(attacker, target, spell, PHYSIC, result['real_reduce'])
            damage.normal_attack_magic(attacker, target, spell)
            result.update(victim=target.guid, secondary=target is not cast.target,
                          damage_sub_type=sub_type or 0, is_crit=critical, vamp_cure=vamp)
            if getattr(target, 'tower_target', False) and not result.get('source_suppressed'):
                result['tower_killed'] = target.is_dead or self.towers.after_tower_hit(target, attacker.guid)
            results.append(result)
        return results[0] | dict(victims=results) if results else dict(applied=False, victims=[])

    def _apply_health(self, context, victim, base, damage_type, hit_flash, make_death, *, is_crit=False,
                      damage_sub_type=None, touch_shield=False, origin=None,
                      source_spell=None, damage_without_shield=None, is_dot=False,
                      is_debuff=False, show_text=True, extra_info=None):
        if source_spell is not None:
            if (source_spell.spell_id != context.spell_id or source_spell.guid != context.cast_guid
                    or source_spell.caster_guid not in (None, context.caster.guid)
                    or type(damage_without_shield) not in (int, float)
                    or not math.isfinite(damage_without_shield) or damage_without_shield < 0):
                raise UnsupportedCombat('invalid source damage event context')
        if self.kits is not None:
            self.kits.shields.validate(victim)
            if source_spell is None:
                kit = self.kits.heroes.get(victim.guid)
                if kit is not None and any(kit.hooks.get(event) for event in
                        ('ON_BEFORE_CAL_HEALTH', 'ON_BEFORE_TAKE_FATAL_DAMAGE', 'ON_CAL_HEALTH')):
                    raise UnsupportedCombat('health callbacks require the source Spell context')
        attacker = context.caster
        reduction = base
        if victim.immune_health_pct and victim.health - base < victim.max_health * victim.immune_health_pct:
            reduction = max(victim.health - victim.max_health * victim.immune_health_pct, 0)
        suppressed = False
        if source_spell is not None and self.kits is not None:
            ratios = []
            self.kits._publish_source_event(victim.guid, 'ON_BEFORE_CAL_HEALTH',
                event_dmg_type=damage_type, event_real_damage=base, event_health_reduce=reduction,
                event_reduce_calc_lst=ratios, event_attacker=attacker, event_spell=source_spell)
            for ratio in ratios:
                if type(ratio) not in (int, float) or not math.isfinite(ratio):
                    raise UnsupportedCombat('health calculation ratios must be finite numbers')
                reduction *= ratio
                suppressed |= ratio <= 0
            if not math.isfinite(reduction):
                raise UnsupportedCombat('health calculation overflow')
        if not make_death and reduction >= victim.health:
            reduction = victim.health - 1
        if source_spell is not None and self.kits is not None and not suppressed:
            if reduction >= victim.health:
                proxies = []
                self.kits._publish_source_event(victim.guid, 'ON_BEFORE_TAKE_FATAL_DAMAGE',
                    is_proxy_list=proxies, event_spell=source_spell,
                    event_attacker=attacker, death_damage=reduction)
                suppressed = bool(proxies)
            if not suppressed:
                from .kit_damage import KitDamage
                KitDamage(self.kits)._preflight_reduction(attacker, victim, reduction)
        if suppressed:
            result = dict(applied=False, health_before=victim.health, health=victim.health,
                          requested=base, reduction=0, real_reduce=0, spell_id=context.spell_id,
                          tick=self.tick, source_suppressed=True)
            if context.cast_guid is not None:
                result.update(cast_guid=context.cast_guid, hit_event=context.hit_event,
                              origin=context.origin, damage_type=damage_type)
            return result
        before = victim.health
        real_reduce = 0
        if reduction > 0:
            victim.health = before - reduction
            if isinstance(victim, HeroState):
                # Source ``unitDie`` floors a hero at 0 HP; the soldier fixture keeps its
                # accepted signed-overkill value, which its own tests pin.
                victim.health = max(0.0, victim.health)
            real_reduce = max(0, max(before, 0) - max(victim.health, 0))
            if source_spell is not None and self.kits is not None:
                self.kits._publish_source_event(victim.guid, 'ON_CAL_HEALTH',
                    event_dmg_type=damage_type, event_real_damage=base,
                    event_health_reduce=reduction, event_real_health_reduce=real_reduce)
            self.damage_health[victim.guid] = victim.health
            args = (damage_type, reduction, is_crit, hit_flash, touch_shield, show_text)
            if victim.health == 0:
                self.events.append(('NotifyDamage', notify_frame(unit_ref(attacker.guid),
                    unit_ref(victim.guid), 0, *args, 253)))
            else:
                self.damage_batch.append((attacker.guid, victim.guid, 0, *args))
        elif touch_shield and self.kits is not None and getattr(victim, 'human', False):
            from .kit_core import E
            self.kits._emit('NotifyCombatText', unit_ref(victim.guid), E['ECombatText']['ABSORB'],
                            recipient=victim.guid)
        if source_spell is None:
            self._record_damage(context, victim, reduction, real_reduce)
        if self.kits is not None:
            # Source observers see resolved damage before HP floors, including lethal hits.
            details = {}
            if source_spell is not None:
                details = dict(event_spell=source_spell, event_damage_without_shield=damage_without_shield,
                               event_health_reduce=reduction, event_is_debuff=is_debuff,
                               weather_dot=is_dot, extra_info=extra_info)
            self.kits.take_damage(
                victim.guid, addition=damage_sub_type == 5, event_caster=attacker,
                event_target=victim, event_real_damage=base,
                event_dmg_type=damage_type,
                event_sub_type=damage_sub_type if source_spell is not None else damage_sub_type or 0,
                event_is_crit=is_crit,
                event_origin_damage=base if origin is None else origin, **details)
        if source_spell is not None and attacker is not victim:
            self._record_damage(context, victim, reduction, real_reduce)
        if self.waves is not None and real_reduce > 0:
            self.soldier_ai.on_damage(attacker, victim, self.tick)
        if victim.health <= 0:
            self.death_queue.append((attacker, victim, context))
        result = dict(applied=reduction > 0, health_before=before, health=victim.health,
                      requested=base, reduction=reduction, real_reduce=real_reduce,
                      spell_id=context.spell_id, tick=self.tick)
        if context.cast_guid is not None:
            result.update(cast_guid=context.cast_guid, hit_event=context.hit_event,
                          origin=context.origin, damage_type=damage_type)
        return result

    def _record_damage(self, context, victim, reduction, real_reduce):
        attacker = context.caster
        attacker.damage_made += real_reduce
        attacker.last_make_damage_tick = self.tick
        attacker.enter_combat_status = True
        victim.last_damage_spell = context.spell_id
        victim.immediate_source = attacker.guid
        if isinstance(victim, HeroState):
            # ``statisticTakeDamage`` records the assist window on the victim. A hero is
            # never the project's summon-owned fixture, so ``exclusive_owner`` stays unset.
            victim.be_attacked[attacker.guid] = self.tick
            victim.last_take_damage_tick = self.tick
            victim.enter_combat_status = True
            if context.cast_guid is not None and victim.human and attacker.unit_type == 1 and not attacker.is_tower:
                self.event_recipients[len(self.events)] = victim.guid
                self.events.append(('NotifyHitedByHero', notify_frame(unit_ref(attacker.guid), 286)))
            if (reduction > 0 and self.towers is not None and isinstance(attacker, HeroState)
                    and not attacker.is_tower):
                # ``ON_MAKE_DAMAGE`` -> ``_OnEnemyHeroMakeDamageInTower`` (Phase 7I-1).
                self.towers.on_hero_make_damage(attacker, victim)
        else:
            victim.exclusive_owner = attacker.guid
            if getattr(victim, 'tower_target', False) and real_reduce > 0:
                victim.be_attacked[attacker.guid] = self.tick

    def schedule_damage(self, event_id, due, context, victim, base, **options):
        with self.lock:
            self._open()
            self._context(context)
            if not isinstance(event_id, str) or not event_id or type(due) is not int or due < 0:
                raise UnsupportedCombat('invalid controlled event identity or deadline')
            if victim is not self.target or victim is None:
                raise UnsupportedCombat('missing, stale or cross-match victim')
            if event_id in self.submitted:
                return False
            self.scheduled.append((due, event_id, context, victim, base, options))
            self.submitted.add(event_id)
            return True

    def _flush_damage(self):
        if self.damage_batch:
            health = [(guid, int(value)) for guid, value in self.damage_health.items()]
            self.events.append(('NotifyDamageList', notify_frame(self.damage_batch, health, 252)))
            self.damage_batch = []
        self.damage_health.clear()

    def _drain_deaths(self):
        queue, self.death_queue = self.death_queue, []
        for index, (attacker, victim, context) in enumerate(queue):
            if self.game_over or victim.is_dead or victim.health > 0:
                continue
            hero_victim = isinstance(victim, HeroState)
            if not hero_victim and self.units.get(victim.guid) is not victim:
                continue
            if victim.guid in self.wave_units:
                from .wave_rewards import settle
                settle(self, attacker, victim, context)
                continue
            launched = (self.waves is not None
                        and self.soldier_combat.authorizes_context(context, attacker, victim))
            if getattr(attacker, 'is_tower', False) or attacker.guid in self.wave_units or launched:
                # Phase 7I-1: a tower's hit was lethal. Source ``KillUnit`` ->
                # ``ExtractAssistsInfo`` credits the most recent hero damage maker, whose kill
                # then runs the accepted hero branch; with none, the tower is the killer.
                if not hero_victim:
                    continue
                credited = self._tower_kill_credit(victim)
                try:
                    if credited is None:
                        self._tower_death_state(victim)
                    else:
                        self._hero_death_state(credited, victim)
                except UnsupportedCombat as error:
                    self.death_queue = queue[index:]
                    if self.death_drain_blocked is None or self.death_drain_blocked['reason'] != str(error):
                        self.death_drain_blocked = dict(victim=victim.guid, reason=str(error),
                                                        tick=self.tick, rejected=True, retained=True)
                    return
                self.death_drain_blocked = None
                if credited is None:
                    self._settle_tower_kill(attacker, victim, context)
                    if attacker.guid in self.wave_units or launched:
                        self.deaths[-1]['killer_kind'] = 'soldier'
                else:
                    self._settle_hero_death(credited, victim, context)
                    self.deaths[-1].update(killer_kind='hero', immediate_killer=attacker.guid)
                continue
            try:
                if (self.heroes.get(attacker.guid) is not attacker
                        or self.hero_identities.get(attacker.guid) != (
                            attacker.unit_id, attacker.actor_guid, attacker.faction)):
                    raise UnsupportedCombat('death attacker identity changed')
                if hero_victim:
                    self._hero_death_state(attacker, victim)
                else:
                    self._reward_state(attacker, victim, level_transition=True)
            except UnsupportedCombat as error:
                self.death_queue = queue[index:]
                if self.death_drain_blocked is None or self.death_drain_blocked['reason'] != str(error):
                    self.death_drain_blocked = dict(victim=victim.guid, reason=str(error), tick=self.tick,
                                                   rejected=True, retained=True)
                return
            self.death_drain_blocked = None
            if hero_victim:
                self._settle_hero_death(attacker, victim, context)
                continue
            attacker.gold += DATA['gold']
            attacker.total_gold += DATA['gold']
            attacker.cur_shangjin_gold += DATA['gold']
            for hero in self.heroes.values():
                if hero.faction != attacker.faction:
                    hero.cur_enemy_shangjin_gold += DATA['gold']
            # Source `_CalcGoldAndExp`: level-difference ratio, then the empty
            # soldier EXP pool, then the shared AddUnitExp (258 or level-up).
            ratio = self.economy.level_diff_exp_ratio(victim, attacker)
            granted = int(DATA['exp'] * ratio)
            pool_bonus = self.economy.exp_pool_bonus(attacker, granted)
            if pool_bonus:
                self.economy.add_unit_exp(attacker, int(pool_bonus))
            self.economy.add_unit_exp(attacker, granted)
            granted += pool_bonus
            gold = {str(attacker.guid).encode(): ((attacker.gold, attacker.total_gold), DATA['gold'])}
            exp = {str(attacker.guid).encode(): attacker.exp}
            victim.health = 0
            victim.is_dead = True
            victim.death_tick = self.tick
            victim.status = 1
            victim.credited_killer = attacker.guid
            attacker.kill_soldier_cnt += 1
            attacker.kill_any_unit_cnt += 1
            removed = self.mapper_units.pop(victim.guid, None) is not None
            self.ai_movement.remove(victim.guid)
            self.deaths.append(dict(attacker=attacker.guid, immediate_source=victim.immediate_source,
                exclusive_owner=victim.exclusive_owner, victim=victim.guid, assists=[],
                gold=DATA['gold'], exp=granted, exp_ratio=ratio, exp_pool_bonus=pool_bonus,
                spell_id=context.spell_id, tick=self.tick,
                stopped_movement=True, mapper_removed=removed, transient_state_cleared=True))
            self.events.append(('NotifyUnitDie', notify_frame(unit_ref(attacker.guid), unit_ref(victim.guid),
                False, gold, exp, True, False, False, False, 248)))
            self.pending_delete.append(victim.guid)
        self.death_drain_blocked = None

    # -- Phase 7H-1: hero victim, hero kill, reborn ---------------------------

    def hero_victim(self, victim_guid):
        """Resolve a registered hero victim for a controlled damage event."""
        with self.lock:
            self._open()
            victim = self.heroes.get(victim_guid)
            if victim is None:
                raise UnsupportedCombat('unknown hero victim')
            return victim

    def apply_hero_damage(self, context, victim, base, *, damage_type=7):
        """Source-shaped lethal/non-lethal damage against a real match hero.

        This is the 7H-1 *entry point*, not a second damage pipeline: it validates the
        hero victim, then reuses :meth:`_apply_health` and :meth:`_drain_deaths`, so the
        death, reward, notification and reborn work all run in the accepted combat code.
        The accepted soldier ``apply_direct_damage`` contract is untouched.
        """
        with self.lock:
            self._open()
            self._context(context)
            if not isinstance(victim, HeroState) or self.heroes.get(victim.guid) is not victim:
                raise UnsupportedCombat('missing, stale or cross-match hero victim')
            if type(base) is not int or not 0 < base <= 2147483647 or damage_type != 7:
                raise UnsupportedCombat('positive integral DIRECT_DAMAGE type 7 required')
            if self.game_over or self.is_no_die:
                return dict(applied=False, reason='game_over' if self.game_over else 'is_no_die')
            if victim.is_dead or victim.health <= 0:
                return dict(applied=False, reason='already_dead')
            attacker = context.caster
            if victim is attacker or victim.faction == attacker.faction:
                raise UnsupportedCombat('same-faction hero kill unsupported')
            if victim.invincible or victim.immune_damage:
                return dict(applied=False, reason='invincible' if victim.invincible else 'immune_damage')
            if attacker.in_different_space != victim.in_different_space:
                return dict(applied=False, reason='different_space')
            if attacker.layer != victim.layer:
                raise UnsupportedCombat('cross-layer hero damage is unsupported')
            if (type(victim.immune_health_pct) not in (int, float)
                    or not math.isfinite(victim.immune_health_pct)
                    or not 0 <= victim.immune_health_pct <= 1):
                raise UnsupportedCombat('invalid immune_health_pct')
            if victim.immune_health_pct:
                raise UnsupportedCombat('hero immunity thresholds are unsupported')
            if base >= victim.health:
                # Decide the unsupported branches before any health mutation.
                self._hero_death_state(attacker, victim)
            return self._apply_health(context, victim, base, 7, False, True)

    def schedule_hero_damage(self, event_id, due, context, victim, base):
        """Queue one controlled hero damage event on the match clock."""
        with self.lock:
            self._open()
            self._context(context)
            if not isinstance(event_id, str) or not event_id or type(due) is not int or due < 0:
                raise UnsupportedCombat('invalid controlled event identity or deadline')
            if not isinstance(victim, HeroState) or self.heroes.get(victim.guid) is not victim:
                raise UnsupportedCombat('missing, stale or cross-match hero victim')
            if type(base) is not int or not 0 < base <= 2147483647:
                raise UnsupportedCombat('positive integral DIRECT_DAMAGE type 7 required')
            if event_id in self.submitted:
                return False
            self.scheduled.append((due, event_id, context, victim, base, {}))
            self.submitted.add(event_id)
            return True

    def apply_tower_damage(self, spell, victim, amount, *, shield_addition=0):
        """Phase 7I-1: one authoritative tower attack on a hero.

        This is an *entry point*, not a second pipeline. The tower module computes the
        source-shaped amount; this applies it through :meth:`_apply_health`, so HP,
        replication, attribution, death drain, rewards and reborn all run in the accepted
        combat code. A tower is not a hero, so hero-kill settlement is deliberately skipped:
        the 7H-1 ``KillUnit`` hero branch requires a hero killer, and inventing a tower killer
        record would be an unsupported rule. The victim still dies through the source
        ``unitDie`` state, is queued for reborn, and keeps its death notifications.
        """
        with self.lock:
            self._open()
            if (type(shield_addition) is not int or shield_addition < 0
                    or shield_addition > amount):
                raise UnsupportedCombat('invalid tower addition damage')
            if self.wave_units.get(victim.guid) is victim:
                if type(amount) is not int or not 0 < amount <= 2147483647:
                    raise UnsupportedCombat('positive integral tower damage required')
                if victim.is_dead or victim.health <= 0 or self.game_over:
                    return dict(applied=False, reason='inactive victim')
                from .wave_rewards import validate
                validate(self, self._tower_context(spell).caster, victim, self._tower_context(spell))
                return self._apply_health(self._tower_context(spell), victim, amount, 1, True, True)
            if not isinstance(victim, HeroState) or self.heroes.get(victim.guid) is not victim:
                raise UnsupportedCombat('missing, stale or cross-match hero victim')
            if type(amount) is not int or not 0 < amount <= 2147483647:
                raise UnsupportedCombat('positive integral tower damage required')
            if self.game_over or self.is_no_die:
                return dict(applied=False, reason='game_over' if self.game_over else 'is_no_die')
            if victim.is_dead or victim.health <= 0:
                return dict(applied=False, reason='already_dead')
            if victim.invincible or victim.immune_damage:
                return dict(applied=False, reason='invincible' if victim.immune_damage is False
                            else 'immune_damage')
            # Source `DoModifyHealth` only rejects a different *space*; it does not compare
            # structural layers. The live proof showed a PLAYING hero carrying a non-zero layer,
            # so a layer equality guard here would raise mid-match and close the connection.
            if victim.in_different_space:
                return dict(applied=False, reason='different_space')
            if (type(victim.immune_health_pct) not in (int, float)
                    or not math.isfinite(victim.immune_health_pct)
                    or not 0 <= victim.immune_health_pct <= 1):
                raise UnsupportedCombat('invalid immune_health_pct')
            unshielded = amount - shield_addition
            if self.kits is not None:
                from .kit_damage import KitDamage
                amount = KitDamage(self.kits).attack_shields(
                    self._tower_context(spell).caster, victim, unshielded, addition=shield_addition)
            if amount >= victim.health:
                # Decide the unsupported branches before any health mutation.
                credited = self._tower_kill_credit(victim)
                if credited is None:
                    self._tower_death_state(victim)
                else:
                    self._hero_death_state(credited, victim)
            context = self._tower_context(spell)
            if self.kits is not None:
                amount = KitDamage(self.kits).attack_shields(
                    context.caster, victim, unshielded, commit=True, addition=shield_addition)
                if amount >= victim.health:
                    credited = self._tower_kill_credit(victim)
                    if credited is None:
                        self._tower_death_state(victim)
                    else:
                        self._hero_death_state(credited, victim)
            return self._apply_health(context, victim, amount, 1, True, True,
                                      touch_shield=amount != unshielded + shield_addition)

    def _tower_context(self, spell):
        """The source spell context of the tower's own attack (not a hero attack)."""
        if not hasattr(self, '_tower_contexts'):
            self._tower_contexts = {}
        cached = self._tower_contexts.get(spell.tower_guid)
        if cached is None:
            caster = self._tower_caster(spell.tower_guid)
            cached = ActionContext(caster, spell.spell_id, 2, False, True,
                                   'organic tower smart-guided bullet arrival', None, 'arrive')
            self._tower_contexts[spell.tower_guid] = cached
        return cached

    def _tower_caster(self, tower_guid):
        """A minimal building attacker carrying the authoritative tower identity."""
        if not hasattr(self, '_tower_casters'):
            self._tower_casters = {}
        caster = self._tower_casters.get(tower_guid)
        if caster is not None:
            return caster
        record = self.towers.buildings.units.get(tower_guid)
        if record is None:
            raise UnsupportedCombat('unknown tower caster')
        attack_damage = self.towers.row(tower_guid).attack_damage
        caster = HeroState(guid=tower_guid, unit_id=record['unit_id'], actor_guid=0,
                           faction=record['faction'], x=record['x'], z=record['z'],
                           human=False, unit_type=UNIT_TYPE_BUILDING,
                           health=self.towers.max_hp(tower_guid),
                           max_health=self.towers.max_hp(tower_guid),
                           attack_damage=attack_damage)
        caster.is_tower = True
        caster.attributes = _TowerAttributes(caster.max_health, attack_damage)
        self._tower_casters[tower_guid] = caster
        return caster

    def _tower_death_state(self, victim):
        """Preconditions for a tower-caused hero death, all checked before any HP change."""
        if (victim.fake_dead or victim.reward_proxy or victim.unit_type != HERO_UNIT_TYPE
                or victim.exclusive_owner is not None or victim.in_different_space):
            raise UnsupportedCombat('unsupported hero victim state')
        if self.heroes.get(victim.guid) is not victim:
            raise UnsupportedCombat('invalid hero victim identity')
        return True

    def _tower_kill_credit(self, victim):
        """``ExtractAssistsInfo`` for a non-hero killer: the most recent hero damage maker.

        Damage makers inside ``MAKE_DAMAGE_EFFECT_DURATION`` are sorted by their last
        damage tick, newest first, and the first hero among them becomes the killer.
        """
        recent = sorted(victim.be_attacked.items(), key=lambda row: row[1], reverse=True)
        for guid, tick in recent:
            hero = self.heroes.get(guid)
            if (hero is not None and hero is not victim and not hero.is_tower
                    and tick + MAKE_DAMAGE_EFFECT_DURATION >= self.tick):
                return hero
        return None

    def _settle_tower_kill(self, attacker, victim, context):
        """``KillUnit`` for a hero victim whose only recent damage maker was a tower.

        Same transition as the hero branch: stop/cancel intent and lane movement, the
        source ``unitDie`` state and the reborn registration with its 251. Source
        ``_CalcGoldAndExp`` returns nothing for a non-hero killer, so there is no bounty,
        EXP or assist payment and ``gold_infos``/``exp_infos`` are ``None``.
        ``_DeathRecord`` still runs ``statistic_system.KillHero``: ``RecordKillHeroCount``
        counts the tower faction's kill and the victim's death with ``[NORMAL_KILL]``, and
        ``NotifyUIKillHeroEvent`` (461) names the tower as the killer.
        """
        was_chasing = victim.guid in self.attacks.chase
        self.attacks.cancel(victim.guid)
        if self.kits is not None:
            self.kits.died(victim.guid)
        lane = self.runtime.lanes.get(victim.guid) if self.runtime else None
        if lane is not None:
            if lane.movement.direction is not None or was_chasing:
                self.events.append(('NotifyStopNormalMove', notify_frame(
                    unit_ref(victim.guid), victim.x, victim.z, 1)))
            lane.movement.direction = None
            lane.movement.last_input_ms = None
        victim.health = 0
        victim.is_dead = True
        victim.death_tick = self.tick
        victim.last_death_tick = self.tick
        victim.last_death_position = (victim.x, victim.z)
        victim.status = STATUS_DIE
        victim.pos_snapshot.clear()
        removed = self.mapper_units.pop(victim.guid, None) is not None
        self.ai_movement.remove(victim.guid)
        # ``RecordKillHeroCount`` / ``statisticBeKilled`` with a non-hero attacker.
        self.faction_die_info[victim.faction] = self.faction_die_info.get(victim.faction, 0) + 1
        self.faction_kill_info[attacker.faction] = self.faction_kill_info.get(attacker.faction, 0) + 1
        victim.last_kill_count = victim.cur_kill_count
        victim.combo_kill_count = 0
        victim.cur_kill_count = 0
        victim.death_count += 1
        victim.cur_death_count += 1
        victim.cur_shangjin_gold = 0
        victim.cur_enemy_shangjin_gold = 0
        events = [KILL_NORMAL]
        data = {'event': events}
        for guid, hero in self.heroes.items():
            data[str(guid)] = (hero.kill_count, hero.death_count, hero.assist_count)
        data['vs'] = dict(self.faction_kill_info)
        data['gold_obtain_info'] = None
        data['victim_cur_death_count'] = victim.cur_death_count
        data['victim_left_shangjin'] = victim.left_shangjin
        self.events.append(('NotifyUIKillHeroEvent', notify_frame(
            attacker.guid, victim.guid, [], data, OP_KILL_HERO)))
        is_shutdown = victim.last_kill_count >= 3
        self.events.append(('NotifyUnitDie', notify_frame(
            unit_ref(attacker.guid), unit_ref(victim.guid), False, None, None, True, False,
            False, is_shutdown, OP_DIE)))
        self._register_reborn(victim)
        self.deaths.append(dict(victim_kind='hero', killer_kind='tower',
            attacker=attacker.guid, immediate_source=victim.immediate_source,
            victim=victim.guid, assists=[], rewards={}, gold=0, exp=0, events=events,
            spell_id=context.spell_id, tick=self.tick, level=victim.level,
            reborn_ms=self.reborn.get(victim.guid), stopped_movement=True,
            mapper_removed=removed, transient_state_cleared=True,
            bounty_paid=False, is_shutdown=is_shutdown))
        self.pending_delete.append(victim.guid)

    def tower_target(self, tower_guid):
        """Phase 7I-1: the attack-input view of a live enemy-attackable tower, or None."""
        with self.lock:
            self._open()
            if self.towers is None:
                return None
            return self.towers.target(tower_guid)

    def _hero_death_state(self, attacker, victim):
        """Every precondition of the bounded hero-kill branch, before settlement."""
        if getattr(attacker, 'is_tower', False) and self.towers is not None:
            # Phase 7I-1 tower mode. A building attacker is not a match hero, so the hero
            # reward branch cannot run; ``_settle_tower_kill`` owns this death instead.
            return self._tower_death_state(victim)
        if not self.settlement_salary:
            # Source ``_GetDeathRecord`` pays nothing without ``gaming_settlement_salary``.
            raise UnsupportedCombat('unsupported reward state')
        if (victim.fake_dead or victim.reward_proxy or victim.unit_type != HERO_UNIT_TYPE
                or victim.exclusive_owner is not None or victim.in_different_space):
            raise UnsupportedCombat('unsupported hero victim state')
        if victim.level not in hero_lifecycle.REBORN_ROWS:
            raise UnsupportedCombat('unsupported hero victim level')
        if not attacker.attributes.matches(attacker):
            raise UnsupportedCombat('caster attributes do not match the authoritative model')
        if (self.heroes.get(victim.guid) is not victim
                or self.hero_identities[victim.guid] != (victim.unit_id, victim.actor_guid, victim.faction)
                or victim.faction == attacker.faction):
            raise UnsupportedCombat('invalid hero victim identity or faction')
        for hero in [attacker] + self._hero_reward_recipients(attacker, victim)[1]:
            if (not hero.attributes.matches(hero) or hero.reward_proxy
                    or hero.support_equipment or hero.chengjie_penalty):
                raise UnsupportedCombat('unsupported hero reward recipient')

    def _hero_reward_recipients(self, attacker, victim):
        """``ExtractAssistsInfo``: damage history, then the source enhance maps.

        Source order (``statistic_system.py:140-208``): every damage maker inside the
        assist window, then the attacker itself, then the three recency maps folded into
        an ``enhance_dict`` and appended newest-first. The port keeps its existing
        recipient expansion (proximity) for the reward split, which source does not have
        here; that is the accepted 7H-2 behaviour and is unchanged.

        ``victim.assist_start_tick_time`` is always ``None`` in 7K-1A because only the
        unported ``wangrenheiya_passive`` sets it, so the window is
        ``tick - MAKE_DAMAGE_EFFECT_DURATION`` as the source default. Source applies the
        same start to the damage history and the enhance maps (``:146-150``).
        """
        start = self.tick - MAKE_DAMAGE_EFFECT_DURATION
        override = getattr(victim, 'assist_start_tick_time', None)
        if override is not None:
            start = override
        recent = sorted(victim.be_attacked.items(), key=lambda row: row[1], reverse=True)
        assists = [self.heroes[guid] for guid, tick in recent
                   if guid in self.heroes and guid != attacker.guid
                   and self.heroes[guid].faction != victim.faction
                   and tick >= start]
        assists.extend(self._assist_enhance(attacker, victim, start, assists))
        recipients = list(assists)
        recipients.extend(hero for hero in self.heroes.values()
            if hero is not attacker and hero.faction == attacker.faction
            and hero not in recipients
            and math.hypot(hero.x - victim.x, hero.z - victim.z) <= hero_lifecycle.ASSIST_DISTANCE)
        return assists, recipients

    def _assist_enhance(self, attacker, victim, start, existing):
        """``enhance_dict``: the three recency maps, appended newest-tick-first.

        Source filters each map by ``assist_start_tick_time``, keeps the newest tick per
        GUID, sorts descending by that tick, and appends units not already present. Only
        registered heroes can become assists, and the source's later pass removes
        same-faction and self entries, which the faction filter here reproduces.
        """
        enhance = {}
        for source in (attacker.take_recent_friend_buff, attacker.be_supported_dict,
                       victim.take_recent_enemy_buff):
            for guid, tick in source.items():
                if tick < start:
                    continue
                if enhance.get(guid, tick) <= tick:
                    enhance[guid] = tick
        known = {hero.guid for hero in existing}
        known.add(attacker.guid)
        found = []
        for guid, _ in sorted(enhance.items(), key=lambda row: (-row[1], row[0])):
            hero = self.heroes.get(guid)
            if hero is None or hero.guid in known or hero.faction == victim.faction:
                continue
            found.append(hero)
            known.add(guid)
        return found

    def _kill_hero_event(self, attacker, victim, assists=()):
        """``RecordKillHeroCount`` event list for the bounded branch."""
        events = []
        if attacker is None or attacker is victim:
            return events
        interval = HERO_CONSTANTS['quintuple_kill_interval'] if attacker.combo_kill_count >= 3 \
            else HERO_CONSTANTS['double_kill_interval']
        combo = attacker.cur_kill_count > 1 and attacker.last_kill_tick + interval > self.tick
        attacker.combo_kill_count = attacker.combo_kill_count + 1 if combo else 0
        add_shutdown = True
        if self.is_first_blood:
            self.is_first_blood = False
            events.append(KILL_FIRST_BLOOD)
        elif combo:
            index = min(len(HERO_COMBAT['kill_event_combat_list']), 1 + attacker.combo_kill_count, 5) - 1
            events.append(HERO_COMBAT['kill_event_combat_list'][index])
            add_shutdown = False
        else:
            events.append(KILL_NORMAL)
        if attacker.cur_kill_count > 2:
            streak = min(HERO_CONSTANTS['kill_event']['FIRST_KILL'] + attacker.cur_kill_count - 1,
                         HERO_CONSTANTS['kill_event']['SEVENTH_KILL'])
            if attacker.enter_combat_status and not attacker.enter_combat_first_kill:
                attacker.enter_combat_first_kill = True
                events.append(streak)
                add_shutdown = False
            if attacker.cur_kill_count >= 7 and (attacker.cur_kill_count - 7) % 3 == 0:
                events.append(HERO_CONSTANTS['kill_event']['SEVENTH_KILL_PER_THREE_KILL'])
        if victim.last_kill_count >= 3 and add_shutdown:
            events.append(HERO_CONSTANTS['kill_event']['END'])
        if all(hero.is_dead for hero in self.heroes.values() if hero.faction == victim.faction):
            events.append(KILL_FACTION_WIPE_OUT)
        if not assists:
            events.append(KILL_SINGLE)
        if attacker.faction not in self.faction_first_blood:
            self.faction_first_blood.append(attacker.faction)
            events.append(KILL_FACTION_FIRST_BLOOD)
        attacker.last_kill_tick = self.tick
        return events

    def _settle_hero_death(self, attacker, victim, context):
        """``KillUnit``'s hero branch after the preconditions passed."""
        cost = hero_lifecycle.cost_shangjin(victim)
        assists, recipients = self._hero_reward_recipients(attacker, victim)
        gold_kill_ratio, exp_kill_ratio, exp_assist_ratio = hero_lifecycle.share_ratios(len(recipients))
        weight = hero_lifecycle.kill_weight(len(recipients))
        gold_infos, exp_infos, rewards = {}, {}, {}
        for hero in recipients:
            share_gold = int(cost['assist_gold'] / len(recipients))
            hero.gold += share_gold
            hero.total_gold += share_gold
            share_exp = int(hero_lifecycle.kill_exp(victim.level)
                * hero_lifecycle.level_diff_exp_ratio(hero.level, victim.level) * exp_assist_ratio
                + max(victim.total_exp - hero.total_exp, 0) * weight)
            self.economy.add_unit_exp(hero, share_exp)
            gold_infos[str(hero.guid).encode()] = ((hero.gold, hero.total_gold), share_gold)
            exp_infos[str(hero.guid).encode()] = hero.exp
            rewards[str(hero.guid)] = dict(gold=share_gold, exp=share_exp)
        first_blood = hero_lifecycle.FIRST_BLOOD_GOLD if self.is_first_blood else 0
        gold = int(cost['gold'] * gold_kill_ratio) + first_blood
        # ``__HeroAddGold``: gold is applied before the EXP grant.
        attacker.gold += gold
        attacker.total_gold += gold
        ratio = hero_lifecycle.level_diff_exp_ratio(attacker.level, victim.level)
        exp = int(hero_lifecycle.kill_exp(victim.level) * ratio * exp_kill_ratio
                  + max(victim.total_exp - attacker.total_exp, 0) * weight)
        self.economy.add_unit_exp(attacker, exp)
        gold_infos[str(attacker.guid).encode()] = ((attacker.gold, attacker.total_gold), gold)
        exp_infos[str(attacker.guid).encode()] = attacker.exp
        rewards[str(attacker.guid)] = dict(gold=gold, exp=exp)
        was_chasing = victim.guid in self.attacks.chase
        self.attacks.cancel(victim.guid)
        if self.kits is not None:
            self.kits.died(victim.guid)
        lane = self.runtime.lanes.get(victim.guid) if self.runtime else None
        if lane is not None:
            if lane.movement.direction is not None or was_chasing:
                self.events.append(('NotifyStopNormalMove', notify_frame(unit_ref(victim.guid),
                    victim.x, victim.z, 1)))
            lane.movement.direction = None
            lane.movement.last_input_ms = None
        # ``unitDie`` then ``unitReleaseForDeath``.
        victim.health = 0
        victim.is_dead = True
        victim.death_tick = self.tick
        victim.last_death_tick = self.tick
        victim.last_death_position = (victim.x, victim.z)
        victim.status = STATUS_DIE
        victim.pos_snapshot.clear()
        removed = self.mapper_units.pop(victim.guid, None) is not None
        self.ai_movement.remove(victim.guid)
        # ``RecordKillHeroCount`` / ``statisticBeKilled`` / ``statisticKillUnit``.
        self.faction_die_info[victim.faction] = self.faction_die_info.get(victim.faction, 0) + 1
        self.faction_kill_info[attacker.faction] = self.faction_kill_info.get(attacker.faction, 0) + 1
        victim.last_kill_count = victim.cur_kill_count
        victim.combo_kill_count = 0
        victim.cur_kill_count = 0
        victim.death_count += 1
        victim.cur_death_count += 1
        victim.cur_shangjin_gold = 0
        victim.cur_enemy_shangjin_gold = 0
        attacker.kill_count += 1
        attacker.cur_kill_count += 1
        attacker.cur_death_count = 0
        attacker.kill_any_unit_cnt += 1
        for helper in assists:
            helper.assist_count += 1
        events = self._kill_hero_event(attacker, victim, assists)
        data = {}
        if events:
            data['event'] = events
        for guid, hero in self.heroes.items():
            data[str(guid)] = (hero.kill_count, hero.death_count, hero.assist_count)
        data['vs'] = dict(self.faction_kill_info)
        data['gold_obtain_info'] = gold_infos
        data['cur_kill_count'] = attacker.cur_kill_count
        data['victim_cur_death_count'] = victim.cur_death_count
        data['victim_left_shangjin'] = victim.left_shangjin
        self.events.append(('NotifyUIKillHeroEvent', notify_frame(
            attacker.guid, victim.guid, [hero.guid for hero in assists], data, OP_KILL_HERO)))
        is_shutdown = victim.last_kill_count >= 3
        self.events.append(('NotifyUnitDie', notify_frame(unit_ref(attacker.guid),
            unit_ref(victim.guid), False, gold_infos, exp_infos, True, False, False,
            is_shutdown, OP_DIE)))
        self._register_reborn(victim)
        self.deaths.append(dict(victim_kind='hero', attacker=attacker.guid,
            immediate_source=victim.immediate_source, victim=victim.guid,
            assists=[hero.guid for hero in assists], rewards=rewards,
            gold=gold, exp=exp, exp_ratio=ratio, kill_exp=hero_lifecycle.kill_exp(victim.level),
            first_blood=first_blood, bounty_row=cost['row_index'], bounty_kind=cost['row_kind'],
            farm_bonus=cost['farm_bonus'], left_shangjin=victim.left_shangjin,
            events=events, spell_id=context.spell_id, tick=self.tick,
            level=victim.level, reborn_ms=self.reborn.get(victim.guid),
            stopped_movement=True, mapper_removed=removed, transient_state_cleared=True))
        # ``yield 1``: the 249 for a dead hero is emitted on the next frame, exactly as
        # the source does. The server keeps the entity in the reborn registry.
        self.pending_delete.append(victim.guid)

    def _register_reborn(self, victim):
        """``_DeathRegisterReborn`` + 251 ``NotifyRegisterUnitReborn``."""
        left = hero_lifecycle.reborn_time_ms(victim.level, self.tick)
        self.reborn[victim.guid] = left
        self.events.append(('NotifyRegisterUnitReborn', notify_frame(
            unit_ref(victim.guid), left, OP_REGISTER_REBORN)))

    def reborn_phase(self, delta):
        """``UpdateFrame_UnitReborn`` for one 500 ms phase."""
        with self.lock:
            self._open()
            if self.game_over or not self.reborn:
                return []
            if type(delta) is not int or delta < 0:
                raise UnsupportedCombat('invalid reborn delta')
            self.reborn_frames += 1
            due = []
            for guid in list(self.reborn):
                self.reborn[guid] -= delta
                if self.reborn[guid] <= 0:
                    due.append(guid)
            for guid in sorted(due):
                self._reborn_unit(guid)
            return sorted(due)

    def _reborn_unit(self, guid):
        """``RebornUnit`` for the bounded faction-well respawn."""
        victim = self.heroes.get(guid)
        if victim is None:
            self.reborn.pop(guid, None)
            return
        # ``statisticOnReborn``.
        victim.be_attacked.clear()
        # ``unitInitForBorn``.
        victim.health = victim.max_health
        victim.mana = victim.max_mana
        if victim.res_type == RES_ENERGY:
            victim.resource = victim.max_res
        victim.is_dead = False
        victim.status = STATUS_NORMAL
        victim.orientation = 0.0
        x, z = hero_lifecycle.well_position(victim.faction)
        victim.x, victim.z = x, z
        victim.layer = 0
        victim.pos_snapshot.clear()
        victim.pos_snapshot.append((x, z))
        self.attacks.cancel(guid)
        lane = self.runtime.lanes.get(guid) if self.runtime else None
        if lane is not None:
            movement = lane.movement
            movement.x, movement.z = x, z
            movement.direction = movement.last_input_ms = None
            if movement.mapper is not None:
                movement.mapper.x, movement.mapper.z = x, z
                movement.mapper.reset_trace()
        self.reborn.pop(guid, None)
        # ``unitInitForMapper(pos_x, pos_z, 0.0, is_computer)`` has no project counterpart:
        # computer heroes are not registered in the mapper unit map.
        self.events.append(('NotifyUnitReborn', notify_frame(unit_ref(guid), x, z, True,
            [True, True], {'is_dead': False, 'fake_dead': False}, victim.health, OP_REBORN)))

    def combat_status_phase(self):
        for hero in self.heroes.values():
            if (not hero.is_dead and hero.enter_combat_status
                    and hero.last_make_damage_tick + 5000 < self.tick
                    and hero.last_take_damage_tick + 5000 < self.tick):
                hero.enter_combat_status = False
                hero.enter_combat_first_kill = False

    def advance(self, now, positions=(), *, delta_ms=None):
        with self.lock:
            self._open()
            if self.game_over:
                return
            if type(now) is not int or now < 0:
                raise UnsupportedCombat('invalid combat clock')
            if now <= self.tick:
                return
            delta_ms = now - self.tick if delta_ms is None else delta_ms
            if type(delta_ms) is not int or not 0 < delta_ms <= now - self.tick:
                raise UnsupportedCombat('invalid movement delta')
            self.tick = now
            for record in positions:
                hero = self.heroes.get(record['guid'])
                if hero is not None:
                    hero.x, hero.z = record['x'], record['z']
                    hero.layer = record.get('layer', hero.layer)
            for hero in self.heroes.values():
                hero.pos_snapshot.append((hero.x, hero.z))
            pending, self.pending_delete = self.pending_delete, []
            for guid in pending:
                self.events.append(('NotifyDelUnit', notify_frame(unit_ref(guid), OP_DEL)))
                self.units.pop(guid, None)
                self.wave_units.pop(guid, None)
                if self.continuous_waves and self.towers is not None:
                    self.towers.buildings.combat_attackers.pop(guid, None)
            work, self.scheduled = self.scheduled, []
            for due, event_id, context, victim, base, options in sorted(work, key=lambda row: row[0]):
                if due > now:
                    self.scheduled.append((due, event_id, context, victim, base, options))
                    continue
                try:
                    if isinstance(victim, HeroState):
                        result = self.apply_hero_damage(context, victim, base, **options)
                    else:
                        result = self.apply_direct_damage(context, victim, base, **options)
                except UnsupportedCombat as error:
                    result = dict(applied=False, reason=str(error), rejected=True)
                self.results.append(dict(event_id=event_id, **result))
            # ``UpdateFrame_Buildings`` runs before the damage flush, so a tower hit in this
            # frame is replicated by this frame's 252/253 exactly like any other damage.
            if self.waves is not None:
                if self.waves.scheduler is not None:
                    self.waves.scheduler.advance_passives(now)
                self.soldier_combat.advance_bullets(now)
                if self.towers is not None:
                    self.towers.advance_bullets(now)
                self.soldier_combat.advance_timers(now)
                if self.towers is not None:
                    self.towers.advance_timers(now)
                    self.towers.refresh_triggers(positions)
                self.wave_sight.advance(now)
                self.soldier_ai.poll_triggers(now)
                self.soldier_ai.advance(now)
                self.waves.create_queued(now)
                self.soldier_ai.flush_hate_notifications()
            if self.towers is not None:
                if self.waves is not None:
                    self.towers.update_buildings(now)
                else:
                    self.towers.update_frame(now, positions)
            if self.waves is not None:
                self.soldier_combat.advance_animations(now, delta_ms)
                self.waves.push_due(now)
            if self.kits is not None:
                self.kits.advance(now)
            self.attacks.advance(delta_ms)
            self._flush_damage()
            self.attacks.flush_fx()
            self.flush_hit_fx()
            self._drain_deaths()
            if self.waves is not None:
                self.soldier_combat.damage_contexts.clear()
            self._trim_diagnostics()

    @property
    def continuous_waves(self):
        return self.waves is not None and getattr(self.waves, 'schedule', None) == 'continuous'

    def register_event_consumer(self, consumer, cursor=None):
        with self.lock:
            cursor = self.event_base if cursor is None else cursor
            self._check_event_cursor(cursor)
            self.event_consumers.setdefault(consumer, cursor)
            return self.event_consumers[consumer]

    def unregister_event_consumer(self, consumer):
        with self.lock:
            self.event_consumers.pop(consumer, None)
            self._compact_events()

    def _check_event_cursor(self, cursor):
        if type(cursor) is not int or not self.event_base <= cursor <= self.event_base + len(self.events):
            raise UnsupportedCombat('invalid combat event cursor')

    def _compact_events(self):
        if not self.continuous_waves:
            return
        through = min(self.event_consumers.values(), default=self.event_base + len(self.events))
        count = through - self.event_base
        if count <= 0:
            return
        del self.events[:count]
        # Producers attach scope to the next local list index before appending.
        for scopes in (self.event_factions, self.event_recipients):
            retained = {index - count: value for index, value in scopes.items() if index >= count}
            scopes.clear()
            scopes.update(retained)
        self.event_base = through

    def _trim_diagnostics(self):
        if not self.continuous_waves:
            return
        targets = self.towers.targets if self.towers is not None else {}
        if self.towers is not None:
            attackers = self.towers.buildings.combat_attackers
            for guid in list(attackers):
                if self.wave_units.get(guid) is not attackers[guid]:
                    attackers.pop(guid)
        registered = set(self.heroes) | set(self.units) | set(targets)
        for unit in (*self.heroes.values(), *self.units.values(), *targets.values()):
            history = getattr(unit, 'be_attacked', None)
            if history:
                # Deleted missile casters can leave attribution after their deletion frame.
                for guid in history.keys() - registered:
                    history.pop(guid)
        for owner in (self, self.attacks, self.towers, self.soldier_ai,
                      self.soldier_combat, self.waves):
            for name in ('deaths', 'results', 'trace'):
                rows = getattr(owner, name, None)
                if isinstance(rows, list):
                    del rows[:-2048]

    def frames_since(self, cursor, faction=None, *, consumer=None):
        with self.lock:
            self._check_event_cursor(cursor)
            start, end = cursor - self.event_base, self.event_base + len(self.events)
            rows = [event for index, event in enumerate(self.events[start:], start)
                    if index not in self.event_recipients
                    and (faction is None or self.event_factions.get(index) in (None, faction))]
            self.event_consumers[('frames', faction) if consumer is None else consumer] = end
            self._compact_events()
            return end, rows

    def events_since(self, cursor, *, consumer=None):
        """Unfiltered copy for the match journal: (audience, name, frame).

        ``audience`` is ``None`` for a match-global notification, a faction
        integer for a faction-scoped one, or ``('RECIPIENT', guid)`` for a
        single-owner notification such as 92 ``NotifySpellLvState``.
        """
        with self.lock:
            self._check_event_cursor(cursor)
            start, end = cursor - self.event_base, self.event_base + len(self.events)
            rows = [
                (('RECIPIENT', self.event_recipients[index]) if index in self.event_recipients
                 else self.event_factions.get(index), name, frame)
                for index, (name, frame) in enumerate(self.events[start:], start)]
            self.event_consumers[('events',) if consumer is None else consumer] = end
            self._compact_events()
            return end, rows

    def flush_hit_fx(self):
        """``sfx_system.UpdateFrame_NotifyCreateHitFx``: one opcode-58 frame per flush.

        Source publishes the per-target dict first, then the coexistence list, and clears
        only what it sent. Each row is ``(caster_guid, target_guid, spell_id, index)``.
        Source returns before the list when the dict is empty (``sfx_system.py:52``), so
        coexistence-only rows stay buffered until a frame that also has a dict row.
        """
        if not self.hit_fx_by_target:
            return
        self.events.append(('NotifyCombineCreateFxTypeHit',
                            notify_frame(list(self.hit_fx_by_target.values()), 58)))
        self.hit_fx_by_target.clear()
        if self.hit_fx:
            self.events.append(('NotifyCombineCreateFxTypeHit', notify_frame(self.hit_fx, 58)))
            self.hit_fx = []

    def gold_rows(self):
        with self.lock:
            return [[h.guid, int(h.gold * 100), int(h.total_gold * 100),
                     int(h.cur_shangjin_gold * 100), int(h.cur_enemy_shangjin_gold * 100)]
                    for h in self.heroes.values()]

    def snapshot(self):
        with self.lock:
            heroes = []
            for hero in self.heroes.values():
                info = asdict(hero) | dict(pos_snapshot=list(hero.pos_snapshot))
                # ``take_damage_recent`` is a deque; the evidence writers serialize this
                # snapshot with ``json.dumps``, so publish it as a list like ``pos_snapshot``.
                info['take_damage_recent'] = list(hero.take_damage_recent)
                # ``KitAttrMod.mutex`` is keyed by the ``(mutex, field)`` pair, which is a
                # tuple and therefore not JSON-serializable. The evidence writers serialize
                # this snapshot with ``json.dumps``, so publish the pair as an ordered list.
                attributes = info.get('attributes')
                mods = attributes.get('mods') if isinstance(attributes, dict) else None
                for mod in mods.values() if isinstance(mods, dict) else ():
                    mutex = mod.get('mutex') if isinstance(mod, dict) else None
                    if mutex:
                        mod['mutex'] = [dict(key=list(key), values=list(values))
                                        for key, values in sorted(mutex.items())]
                if hero.spell_detail:
                    info['spell_detail'] = {sid: [*row[:3], sorted(row[3])]
                                            for sid, row in hero.spell_detail.items()}
                if isinstance(hero.active_combat_effects, (set, frozenset)):
                    info['active_combat_effects'] = sorted(hero.active_combat_effects)
                heroes.append(info)
            result = dict(target=asdict(self.target) if self.target else None,
                heroes=heroes,
                mapper_units=deepcopy(self.mapper_units), unit_guids=list(self.units),
                results=deepcopy(self.results), deaths=deepcopy(self.deaths),
                event_count=len(self.events), pending_delete=list(self.pending_delete),
                pending_deaths=len(self.death_queue), death_drain_blocked=deepcopy(self.death_drain_blocked),
                reborn=dict(self.reborn), reborn_frames=self.reborn_frames,
                is_first_blood=self.is_first_blood,
                faction_first_blood=list(self.faction_first_blood),
                faction_kill_info=dict(self.faction_kill_info),
                faction_die_info=dict(self.faction_die_info),
                attacks=self.attacks.snapshot(),
                closed=self.closed, persisted=False)
            if self.kits is not None:
                result['kit_random'] = self.kits.random.snapshot()
            return result

    def close(self):
        with self.lock:
            self.closed = True
            if self.kits is not None:
                self.kits.close()
            self.equipment.close()
            if self.waves is not None:
                self.soldier_ai.close()
                self.soldier_combat.close()
                self.wave_sight.close()
                self.waves.close()
                self.wave_units.clear()
            self.ai_movement.clear()
            if self.runtime is not None:
                self.runtime.close()
            if self.towers is not None and not self.towers.closed:
                self.towers.close()
            self.runtime = None
            if self.match_end is not None and (not self.match_end.is_gameover or self.match_end.shutdown):
                self.match_end.close()
            self.match_end = None
            self.heroes.clear()
            self.hero_identities.clear()
            self.units.clear()
            self.mapper_units.clear()
            self.contexts.clear()
            self.events.clear()
            self.event_base = 0
            self.event_consumers.clear()
            self.event_factions.clear()
            self.event_recipients.clear()
            self.attacks.close()
            self.scheduled.clear()
            self.submitted.clear()
            self.damage_batch.clear()
            self.damage_health.clear()
            self.death_queue.clear()
            self.death_drain_blocked = None
            self.pending_delete.clear()
            self.results.clear()
            self.deaths.clear()
            self.exp_soldier_pool.clear()
            self.reborn.clear()
            self.reborn_frames = 0
            self.is_first_blood = True
            self.faction_first_blood = []
            self.faction_kill_info = {1: 0, 2: 0}
            self.faction_die_info = {1: 0, 2: 0}
            self.target = None
