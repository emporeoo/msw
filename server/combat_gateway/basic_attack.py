"""One source-timed, isolated Captain America melee attack."""
from dataclasses import dataclass, field
import json
import math
from pathlib import Path

from .building_entities import unit_ref
from .hero_select import notify_frame

DATA = json.loads(Path(__file__).with_name('basic_attack_data.json').read_text())
# Level-1 reference values for the pinned template (attack speed 1.001). Phase
# 7G-2B derives the same three values per cast from the caster's authoritative
# attribute model, so a level 2 or 3 hero keeps the source timing formulas.
INTERVAL = 1000 / DATA['attack_speed']
COOLDOWN = int(INTERVAL)
RATE = DATA['animations']['attack1']['end'] / (INTERVAL + 100)


def timing(attack_speed, index=0):
    """Per-cast ``(cooldown, rate)`` from the caster's current attack speed.

    The source formulas are unchanged from phase 7F-2: ``cooldown`` is the
    truncated attack interval in milliseconds and ``rate`` is the animation
    row's end over the interval plus 100 ms.
    """
    interval = 1000 / attack_speed
    cooldown = int(interval)
    rate = DATA['animations']['attack%d' % (index + 1)]['end'] / (interval + 100)
    return cooldown, rate


def physical_damage(attacker, target):
    damage = attacker.attack_damage * DATA['power']
    damage = max(damage, 1)
    resist = max(0, target.armor)
    damage = max(int(damage * (1 - resist / (500 + resist))), 1)
    damage = int(max(damage, 0))
    if target.health < target.max_health * .2 or target.health < 0:
        damage = target.health
    return damage


@dataclass
class Cast:
    context: object
    target: object
    index: int
    started: int
    movement_tick: int
    anim_time: int = 0
    post_cast: bool = False
    fired: set = field(default_factory=set)
    hit_consumed: bool = False
    rate: float = RATE
    cooldown: int = COOLDOWN


