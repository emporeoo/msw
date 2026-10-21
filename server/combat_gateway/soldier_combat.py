"""Source soldier attack loops and core-only reconstructed missile flight."""
from dataclasses import dataclass
import json
import math
from pathlib import Path

from .building_entities import unit_ref
from .hero_select import notify_frame

DATA = json.loads(Path(__file__).with_name('wave_data.json').read_text(encoding='utf-8'))
CONTINUOUS = json.loads(Path(__file__).with_name('wave_schedule_data.json').read_text(encoding='utf-8'))


def timing(attack_speed):
    interval = 1000.0 / min(float(attack_speed), 6.0)
    # CalcSpellAnimRate leaves a slower-than-animation attack at its default rate.
    rate = 1000.0 / (interval + 100.0) if 1000.0 >= interval else 1.0
    return int(interval), rate, interval


def attack_distance(unit):
    return CONTINUOUS['spells'][str(unit.atk_spell)]['distance']


def damage_amount(attacker, target):
    index = 2 if target.unit_type == 1 else 1 if target.unit_type == 6 else 0
    row = CONTINUOUS['spells'][str(attacker.atk_spell)]['damage'][index]
    return row['base'] + sum(bonus['power'] * attacker.attack_damage for bonus in row['self_bonus'])


def animation(unit):
    row = CONTINUOUS['units'][str(unit.unit_id)]
    return {event[1]: event[2] for event in CONTINUOUS['anims'][str(row['model_id'])]['attack1']['events']}


@dataclass
class Cast:
    unit: object
    target: object
    started: int
    rate: float
    event_time: int
    ranged: bool
    anim_time: int = 0
    consumed: bool = False


@dataclass
class Missile:
    guid: int
    unit: object
    target: object
    due: float


