"""Source soldier node functions with INFERRED distance-polled trigger edges."""
from collections import deque
from dataclasses import dataclass, field
import math

from .hero_select import notify_frame
from .soldier_combat import DATA, attack_distance


def priority(target):
    return DATA['priorities'].get(str(getattr(target, 'sub_type', 0)),
        DATA['priorities'].get(str(target.unit_type), 99999))


def closest_point(x, z, a, b):
    dx, dz = b['x'] - a['x'], b['z'] - a['z']
    square = dx * dx + dz * dz
    if square < 1:
        return a['x'], a['z']
    ratio = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / square))
    return a['x'] + ratio * dx, a['z'] + ratio * dz


@dataclass
class State:
    unit: object
    waypoints: list
    enemies: dict = field(default_factory=dict)
    attack_enemies: dict = field(default_factory=dict)
    target: object = None
    hate: object = None
    hate_started: int | None = None
    hate_notified: int | None = None
    last_tick: int = 0
    last_leash: int = 0
    attack_polled: int = -100
    close_point: tuple | None = None
    end_lock_home: int | None = None
    enabled: bool = True


class SoldierAI:
    def __init__(self, combat, attacks, data=None):
        self.combat = combat
        self.attacks = attacks
        attacks.ai = self
        self.states = {}
        self.active = deque()
        self.hate_notifications = {}
        self.results = []

    def register(self, unit, waypoints):
        if self.combat.wave_units.get(unit.guid) is not unit or len(waypoints) < 2:
            raise ValueError('unsupported soldier AI registration')
        self.attacks.register(unit)
        self.states[unit.guid] = State(unit, [dict(p) for p in waypoints])
        self.active.append(unit.guid)
        self.tick(unit.guid, self.combat.tick)

    def valid(self, owner, target):
        return (target is not None and not target.is_dead and target.health > 0
            and target.faction in (1, 2) and target.faction != owner.faction
            and target.layer == owner.layer
            and not getattr(target, 'on_the_wall', False)
            and not getattr(target, 'invincible', False)
            and not getattr(target, 'immune_damage', False)
            and getattr(target, 'selectable', True) and not getattr(target, 'no_select', False)
            and not getattr(target, 'immune_attack_select', False)
            and bool(getattr(target, 'in_different_space', False)) == bool(owner.in_different_space)
            and self.combat.wave_visible(owner.faction, target))

    def _targets(self):
        yield from self.combat.heroes.values()
        yield from self.combat.wave_units.values()
        towers = self.combat.towers
        if towers is not None:
            for guid in towers.buildings.units:
                target = towers.target(guid)
                if target is not None:
                    yield target

    def activate(self, state, value):
        state.enabled = value
        if value:
            if state.unit.guid not in self.active:
                self.active.append(state.unit.guid)
        else:
            if state.unit.guid in self.active:
                self.active.remove(state.unit.guid)
            self.attacks.stop(state.unit.guid)
            self.combat.ai_movement.move_path(state.unit.guid, state.waypoints)

    def _hate_valid(self, state, now):
        return self.valid(state.unit, state.hate) and (
            state.hate_started is None or now - state.hate_started < 2000)

    def _locked(self, state, target, now):
        return (target.unit_type == 4 or target.unit_type == 6 and (
            target.sub_type != 61 or state.end_lock_home is None or state.end_lock_home > now))

    def _sight_enter(self, state, target, now):
        if self._hate_valid(state, now):
            return
        current = state.target
        if self.valid(state.unit, current) and current.guid in state.enemies:
            if current.guid in state.attack_enemies or self._locked(state, current, now):
                return
            if priority(target) >= priority(current):
                return
        if not any(self.valid(state.unit, t) for t in state.attack_enemies.values()):
            state.target = target

    def _attack_enter(self, state, target, now):
        if self._hate_valid(state, now):
            return
        if len(state.attack_enemies) == 1:
            if self.valid(state.unit, target):
                state.target = target
                self.tick(state.unit.guid, now)
            return
        current = state.target
        if self.valid(state.unit, current):
            if current.guid in state.attack_enemies and self._locked(state, current, now):
                return
            # SoldierPriorityPk applies whether or not the current target is in range.
            if priority(target) >= priority(current):
                return
        self.tick(state.unit.guid, now)

    def poll_triggers(self, now):
        if self.combat.game_over or self.combat.closed:
            return
        targets = list(self._targets())
        for state in list(self.states.values()):
            unit = state.unit
            if unit.is_dead:
                continue
            # Native trigger radii/tick edges remain INFERRED until an oracle calibrates them.
            hostile = [t for t in targets if t.guid != unit.guid and t.faction in (1, 2)
                and t.faction != unit.faction and not t.is_dead and t.health > 0 and t.layer == unit.layer]
            sight = {t.guid: t for t in hostile if math.hypot(t.x - unit.x, t.z - unit.z)
                - (t.model_radius if t.unit_type == 6 else 0) <= 55}
            old = state.enemies
            state.enemies = sight
            for guid, target in sight.items():
                if guid not in old:
                    self._sight_enter(state, target, now)
            if sight.keys() != old.keys():
                self.activate(state, True)
            if now - state.attack_polled < 100:
                continue
            state.attack_polled = now
            old_attack = state.attack_enemies
            attack = {t.guid: t for t in hostile if math.hypot(t.x - unit.x, t.z - unit.z)
                - (t.model_radius if t.unit_type == 6 else 0) <= attack_distance(unit)}
            state.attack_enemies = attack
            for guid, target in attack.items():
                if guid not in old_attack:
                    self._attack_enter(state, target, now)

    def select_nearest(self, state, now):
        owner, current = state.unit, state.target
        if not self.valid(owner, current):
            current = state.target = None
        if current is not None and current.guid in state.attack_enemies:
            if len(state.attack_enemies) == 1 or self._locked(state, current, now):
                return current
        if state.attack_enemies and self._select(state, state.attack_enemies):
            return state.target
        if current is not None and current.guid in state.enemies:
            return current
        if not state.enemies:
            state.target = None
            return None
        # A failed sight-set selection keeps the blackboard target, as the source does.
        return state.target if self._select(state, state.enemies) else None

    def _select(self, state, candidates):
        owner, current = state.unit, state.target
        valid = [t for t in candidates.values() if self.valid(owner, t)]
        if not valid:
            return False
        selected = min(valid, key=lambda t: (priority(t), (t.x - owner.x) ** 2 + (t.z - owner.z) ** 2))
        # The source preserves a current target on an equal-priority tie.
        if current is None or current.guid not in candidates or priority(selected) < priority(current):
            state.target = selected
        return True

    def _lane_points(self, state):
        unit, points = state.unit, state.waypoints
        projected = [closest_point(unit.x, unit.z, a, b) for a, b in zip(points, points[1:])]
        distances = [(unit.x - x) ** 2 + (unit.z - z) ** 2 for x, z in projected]
        totals = []
        for index, ((x, z), distance) in enumerate(zip(projected, distances)):
            end = points[index + 1]
            remaining = (x - end['x']) ** 2 + (z - end['z']) ** 2
            remaining += sum((a['x'] - b['x']) ** 2 + (a['z'] - b['z']) ** 2
                             for a, b in zip(points[index + 1:], points[index + 2:]))
            totals.append(distance + remaining)
        return min(distances), projected[min(range(len(totals)), key=totals.__getitem__)]

    def _return_to_lane(self, state, now):
        unit = state.unit
        if state.close_point is None:
            target = state.target
            if not self.valid(unit, target) or target.unit_type == 6 or now - state.last_leash < 1500:
                return False
            state.last_leash = now
            distance, point = self._lane_points(state)
            if distance < 60 ** 2:
                return False
            state.close_point = point
            state.target = state.hate = state.hate_started = None
            self.attacks.stop(unit.guid)
            self.combat.ai_movement.stop(unit.guid)
        x, z = state.close_point
        distance, _ = self._lane_points(state)
        grid = self.combat.ai_movement._grid(unit)
        if ((unit.x - x) ** 2 + (unit.z - z) ** 2 <= 225
                or distance < 225 and grid is not None and grid.line_clear((unit.x, unit.z), (x, z))):
            state.close_point = None
            return True
        self.combat.ai_movement.move_to(unit.guid, x, z, distance=10)
        return True

    def tick(self, guid, now):
        state = self.states.get(guid)
        if state is None or state.unit.is_dead or self.combat.game_over or self.combat.closed:
            return
        state.last_tick = now
        unit = state.unit
        if self._return_to_lane(state, now):
            return
        # SoldierCanCastSpell -> (SoldierHasHateTarget | SoldierSelectNearestTarget) -> SoldierAttackTarget
        if (state.enemies and self.attacks.ready(unit, now)
                and (self._hate_valid(state, now) or self.select_nearest(state, now) is not None)
                and self._attack_target(state, now)):
            return
        # MoveWayPoints/SoldierSleep keep the blackboard target; only selection clears it.
        if not any(self.valid(unit, enemy) for enemy in state.enemies.values()):
            self.attacks.stop(guid)
            if self.combat.ai_movement.move_path(guid, state.waypoints):
                self.activate(state, False)

    def _on_has_hate(self, state, now):
        """``OnSoldierHasHateTarget``: start/notify once, keep an unexpired invalid hate."""
        if state.hate_started is None or now - state.hate_started < 2000:
            hate = state.hate
            if state.hate_started is None:
                state.hate_started = now
                if hate.unit_type == 1 and state.hate_notified != hate.guid:
                    self.hate_notifications.setdefault(hate.guid, []).append(state.unit.guid)
                    state.hate_notified = hate.guid
            return hate if self.valid(state.unit, hate) else None
        state.hate = state.hate_started = None
        return None

    def _attack_target(self, state, now):
        unit = state.unit
        guid = unit.guid
        if not getattr(unit, 'attack_enabled', True):
            self.attacks.stop(guid)
            return True
        target = state.target
        hate = self._on_has_hate(state, now) if state.hate is not None else None
        if hate is not None:
            target = hate
        elif not self.valid(unit, target):
            self.attacks.stop(guid)
            return False
        if target.guid not in state.attack_enemies:
            self.attacks.stop(guid)
            if target.unit_type == 6 and target.model_radius > 0:
                distance = math.hypot(target.x - unit.x, target.z - unit.z)
                ratio = max(0, distance - target.model_radius) / distance if distance else 0
                self.combat.ai_movement.move_to(guid, unit.x + (target.x - unit.x) * ratio,
                                              unit.z + (target.z - unit.z) * ratio, distance=0)
            else:
                self.combat.ai_movement.set_target(guid, target.guid, distance=0)
            return True
        if getattr(target, 'sub_type', 0) == 61:
            if state.end_lock_home is None:
                state.end_lock_home = now + 2000
        else:
            state.end_lock_home = None
        self.attacks.cast(unit, target, now)
        return True

    def advance(self, now):
        if self.combat.game_over or self.combat.closed:
            return
        count = max(1, len(self.active) // 5)
        for _ in range(count):
            if not self.active:
                break
            guid = self.active.popleft()
            state = self.states.get(guid)
            if state is None or state.unit.is_dead:
                continue
            if now - state.last_tick > 300:
                self.tick(guid, now)
            if state.enabled and guid not in self.active:
                self.active.append(guid)

    def on_damage(self, attacker, victim, now):
        victim_state = self.states.get(victim.guid)
        if victim_state is not None:
            self.activate(victim_state, True)
        if victim.unit_type != 1 or attacker.unit_type not in (1, 4) or attacker.is_dead:
            return
        for state in self.states.values():
            if (state.unit.is_dead or victim.faction != state.unit.faction
                    or attacker.faction == state.unit.faction or attacker.guid not in state.enemies):
                continue
            hate = state.hate
            expired = state.hate_started is not None and now - state.hate_started >= 2000
            if (hate is None or hate.is_dead or expired
                    or attacker.unit_type == 1 and hate.unit_type != 1):
                if hate is not attacker:
                    state.hate_started = None
                state.hate = attacker

    def flush_hate_notifications(self):
        for target, soldiers in self.hate_notifications.items():
            self.combat.event_recipients[len(self.combat.events)] = target
            self.combat.events.append(('NotifySetSoldierHateTarget', notify_frame(soldiers, 296)))
        self.hate_notifications.clear()

    def remove(self, guid):
        self.states.pop(guid, None)
        if guid in self.active:
            self.active.remove(guid)
        self.attacks.remove(guid)
        for state in self.states.values():
            state.enemies.pop(guid, None)
            state.attack_enemies.pop(guid, None)
            if state.target is not None and state.target.guid == guid:
                state.target = None
            if state.hate is not None and state.hate.guid == guid:
                state.hate = state.hate_started = None

    def close(self):
        for guid in list(self.states):
            self.remove(guid)
        self.active.clear()
        self.hate_notifications.clear()
