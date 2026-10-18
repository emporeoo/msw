"""Bounded source reconstruction: direct damage and one bare soldier death."""
from copy import deepcopy
from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
from threading import RLock

from .building_entities import unit_ref
from .hero_attributes import HeroAttributes
from .hero_select import notify_frame
from .match_economy import DATA as ECONOMY
from .match_economy import MatchEconomy

DATA = json.loads(Path(__file__).with_name('damage_data.json').read_text())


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
    fake_level: int = 0
    lock_exp: bool = False
    attributes: object = None
    spell_point: int = 0
    spell_lv_dict: dict = field(default_factory=dict)
    spell_up_lv: dict = field(default_factory=dict)
    spell_need_upgrade: list = field(default_factory=list)
    modifiers: dict = field(default_factory=dict)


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
    active_combat_effects: bool = False
    modifiers: dict = field(default_factory=dict)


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
    def __init__(self, heroes, human_guids, guids):
        from .basic_attack import BasicAttack, DATA as ATTACK
        from .static_world import DATA as STARTUP
        self.lock = RLock()
        self.guids = guids
        self.heroes = {}
        codes = ECONOMY['constants']['attr_codes']
        for hero in heroes:
            template = STARTUP['unit_templates'][str(hero['unit_id'])]
            base = template['base']
            row = ECONOMY['heroes'].get(str(hero['unit_id']))
            if row is None:
                raise UnsupportedCombat('no source attribute model for hero %s' % hero['unit_id'])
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
                state.modifiers = dict(ATTACK['defaults'])
            self.heroes[state.guid] = state
        self.hero_identities = {h.guid: (h.unit_id, h.actor_guid, h.faction) for h in self.heroes.values()}
        self.economy = MatchEconomy(self)
        for hero in self.heroes.values():
            self.economy.init_spells(hero, ECONOMY['heroes'][str(hero.unit_id)])
        self.target = None
        self.units = {}
        self.mapper_units = {}
        self.contexts = {}
        self.events = []
        self.event_factions = {}
        self.event_recipients = {}
        self.scheduled = []
        self.submitted = set()
        self.damage_batch = []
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
        self.attacks = BasicAttack(self)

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
            amount = physical_damage(cast.context.caster, cast.target)
            return self._apply_health(cast.context, cast.target, amount, 1, True, True)

    def _apply_health(self, context, victim, base, damage_type, hit_flash, make_death):
        attacker = context.caster
        reduction = base
        if victim.immune_health_pct and victim.health - base < victim.max_health * victim.immune_health_pct:
            reduction = max(victim.health - victim.max_health * victim.immune_health_pct, 0)
        if not make_death and reduction >= victim.health:
            reduction = victim.health - 1
        before = victim.health
        real_reduce = 0
        if reduction > 0:
            victim.health = before - reduction
            real_reduce = max(0, max(before, 0) - max(victim.health, 0))
            args = (damage_type, reduction, False, hit_flash, False, True)
            if victim.health == 0:
                self.events.append(('NotifyDamage', notify_frame(unit_ref(attacker.guid),
                    unit_ref(victim.guid), 0, *args, 253)))
            else:
                self.damage_batch.append((attacker.guid, victim.guid, 0, *args))
        attacker.damage_made += real_reduce
        victim.last_damage_spell = context.spell_id
        victim.immediate_source = attacker.guid
        victim.exclusive_owner = attacker.guid
        if victim.health <= 0:
            self.death_queue.append((attacker, victim, context))
        result = dict(applied=reduction > 0, health_before=before, health=victim.health,
                      requested=base, reduction=reduction, real_reduce=real_reduce,
                      spell_id=context.spell_id, tick=self.tick)
        if context.cast_guid is not None:
            result.update(cast_guid=context.cast_guid, hit_event=context.hit_event,
                          origin=context.origin, damage_type=damage_type)
        return result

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
            health = [(self.target.guid, int(self.target.health))]
            self.events.append(('NotifyDamageList', notify_frame(self.damage_batch, health, 252)))
            self.damage_batch = []

    def _drain_deaths(self):
        queue, self.death_queue = self.death_queue, []
        for index, (attacker, victim, context) in enumerate(queue):
            if self.game_over or victim.is_dead or victim.health > 0 or self.units.get(victim.guid) is not victim:
                continue
            try:
                if (self.heroes.get(attacker.guid) is not attacker
                        or self.hero_identities.get(attacker.guid) != (
                            attacker.unit_id, attacker.actor_guid, attacker.faction)):
                    raise UnsupportedCombat('death attacker identity changed')
                self._reward_state(attacker, victim, level_transition=True)
            except UnsupportedCombat as error:
                self.death_queue = queue[index:]
                if self.death_drain_blocked is None or self.death_drain_blocked['reason'] != str(error):
                    self.death_drain_blocked = dict(victim=victim.guid, reason=str(error), tick=self.tick,
                                                   rejected=True, retained=True)
                return
            self.death_drain_blocked = None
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
            self.deaths.append(dict(attacker=attacker.guid, immediate_source=victim.immediate_source,
                exclusive_owner=victim.exclusive_owner, victim=victim.guid, assists=[],
                gold=DATA['gold'], exp=granted, exp_ratio=ratio, exp_pool_bonus=pool_bonus,
                spell_id=context.spell_id, tick=self.tick,
                stopped_movement=True, mapper_removed=removed, transient_state_cleared=True))
            self.events.append(('NotifyUnitDie', notify_frame(unit_ref(attacker.guid), unit_ref(victim.guid),
                False, gold, exp, True, False, False, False, 248)))
            self.pending_delete.append(victim.guid)
        self.death_drain_blocked = None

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
            pending, self.pending_delete = self.pending_delete, []
            for guid in pending:
                self.events.append(('NotifyDelUnit', notify_frame(unit_ref(guid), 249)))
                self.units.pop(guid, None)
            work, self.scheduled = self.scheduled, []
            for due, event_id, context, victim, base, options in sorted(work, key=lambda row: row[0]):
                if due > now:
                    self.scheduled.append((due, event_id, context, victim, base, options))
                    continue
                try:
                    result = self.apply_direct_damage(context, victim, base, **options)
                except UnsupportedCombat as error:
                    result = dict(applied=False, reason=str(error), rejected=True)
                self.results.append(dict(event_id=event_id, **result))
            self.attacks.advance(delta_ms)
            self._flush_damage()
            self.attacks.flush_fx()
            self._drain_deaths()

    def frames_since(self, cursor, faction=None):
        with self.lock:
            if type(cursor) is not int or not 0 <= cursor <= len(self.events):
                raise UnsupportedCombat('invalid combat event cursor')
            return len(self.events), [event for index, event in enumerate(self.events[cursor:], cursor)
                                     if index not in self.event_recipients
                                     and (faction is None or self.event_factions.get(index) in (None, faction))]

    def events_since(self, cursor):
        """Unfiltered copy for the match journal: (audience, name, frame).

        ``audience`` is ``None`` for a match-global notification, a faction
        integer for a faction-scoped one, or ``('RECIPIENT', guid)`` for a
        single-owner notification such as 92 ``NotifySpellLvState``.
        """
        with self.lock:
            if type(cursor) is not int or not 0 <= cursor <= len(self.events):
                raise UnsupportedCombat('invalid combat event cursor')
            return len(self.events), [
                (('RECIPIENT', self.event_recipients[index]) if index in self.event_recipients
                 else self.event_factions.get(index), name, frame)
                for index, (name, frame) in enumerate(self.events[cursor:], cursor)]

    def gold_rows(self):
        with self.lock:
            return [[h.guid, int(h.gold * 100), int(h.total_gold * 100),
                     int(h.cur_shangjin_gold * 100), int(h.cur_enemy_shangjin_gold * 100)]
                    for h in self.heroes.values()]

    def snapshot(self):
        with self.lock:
            return dict(target=asdict(self.target) if self.target else None,
                heroes=[asdict(h) for h in self.heroes.values()],
                mapper_units=deepcopy(self.mapper_units), unit_guids=list(self.units),
                results=deepcopy(self.results), deaths=deepcopy(self.deaths),
                event_count=len(self.events), pending_delete=list(self.pending_delete),
                pending_deaths=len(self.death_queue), death_drain_blocked=deepcopy(self.death_drain_blocked),
                attacks=self.attacks.snapshot(),
                closed=self.closed, persisted=False)

    def close(self):
        with self.lock:
            self.closed = True
            if self.runtime is not None:
                self.runtime.close()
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
            self.event_factions.clear()
            self.event_recipients.clear()
            self.attacks.close()
            self.scheduled.clear()
            self.submitted.clear()
            self.damage_batch.clear()
            self.death_queue.clear()
            self.death_drain_blocked = None
            self.pending_delete.clear()
            self.results.clear()
            self.deaths.clear()
            self.exp_soldier_pool.clear()
            self.target = None