class SoldierCombat:
    def __init__(self, combat, data=None):
        self.combat = combat
        self.units = {}
        self.casts = {}
        self.cooldowns = {}
        self.timers = {}
        self.loops = {}
        self.loop_counts = {}
        self.magic_guids = {}
        self.missiles = []
        self.damage_contexts = {}
        self._resolving = None
        self.results = []
        self.ai = None

    def register(self, unit):
        if (unit.guid not in self.combat.wave_units or self.combat.wave_units[unit.guid] is not unit
                or str(unit.unit_id) not in CONTINUOUS['units']
                or unit.sub_type not in (41, 42, 43, 44) or unit.faction not in (1, 2)
                or unit.atk_spell != CONTINUOUS['units'][str(unit.unit_id)]['atk1']
                or not math.isfinite(unit.attack_speed) or unit.attack_speed <= 0):
            raise ValueError('unsupported wave soldier attack')
        self.units[unit.guid] = unit

    def ready(self, unit, now):
        return (self.units.get(unit.guid) is unit and not unit.is_dead and unit.health > 0
                and not self.combat.game_over and not self.combat.closed
                and now >= self.cooldowns.get(unit.guid, 0)
                and (unit.guid not in self.casts or self.casts[unit.guid].anim_time >= animation(unit)['break']))

    def _next_magic_guid(self, unit):
        base = -(unit.guid % 10000) * 1000
        previous = self.magic_guids.get(unit.guid, 0)
        value = base if not previous or previous >= base + 990 else previous + 10
        self.magic_guids[unit.guid] = value
        return value

    def cast(self, unit, target, now):
        if not self.ready(unit, now) or target is None:
            return False
        registered = (self.combat.wave_units.get(target.guid) is target
            or self.combat.heroes.get(target.guid) is target
            or self.combat.towers is not None and self.combat.towers.targets.get(target.guid) is target)
        if not registered or any(type(value) not in (int, float) or not math.isfinite(value)
                for value in (unit.x, unit.z, unit.health, target.x, target.z, target.health)):
            return False
        if target.is_dead or target.health <= 0:
            return False
        if target.faction == unit.faction or target.layer != unit.layer:
            return False
        cooldown, rate, interval = timing(unit.attack_speed)
        self.combat.ai_movement.stop(unit.guid)
        if self.loops.get(unit.guid) != target.guid or self.loop_counts.get(unit.guid, 0) == 0:
            magic = self._next_magic_guid(unit)
            self.combat.events.append(('NotifySoldierCastSpell', notify_frame(
                unit_ref(unit.guid), unit_ref(target.guid), int(interval * 100), int(rate * 100), magic, 127)))
            self.loops[unit.guid] = target.guid
            self.loop_counts[unit.guid] = 5
        self.loop_counts[unit.guid] -= 1
        ranged = bool(CONTINUOUS['spells'][str(unit.atk_spell)].get('missile'))
        self.casts[unit.guid] = Cast(unit, target, now, rate, animation(unit)['missile' if ranged else 'hit'], ranged)
        self.cooldowns[unit.guid] = now + cooldown
        self.timers[unit.guid] = now + cooldown
        self.results.append(dict(event='cast', guid=unit.guid, target=target.guid, tick=now,
                                 cooldown=cooldown, rate=rate))
        return True

    def stop(self, guid):
        if guid in self.loops:
            self.loops.pop(guid)
            self.combat.events.append(('NotifySoldierStopCastSpell', notify_frame(guid, 128)))
        self.casts.pop(guid, None)
        self.timers.pop(guid, None)

    def advance_timers(self, now):
        if self.combat.game_over or self.combat.closed:
            return
        for guid, due in list(self.timers.items()):
            if now >= due:
                self.timers.pop(guid, None)
                if self.ai is not None and guid in self.units:
                    self.ai.tick(guid, now)

    def advance_animations(self, now, delta_ms=None):
        if self.combat.game_over or self.combat.closed:
            return
        for guid, cast in list(self.casts.items()):
            # A dead party ends the animation without a 128; only AI nodes abandon a loop.
            if cast.unit.is_dead or cast.unit.health <= 0 or cast.target.is_dead:
                self.casts.pop(guid, None)
                continue
            previous = cast.anim_time
            elapsed = delta_ms if delta_ms is not None else now - cast.started
            cast.anim_time = int(previous + elapsed * cast.rate) if delta_ms is not None else int(elapsed * cast.rate)
            if previous == cast.anim_time:
                cast.anim_time += 1
            if not cast.consumed and previous < cast.event_time <= cast.anim_time:
                cast.consumed = True
                if cast.ranged:
                    magic = self.magic_guids[guid]
                    self.magic_guids[guid] += 1
                    # 7I-1 straight-line flight reconstruction; native timing is UNKNOWN.
                    speed = CONTINUOUS['spells'][str(cast.unit.atk_spell)]['missile'][0]['speed']
                    flight = math.hypot(cast.target.x - cast.unit.x, cast.target.z - cast.unit.z) / speed * 1000
                    self.missiles.append(Missile(magic, cast.unit, cast.target, now + flight))
                    self.results.append(dict(event='missile', guid=guid, target=cast.target.guid,
                                             tick=now, bullet=magic, due=now + flight))
                else:
                    distance = max(0, math.hypot(cast.target.x - cast.unit.x,
                        cast.target.z - cast.unit.z) - cast.target.model_radius)
                    if distance <= 1.5 * attack_distance(cast.unit):
                        self._damage(cast.unit, cast.target, now)
            if cast.anim_time >= 1000:
                self.casts.pop(guid, None)

    def _damage(self, unit, target, now, missile=None):
        options = {} if missile is None else dict(missile=missile)
        result = self.combat.wave_damage(unit, target, damage_amount(unit, target), unit.atk_spell, **options)
        self.results.append(dict(event='hit', guid=unit.guid, target=target.guid, tick=now,
                                 result=result))

    def advance_bullets(self, now):
        if self.combat.game_over or self.combat.closed:
            return
        for missile in list(self.missiles):
            if missile.target.is_dead or missile.target.health <= 0:
                self.missiles.remove(missile)
            elif now >= missile.due:
                self._resolving = missile
                try:
                    self._damage(missile.unit, missile.target, now, missile=missile)
                finally:
                    self._resolving = None
                self.missiles.remove(missile)

    def authorizes_missile(self, missile, attacker, victim):
        return (isinstance(missile, Missile) and self._resolving is missile
                and any(active is missile for active in self.missiles)
                and missile.unit is attacker and missile.target is victim)

    def authorize_context(self, context, missile):
        if not self.authorizes_missile(missile, context.caster, missile.target):
            raise ValueError('unregistered launched missile')
        self.damage_contexts[id(context)] = (context, missile.unit, missile.target)

    def authorizes_context(self, context, attacker, victim):
        row = self.damage_contexts.get(id(context))
        return row is not None and row[0] is context and row[1] is attacker and row[2] is victim

    def trusted_caster(self, guid):
        missile = self._resolving
        if missile is not None and missile.unit.guid == guid:
            return missile.unit
        return None

    def remove(self, guid):
        # KillUnit/_DeathRemove send no NotifySoldierStopCastSpell for the dying soldier.
        self.loops.pop(guid, None)
        self.casts.pop(guid, None)
        self.timers.pop(guid, None)
        self.units.pop(guid, None)
        self.cooldowns.pop(guid, None)
        self.loop_counts.pop(guid, None)
        self.magic_guids.pop(guid, None)
        # Launched core bullets outlive the caster; dead targets cannot receive them.
        self.missiles[:] = [m for m in self.missiles if guid != m.target.guid]
        # Attackers keep their loop and SoldierTriggerTick timer; their next tree tick
        # retargets (127) or abandons the loop (128) through the source nodes.
        for caster, cast in list(self.casts.items()):
            if cast.target.guid == guid:
                self.casts.pop(caster)

    def close(self):
        for guid in list(self.units):
            self.remove(guid)
        self.missiles.clear()
        self.damage_contexts.clear()
        self._resolving = None