class BasicAttack:
    def __init__(self, combat):
        self.combat = combat
        self.owners = {}
        self.world = None
        self.commands = []
        self.casts = {}
        self.repeat = {}
        self.entered = {}
        self.cooldowns = {}
        self.combo = {}
        self.movement_tick = 0
        self.results = []
        self.fx = []

    def bind_owner(self, movement):
        from .combat_damage import UnsupportedCombat
        with self.combat.lock:
            hero = self.combat.heroes.get(movement.unit_guid)
            if (hero is None or not hero.human or hero.actor_guid != movement.actor_guid
                    or self.owners.get(hero.guid, movement) is not movement):
                raise UnsupportedCombat('detached attack owner')
            self.owners[hero.guid] = movement

    def validate(self, hero, target, *, at_hit=False):
        from .combat_damage import UnsupportedCombat
        engine = self.combat
        if (engine.heroes.get(hero.guid) is not hero or not hero.human
                or engine.hero_identities[hero.guid] != (hero.unit_id, hero.actor_guid, hero.faction)
                or (hero.unit_id, hero.faction, hero.current_atk1) != (1001, 1, 100101)
                or not hero.attributes.matches(hero)
                or hero.is_dead or hero.health <= 0 or not hero.attack_enabled or hero.exclusive_owner is not None):
            raise UnsupportedCombat('unsupported attack caster')
        if (target is None or target is not engine.target or engine.units.get(target.guid) is not target
                or (target.unit_id, target.unit_type, target.sub_type, target.level,
                    target.actor_guid, target.faction, target.max_health) != (4039, 4, 42, 0, 0, 2, 1226)
                or target.is_dead or target.health <= 0 or target.guid not in engine.mapper_units):
            raise UnsupportedCombat('unsupported attack target')
        if (engine.game_over or engine.is_no_die or hero.layer or target.layer
                or hero.in_different_space or target.in_different_space):
            raise UnsupportedCombat('unsupported attack space or game state')
        if (target.model_radius != DATA['model_radius'] or target.armor != DATA['armor']
                or hero.modifiers != DATA['defaults'] or target.modifiers != DATA['defaults']
                or hero.active_combat_effects or target.active_combat_effects
                or target.shield or target.health_callbacks or target.fatal_proxy or target.before_kill_proxy
                or target.invincible or target.immune_damage or target.immune_physical
                or target.immune_health_pct):
            raise UnsupportedCombat('unsupported attack modifier or immunity')
        if not at_hit and (not target.selectable or target.no_select or not target.visible or target.in_grass
                or target.immune_attack_select or target.immune_special_attack_select or target.immune_spell_select):
            raise UnsupportedCombat('unsupported attack selection')
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in (
                hero.x, hero.z, target.x, target.z, target.health, hero.health, hero.mana, hero.resource)):
            raise UnsupportedCombat('invalid attack numeric state')
        engine._reward_state(hero, target, level_transition=True)
        self._isolation(hero, target)
        distance = max(0, math.hypot(hero.x - target.x, hero.z - target.z) - target.model_radius)
        outside = distance > 2 * DATA['distance'] if at_hit else distance >= DATA['distance']
        if outside:
            raise UnsupportedCombat('hit out of range' if at_hit else 'out of range; chase unsupported')

    def _isolation(self, hero, target):
        from .combat_damage import UnsupportedCombat
        others = [dict(guid=h.guid, faction=h.faction, x=h.x, z=h.z, is_dead=h.is_dead)
                  for h in self.combat.heroes.values()]
        others.extend(vars(unit) for unit in self.combat.units.values() if unit is not target)
        if self.world is not None:
            others.extend(self.world.units.values())
        # A conservative empty circle contains the entire supported secondary fan.
        for unit in others:
            if (unit['guid'] != target.guid and unit['faction'] != hero.faction
                    and not unit.get('is_dead', False)
                    and math.hypot(unit['x'] - hero.x, unit['z'] - hero.z) <= DATA['secondary_exclusion_radius']):
                raise UnsupportedCombat('secondary swing isolation unsupported')

    def enqueue(self, movement, kind, target=None):
        from .combat_damage import UnsupportedCombat
        with self.combat.lock:
            self.combat._open()
            if self.owners.get(movement.unit_guid) is not movement:
                raise UnsupportedCombat('detached attack owner')
            self.commands.append((movement.unit_guid, kind, target, self.combat.tick))

    def _end(self, guid, break_type):
        cast = self.casts.pop(guid, None)
        if cast is not None:
            hero = cast.context.caster
            self.combat.events.append(('NotifySpellEnd', notify_frame(unit_ref(guid),
                cast.context.cast_guid, 2, break_type, hero.orientation, 0, 84)))

    def _command(self, guid, target):
        from .combat_damage import ActionContext, UnsupportedCombat
        engine = self.combat
        hero = engine.heroes[guid]
        self.validate(hero, target)
        if guid in self.repeat:
            self.repeat[guid] = target
        if engine.tick < self.cooldowns.get(guid, 0):
            return 'cooldown'
        current = self.casts.get(guid)
        if current is not None:
            if not current.post_cast:
                return 'main_cast'
            self._end(guid, 5)
        self.repeat[guid] = target
        self.entered.setdefault(guid, engine.tick)
        last, index = self.combo.get(guid, (-3001, -1))
        index = 0 if engine.tick - last > 3000 else (index + 1) % 3
        self.combo[guid] = (engine.tick, index)
        cooldown, rate = timing(hero.attack_speed, index)
        hero.orientation = math.atan2(target.z - hero.z, target.x - hero.x)
        engine.events.append(('NotifyFacingTarget', notify_frame(unit_ref(guid),
            (int(target.x * 10), 0, int(target.z * 10)), {1: unit_ref(target.guid)}, 16)))
        movement = self.owners[guid]
        if movement.direction is not None:
            movement.direction = None
            engine.events.append(('NotifyStopNormalMove', notify_frame(unit_ref(guid), hero.x, hero.z, 1)))
        cast_guid = engine.guids.allocate()
        context = ActionContext(hero, 100101, 1, True, False,
                                'organic physical melee animation event', cast_guid, 'hit')
        cast = Cast(context, target, index, engine.tick, self.movement_tick,
                    rate=rate, cooldown=cooldown)
        self.casts[guid] = cast
        self.cooldowns[guid] = engine.tick + cooldown
        engine.events.append(('NotifySpellStart', notify_frame(unit_ref(guid), cast_guid, 100101, 0,
            int(hero.health * 100), int(hero.mana * 100), int(hero.resource * 100),
            {1: True, 5: target.guid}, hero.orientation, 85)))
        param = {4: int(rate * 100)}
        if index:
            param[1] = ('attack%d' % (index + 1)).encode()
        engine.events.append(('NotifyPlaySpellImpl', notify_frame(unit_ref(guid), cast_guid, 100101,
                                                               cooldown, param, 183)))
        self.results.append(dict(event='start', caster=guid, target=target.guid, cast_guid=cast_guid,
            tick=engine.tick, movement_tick=self.movement_tick, index=index, rate=rate,
            cooldown=cooldown, health=target.health))
        return 'started'

    def advance(self, delta_ms):
        from .combat_damage import UnsupportedCombat
        engine = self.combat
        self.movement_tick += delta_ms
        work, self.commands = self.commands, []
        for guid, kind, target, accepted in work:
            if guid not in self.owners:
                continue
            if kind == 'stop':
                self.repeat.pop(guid, None)
                self.entered.pop(guid, None)
                continue
            if kind == 'move':
                entered = self.entered.get(guid)
                if entered is not None and not (accepted and accepted < entered + 170):
                    self.repeat.pop(guid, None)
                    self.entered.pop(guid, None)
                cast = self.casts.get(guid)
                if cast is not None and cast.post_cast:
                    self._end(guid, 1)
                continue
            try:
                result = self._command(guid, target)
            except UnsupportedCombat as error:
                result = str(error)
            self.results.append(dict(event='command', caster=guid, tick=engine.tick, result=result))
        for guid, target in list(self.repeat.items()):
            if guid not in self.owners or target.is_dead or target.health <= 0:
                self.repeat.pop(guid, None)
                self.entered.pop(guid, None)
                continue
            if engine.tick >= self.cooldowns.get(guid, 0):
                try:
                    self._command(guid, target)
                except UnsupportedCombat as error:
                    self.repeat.pop(guid, None)
                    self.entered.pop(guid, None)
                    self.results.append(dict(event='repeat_rejected', caster=guid, reason=str(error), tick=engine.tick))
        for guid, cast in list(self.casts.items()):
            if cast.context.caster.is_dead:
                self._end(guid, 4)
                self.repeat.pop(guid, None)
                continue
            previous = cast.anim_time
            delta = self.movement_tick - cast.movement_tick
            cast.movement_tick = self.movement_tick
            cast.anim_time = int(previous + delta * cast.rate)
            if previous == cast.anim_time:
                cast.anim_time += 1
            row = DATA['animations']['attack%d' % (cast.index + 1)]
            for event in ('hit', 'break', 'end'):
                if event in cast.fired or not previous < row[event] <= cast.anim_time:
                    continue
                cast.fired.add(event)
                if event == 'hit':
                    try:
                        result = engine.apply_physical_damage(cast)
                    except UnsupportedCombat as error:
                        result = dict(applied=False, rejected=True, reason=str(error))
                    else:
                        index = cast.index if cast.index < DATA['hit_fx_count'] else 0
                        self.fx.append((guid, cast.target.guid, 100101, index))
                        sight_guid = engine.guids.allocate()
                        engine.event_factions[len(engine.events)] = cast.target.faction
                        engine.events.append(('NotifyVisionBlown', notify_frame(unit_ref(guid),
                            cast.target.faction, sight_guid, 2000, 238)))
                    result.setdefault('cast_guid', cast.context.cast_guid)
                    self.results.append(dict(event='hit', caster=guid, target=cast.target.guid,
                        anim_time=cast.anim_time,
                        previous_anim_time=previous, movement_tick=self.movement_tick,
                        frame_tick=engine.tick, **result))
                elif event == 'break':
                    cast.post_cast = True
                else:
                    self._end(guid, 0)

    def flush_fx(self):
        if self.fx:
            self.combat.events.append(('NotifyCombineCreateFxTypeHit', notify_frame(self.fx, 58)))
            self.fx = []

    def update_movement(self, movement, delta_ms, now_ms, wall_ms):
        with self.combat.lock:
            if movement.unit_guid not in self.casts:
                return movement.update(delta_ms, now_ms, wall_ms)
            direction = movement.direction
            movement.direction = None
            frame = movement.update(delta_ms, now_ms, wall_ms)
            movement.direction = direction if (movement.last_input_ms is not None
                and now_ms - movement.last_input_ms <= 2000) else None
            return frame

    def left_cooldown(self, guid):
        """Remaining atk1 cooldown in milliseconds, or 0 when none is pending."""
        deadline = self.cooldowns.get(guid, 0)
        left = deadline - self.combat.tick
        return left if left > 0 else 0

    def rescale_cooldown(self, guid, left):
        """Source ``_ModUnitAttr_AtkSpeed`` rescale of a pending atk1 cooldown."""
        if guid in self.cooldowns:
            self.cooldowns[guid] = self.combat.tick + left

    def disconnect(self, guid):
        with self.combat.lock:
            self._end(guid, 4)
            self.owners.pop(guid, None)
            self.repeat.pop(guid, None)
            self.entered.pop(guid, None)
            self.cooldowns.pop(guid, None)
            self.combo.pop(guid, None)
            self.commands = [command for command in self.commands if command[0] != guid]

    def snapshot(self):
        return dict(casts={guid: dict(cast_guid=cast.context.cast_guid, target=cast.target.guid,
            anim_time=cast.anim_time, post_cast=cast.post_cast) for guid, cast in self.casts.items()},
            repeat={guid: target.guid for guid, target in self.repeat.items()},
            results=list(self.results), pending_commands=len(self.commands), movement_tick=self.movement_tick)

    def close(self):
        self.commands.clear()
        self.casts.clear()
        self.repeat.clear()
        self.entered.clear()
        self.owners.clear()
        self.cooldowns.clear()
        self.combo.clear()
        self.results.clear()
        self.fx.clear()
        self.world = None
