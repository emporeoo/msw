"""Bounded source reconstruction: direct damage and one bare soldier death."""
from copy import deepcopy
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from threading import RLock

from .building_entities import unit_ref
from .hero_select import notify_frame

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
    gold: int = 300
    total_gold: int = 300
    exp: int = 0
    total_exp: int = 0
    cur_shangjin_gold: int = 0
    cur_enemy_shangjin_gold: int = 0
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


@dataclass(frozen=True)
class ActionContext:
    caster: HeroState
    spell_id: int
    spell_type: int
    is_normal_attack: bool
    is_passive: bool
    origin: str = 'controlled direct action; source spell metadata only'


class CombatDamage:
    def __init__(self, heroes, human_guids, guids):
        from .static_world import DATA as STARTUP
        self.lock = RLock()
        self.guids = guids
        self.heroes = {}
        for hero in heroes:
            base = STARTUP['unit_templates'][str(hero['unit_id'])]['base']
            state = HeroState(**{k: hero[k] for k in ('guid', 'unit_id', 'actor_guid', 'faction', 'x', 'z')},
                human=hero['guid'] in human_guids, level=base['0'], exp=base['1'],
                gold=base['4'], total_gold=base['5'])
            self.heroes[state.guid] = state
        self.hero_identities = {h.guid: (h.unit_id, h.actor_guid, h.faction) for h in self.heroes.values()}
        self.target = None
        self.units = {}
        self.mapper_units = {}
        self.contexts = {}
        self.events = []
        self.scheduled = []
        self.submitted = set()
        self.damage_batch = []
        self.death_queue = []
        self.pending_delete = []
        self.results = []
        self.deaths = []
        self.tick = 0
        self.closed = False
        self.game_over = False
        self.is_no_die = False
        self.exp_soldier_pool = {1: 0, 2: 0}
        self.settlement_salary = True

    def _open(self):
        if self.closed:
            raise UnsupportedCombat('combat state is closed')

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

    def _reward_state(self, attacker, victim):
        if (not self.settlement_salary or victim.fake_dead or victim.reward_proxy
                or any(h.reward_proxy or h.support_equipment or h.chengjie_penalty
                       or h.level != 1 for h in self.heroes.values())
                or victim.level != 0 or any(self.exp_soldier_pool.values())):
            raise UnsupportedCombat('unsupported reward state')
        recipients = {attacker.guid}
        for hero in self.heroes.values():
            if (hero.faction == attacker.faction and not hero.is_dead
                    and math.hypot(hero.x - victim.x, hero.z - victim.z) <= DATA['reward_distance']):
                recipients.add(hero.guid)
        if recipients != {attacker.guid}:
            raise UnsupportedCombat('multi-recipient soldier reward is unsupported')
        if attacker.exp < 0 or attacker.exp + DATA['exp'] >= DATA['level_up_exp']:
            raise UnsupportedCombat('hero level transition is unsupported')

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
                args = (7, reduction, False, False, False, True)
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
        for attacker, victim, context in queue:
            if self.game_over or victim.is_dead or victim.health > 0 or self.units.get(victim.guid) is not victim:
                continue
            self._reward_state(attacker, victim)
            attacker.gold += DATA['gold']
            attacker.total_gold += DATA['gold']
            attacker.cur_shangjin_gold += DATA['gold']
            for hero in self.heroes.values():
                if hero.faction != attacker.faction:
                    hero.cur_enemy_shangjin_gold += DATA['gold']
            attacker.exp += DATA['exp']
            attacker.total_exp += DATA['exp']
            self.events.append(('NotifyUnitExp', notify_frame(unit_ref(attacker.guid), attacker.exp,
                                                           attacker.total_exp, 258)))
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
                gold=DATA['gold'], exp=DATA['exp'], spell_id=context.spell_id, tick=self.tick,
                stopped_movement=True, mapper_removed=removed, transient_state_cleared=True))
            self.events.append(('NotifyUnitDie', notify_frame(unit_ref(attacker.guid), unit_ref(victim.guid),
                False, gold, exp, True, False, False, False, 248)))
            self.pending_delete.append(victim.guid)

    def advance(self, now, positions=()):
        with self.lock:
            self._open()
            if type(now) is not int or now < 0:
                raise UnsupportedCombat('invalid combat clock')
            if now <= self.tick:
                return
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
            self._flush_damage()
            self._drain_deaths()

    def frames_since(self, cursor):
        with self.lock:
            if type(cursor) is not int or not 0 <= cursor <= len(self.events):
                raise UnsupportedCombat('invalid combat event cursor')
            return len(self.events), list(self.events[cursor:])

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
                closed=self.closed, persisted=False)

    def close(self):
        with self.lock:
            self.closed = True
            self.heroes.clear()
            self.hero_identities.clear()
            self.units.clear()
            self.mapper_units.clear()
            self.contexts.clear()
            self.events.clear()
            self.scheduled.clear()
            self.submitted.clear()
            self.damage_batch.clear()
            self.death_queue.clear()
            self.pending_delete.clear()
            self.results.clear()
            self.deaths.clear()
            self.exp_soldier_pool.clear()
            self.target = None
