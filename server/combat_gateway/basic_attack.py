"""Match-owned Captain America melee commands and animation hits."""
from dataclasses import dataclass, field
import json
import math
from pathlib import Path

from .building_entities import unit_ref
from .collision import f32, native_sincos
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
    if target.unit_type == 4 and (target.health < target.max_health * .2 or target.health < 0):
        damage = target.health
    return damage


def secondary_geometry(hero, target):
    dx, dz = f32(f32(target.x) - f32(hero.x)), f32(f32(target.z) - f32(hero.z))
    radius = f32(target.model_radius)
    reach = f32(DATA['distance'] + radius)
    radial = f32(f32(dx * dx) + f32(dz * dz)) <= f32(reach * reach)
    angle = f32(math.atan2(dz, dx))
    if angle < 0:
        angle = f32(angle + 2 * math.pi)
    difference = f32(f32(hero.orientation) - angle)
    while difference <= f32(-math.pi):
        difference = f32(difference + f32(2 * math.pi))
    while difference > f32(math.pi):
        difference = f32(difference - f32(2 * math.pi))
    if radial and abs(difference) <= f32(math.pi / 2):
        return 'fan'
    cosine, sine = native_sincos(hero.orientation)
    center_x = f32(hero.x - f32(cosine * 5))
    center_z = f32(hero.z - f32(sine * 5))
    rx, rz = f32(f32(target.x) - center_x), f32(f32(target.z) - center_z)
    forward = f32(f32(rx * cosine) + f32(rz * sine))
    side = f32(f32(-rx * sine) + f32(rz * cosine))
    if abs(forward) <= f32(5 + radius) and abs(side) <= f32(7.5 + radius):
        return 'extension'
    return None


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
        self.chase = {}
        self.chase_started = {}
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

    def validate(self, hero, target, *, at_hit=False, check_range=True):
        from .combat_damage import UnsupportedCombat
        engine = self.combat
        if (engine.heroes.get(hero.guid) is not hero or not hero.human
                or engine.hero_identities[hero.guid] != (hero.unit_id, hero.actor_guid, hero.faction)
                or (hero.unit_id, hero.current_atk1) != (1001, 100101)
                or not hero.attributes.matches(hero)
                or hero.is_dead or hero.health <= 0 or not hero.attack_enabled or hero.exclusive_owner is not None):
            raise UnsupportedCombat('unsupported attack caster')
        if getattr(target, 'tower_target', False):
            # Phase 7I-1: a building victim; the tower module owns its eligibility.
            return engine.towers.validate_hero_attack(
                hero, target, at_hit=at_hit, check_range=check_range,
                reach=DATA['distance'], defaults=DATA['defaults'])
        from .combat_damage import HeroState
        hero_target = isinstance(target, HeroState)
        wave_target = target is not None and engine.wave_units.get(target.guid) is target
        if wave_target:
            if (target.faction == hero.faction or target.is_dead or target.health <= 0
                    or target.guid not in engine.mapper_units
                    or not engine.wave_visible(hero.faction, target)):
                raise UnsupportedCombat('unsupported wave attack target')
        if hero_target:
            from .combat_damage import HERO_COMBAT
            if (engine.heroes.get(target.guid) is not target
                    or engine.hero_identities[target.guid] != (target.unit_id, target.actor_guid, target.faction)
                    or target.faction == hero.faction or target is hero
                    or target.is_dead or target.health <= 0 or not target.attributes.matches(target)
                    or target.model_radius != HERO_COMBAT['heroes'].get(str(target.unit_id), {}).get('model_radius')):
                raise UnsupportedCombat('unsupported hero attack target')
        elif not wave_target and (target is None or target is not engine.target or engine.units.get(target.guid) is not target
                or (target.unit_id, target.unit_type, target.sub_type, target.level,
                    target.actor_guid, target.faction, target.max_health) != (4039, 4, 42, 0, 0, 2, 1226)
                or target.is_dead or target.health <= 0 or target.guid not in engine.mapper_units):
            raise UnsupportedCombat('unsupported attack target')
        if (engine.game_over or engine.is_no_die or hero.layer or target.layer
                or hero.in_different_space or target.in_different_space):
            raise UnsupportedCombat('unsupported attack space or game state')
        scaled_wave = wave_target and engine.waves.scheduler is not None
        expected_radius = engine.waves.data['units'][str(target.unit_id)]['model_radius'] if scaled_wave else DATA['model_radius']
        expected_armor = engine.waves.data['units'][str(target.unit_id)]['levels'][target.level]['attrs']['phy_armor'] if scaled_wave else DATA['armor']
        if ((not hero_target and (target.model_radius != expected_radius or target.armor != expected_armor))
                or hero.modifiers != DATA['defaults'] or target.modifiers != DATA['defaults']
                or (hero.active_combat_effects or target.active_combat_effects) and
                    (engine.kits is None or not all(engine.kits.effects.damage_supported(unit)
                                                    for unit in (hero, target)))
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
        if hero_target:
            engine._hero_death_state(hero, target)
        elif not wave_target:
            engine._reward_state(hero, target, level_transition=True)
        distance = max(0, math.hypot(hero.x - target.x, hero.z - target.z) - target.model_radius)
        if hero_target and not at_hit:
            outside = (distance > DATA['distance'] + 5 or not any(
                math.hypot(hero.x - x, hero.z - z) < DATA['distance'] + target.model_radius
                for x, z in target.pos_snapshot))
        else:
            outside = distance > 2 * DATA['distance'] if at_hit else distance >= DATA['distance']
        if outside and check_range:
            raise UnsupportedCombat('hit out of range' if at_hit else 'out of range; chase unsupported')
        return not outside

    def reach(self):
        """The source melee start distance (``basic_attack_data.json`` ``distance``)."""
        return DATA['distance']

    def secondary_targets(self, cast):
        """Source sector plus rear rectangle, using ARM64 model-radius bounds."""
        hero = cast.context.caster
        others = list(self.combat.heroes.values()) + list(self.combat.units.values())
        selected = []
        for unit in others:
            if unit is cast.target or unit.faction == hero.faction or unit.is_dead or unit.health <= 0:
                continue
            region = secondary_geometry(hero, unit)
            if region is None:
                continue
            # The native aggregate sorts by distance from its query centre: the caster
            # for the fan, the rear rectangle's centre for the extension.
            x, z = hero.x, hero.z
            if region == 'extension':
                cosine, sine = native_sincos(hero.orientation)
                x, z = hero.x - cosine * 5, hero.z - sine * 5
            distance = math.hypot(unit.x - x, unit.z - z)
            if (unit.layer != hero.layer or unit.in_different_space != hero.in_different_space
                    or not unit.selectable or unit.no_select or unit.immune_attack_select):
                continue
            self.validate(hero, unit, check_range=False)
            selected.append((0 if region == 'fan' else 1, distance, unit.guid, unit))
        return [unit for _, _, _, unit in sorted(selected)]

    def enqueue(self, movement, kind, target=None):
        from .combat_damage import UnsupportedCombat
        with self.combat.lock:
            self.combat._open()
            if self.owners.get(movement.unit_guid) is not movement:
                raise UnsupportedCombat('detached attack owner')
            if self.combat.heroes[movement.unit_guid].is_dead:
                return False
            self.commands.append((movement.unit_guid, kind, target, self.combat.tick))
            return True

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
        from .combat_damage import HeroState
        # Phase 7I-1: ``MoveToUnit`` chases a building victim exactly like a hero victim.
        chaseable = (isinstance(target, HeroState) or getattr(target, 'tower_target', False)
                     or target is not None and engine.wave_units.get(target.guid) is target)
        in_range = self.validate(hero, target, check_range=not chaseable)
        if chaseable and (not in_range or guid in self.chase):
            goal = DATA['distance'] * .7 + target.model_radius
            if not in_range or math.hypot(hero.x - target.x, hero.z - target.z) > goal:
                if guid not in self.chase:
                    # ``MoveToUnit`` replaces the rocker and starts a 200 ms rocker cooldown.
                    self.chase_started[guid] = engine.tick
                    self.owners[guid].direction = None
                self.repeat[guid] = self.chase[guid] = target
                return 'chasing'
            self.chase.pop(guid, None)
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
                self.chase.pop(guid, None)
                self.entered.pop(guid, None)
                continue
            if kind in ('move', 'release') and guid in self.chase:
                # ``moveSetRockerO``: after the cooldown a rocker press or release breaks
                # the chase; during it the rocker input is ignored.
                if accepted >= self.chase_started[guid] + 200:
                    self.chase.pop(guid, None)
                    self.repeat.pop(guid, None)
                    self.entered.pop(guid, None)
                else:
                    self.owners[guid].direction = None
            if kind == 'release':
                continue
            if kind == 'move':
                entered = self.entered.get(guid)
                if entered is not None and not (accepted and accepted < entered + 170):
                    self.repeat.pop(guid, None)
                    self.chase.pop(guid, None)
                    self.entered.pop(guid, None)
                cast = self.casts.get(guid)
                if cast is not None and cast.post_cast:
                    self._end(guid, 1)
                continue
            kits = engine.kits
            if kits is not None and kits.active(guid):
                # 7K-1A ``_CheckSpellBreakSpell``: a different spell breaks a channel;
                # otherwise the attack command is dropped while the kit spell runs.
                if not kits.heroes[guid].in_channel:
                    self.results.append(dict(event='command', caster=guid, tick=engine.tick,
                                             result='kit_spell_busy'))
                    continue
                kits.break_channel(guid, 6)
            try:
                result = self._command(guid, target)
            except UnsupportedCombat as error:
                result = str(error)
            self.results.append(dict(event='command', caster=guid, tick=engine.tick, result=result))
        for guid, target in list(self.repeat.items()):
            if (guid not in self.owners or target.is_dead or target.health <= 0
                    or engine.heroes[guid].is_dead):
                self.repeat.pop(guid, None)
                self.chase.pop(guid, None)
                self.entered.pop(guid, None)
                continue
            if engine.kits is not None and engine.kits.active(guid):
                continue  # INFERRED: no auto-attack recast while a kit spell runs (7K-1A)
            if engine.tick >= self.cooldowns.get(guid, 0):
                try:
                    self._command(guid, target)
                except UnsupportedCombat as error:
                    self.repeat.pop(guid, None)
                    self.chase.pop(guid, None)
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
                        for victim in result.get('victims', [dict(victim=cast.target.guid)]):
                            self.fx.append((guid, victim['victim'], 100101, index))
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
            hero = self.combat.heroes[movement.unit_guid]
            if hero.is_dead or self.combat.game_over:
                movement.direction = None
            target = self.chase.get(movement.unit_guid)
            if (target is not None and not hero.is_dead and not self.combat.game_over
                    and movement.unit_guid not in self.casts):
                from .combat_damage import UnsupportedCombat
                try:
                    self.validate(hero, target, check_range=False)
                except UnsupportedCombat:
                    self.chase.pop(movement.unit_guid, None)
                    self.repeat.pop(movement.unit_guid, None)
                else:
                    dx, dz = target.x - movement.x, target.z - movement.z
                    left = max(0, math.hypot(dx, dz) - (DATA['distance'] * .7 + target.model_radius))
                    # A rocker received since the last frame is kept for the queued command.
                    saved_direction = movement.direction
                    saved_tick, saved_speed = movement.last_input_ms, movement.speed
                    movement.direction = math.atan2(dz, dx) if left else None
                    movement.last_input_ms = now_ms
                    movement.speed = min(saved_speed, left * 1000 / delta_ms)
                    saved_mapper_speed = movement.mapper.speed if movement.mapper is not None else None
                    if movement.mapper is not None:
                        movement.mapper.speed = movement.speed
                    try:
                        frame = movement.update(delta_ms, now_ms, wall_ms)
                    finally:
                        movement.last_input_ms, movement.speed = saved_tick, saved_speed
                        if movement.mapper is not None:
                            movement.mapper.speed = saved_mapper_speed
                        movement.direction = saved_direction
                    return frame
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

    def cancel(self, guid):
        self._end(guid, 4)
        self.repeat.pop(guid, None)
        self.chase.pop(guid, None)
        self.entered.pop(guid, None)
        self.commands = [command for command in self.commands if command[0] != guid]

    def disconnect(self, guid):
        with self.combat.lock:
            self.cancel(guid)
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
            chase={guid: target.guid for guid, target in self.chase.items()},
            results=list(self.results), pending_commands=len(self.commands), movement_tick=self.movement_tick)

    def close(self):
        self.commands.clear()
        self.casts.clear()
        self.repeat.clear()
        self.chase.clear()
        self.chase_started.clear()
        self.entered.clear()
        self.owners.clear()
        self.cooldowns.clear()
        self.combo.clear()
        self.results.clear()
        self.fx.clear()
        self.world = None
