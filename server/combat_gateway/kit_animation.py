"""Source animation event clocks for represented kit heroes; no geometry execution."""
from dataclasses import dataclass, field
import logging
import math


def unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


@dataclass
class AnimEvent:
    index: int
    trigger_time: int
    par: object
    callback: object = None
    args: object = None

    def release(self):
        self.callback = self.args = self.par = None


@dataclass
class AnimControl:
    name: str | None = None
    time: float = 0
    length: int = 0
    rate: float = 1
    scale: float = 1
    real_time: int = 0
    range_start: int | None = None
    range_end: int | None = None
    last_stop: int = 0
    callback: object = None
    events: dict = field(default_factory=dict)
    ordered: dict = field(default_factory=dict)

    def release_events(self):
        for events in self.events.values():
            for event in events:
                event.release()
        self.events.clear()
        self.ordered.clear()

    def update_time(self, delta, now):
        actual = self.rate * self.scale
        if self.real_time:
            delta = now - self.real_time
            self.real_time = now
        if not self.range_start or not self.range_end:
            self.time += delta * actual
        elif self.time > self.range_end or self.time + delta < self.range_start:
            self.time += delta * self.scale
        else:
            before = self.range_start - self.time
            if delta > before > 0:
                self.time = self.range_start
                delta -= before
            elapsed = delta * actual
            remaining = self.range_end - self.time
            if elapsed > remaining > 0:
                self.time += (elapsed - remaining) / actual
                elapsed = remaining
            self.time += elapsed

    def stop(self):
        initial = 0 if self.time >= self.length else self.time
        self.last_stop = self.time
        self.name, self.length, self.time, self.rate, self.real_time = None, 0, 0, 1, 0
        callback, self.callback = self.callback, None
        if callable(callback):
            callback(initial)
        self.release_events()


class KitAnimations:
    def __init__(self, core):
        self.core = core
        self.controls = {}
        self.active = set()
        self.pending = set()
        self.last_tick = core.combat.tick

    def _key(self, hero, spell):
        from .kit_core import E
        from .kit_damage import KitDamage
        KitDamage(self.core)._hero(hero)
        KitDamage._spell_owner(hero, spell)
        if hero.guid not in self.core.heroes or hero.unit_id != 1001:
            unsupported('animation data is not bound for this kit hero')
        mode = spell.parallel_type
        if mode in (E['EParallelType']['NONE'], E['EParallelType']['SWITCH']):
            return hero.guid, 0
        if mode == E['EParallelType']['NORMAL']:
            return hero.guid, 1
        return None

    def control(self, hero, spell):
        key = self._key(hero, spell)
        return self.controls.setdefault(key, AnimControl()) if key is not None else None

    def play(self, hero, spell, name, initial=0, rate=1, callback=None, release=True):
        from .kit_core import DATA
        if not number(initial) or initial < 0 or not number(rate) or rate < 0:
            unsupported('invalid animation time or rate')
        row = DATA['animations'].get(name)
        if row is None or row['len'] <= 0:
            return False
        key = self._key(hero, spell)
        if key is None:
            return False
        if not any(control.name is not None for control in self.controls.values()):
            self.last_tick = self.core.combat.tick
        control = self.controls.setdefault(key, AnimControl())
        if release:
            control.release_events()
        control.name, control.length, control.time, control.rate = name, row['len'], initial, rate
        control.range_start = control.range_end = None
        control.real_time, control.callback = self.core.combat.tick, callback
        self.pending.add(hero.guid)
        return True

    def register(self, hero, spell, name, event_name, callback, args=None):
        from .kit_core import DATA
        control = self.control(hero, spell)
        if control is None:
            return False
        key = name, event_name
        events = control.events.get(key)
        if not events:
            rows = [row for row in DATA['animations'].get(name, {}).get('events', ())
                    if row[1] == event_name]
            if not rows:
                return False
            events = [AnimEvent(row[0], row[2], row[3]) for row in rows]
            control.events[key] = events
            control.ordered.setdefault(name, []).extend(events)
            control.ordered[name].sort(key=lambda event: event.trigger_time)
        for event in events:
            event.callback, event.args = callback, args
        return True

    def passed(self, hero, spell, name):
        control = self.control(hero, spell)
        return control.time if control is not None and control.name == name else None

    def register_action(self, hero, spell, name, event_name, callback, args=()):
        if not callable(callback) or not isinstance(args, tuple):
            unsupported('invalid animation action callback')
        return self.register(hero, spell, name, event_name,
                             lambda _par, data: self.core.coroutines.call(data[0], *data[1]),
                             (callback, args))

    def unregister(self, hero, spell, name, event_name):
        from .kit_core import DATA
        if not any(row[1] == event_name for row in DATA['animations'].get(name, {}).get('events', ())):
            return False
        control = self.control(hero, spell)
        if control is not None:
            events = control.events.pop((name, event_name), ())
            ordered = control.ordered.get(name, [])
            control.ordered[name] = [event for event in ordered if event not in events]
        return True

    @staticmethod
    def event_time(name, event_name):
        from .kit_core import DATA
        events = [row for row in DATA['animations'].get(name, {}).get('events', ()) if row[1] == event_name]
        return events[0][2] if events else 0

    def set_rate(self, hero, spell, rate, start=None, end=None):
        if not number(rate) or rate < 0:
            unsupported('invalid animation rate')
        if (start is None) != (end is None) or start is not None and (
                not number(start) or not number(end) or start < 0 or end < start):
            unsupported('invalid animation rate range')
        control = self.control(hero, spell)
        if control is not None:
            control.rate = rate
            if start is not None:
                control.range_start, control.range_end = start, end

    def set_scale(self, hero, spell, scale):
        if not number(scale) or scale < 0:
            unsupported('invalid animation rate scale')
        control = self.control(hero, spell)
        if control is not None:
            control.scale = scale

    def stop(self, hero, spell, name=None):
        control = self.control(hero, spell)
        if control is not None and (name is None or control.name == name):
            control.stop()

    def advance(self, now):
        from .combat_damage import UnsupportedCombat
        if not number(now) or now < self.last_tick and any(
                control.name is not None for control in self.controls.values()):
            unsupported('animation clock moved backwards')
        delta, self.last_tick = now - self.last_tick, now
        self.active.update(self.pending)
        self.pending.clear()
        for guid in sorted(self.active):
            hero = self.core.combat.heroes.get(guid)
            if hero is None or hero.is_dead:
                self.active.discard(guid)
                continue
            if self.core.combat.game_over:
                break
            for channel in (0, 1):
                control = self.controls.get((guid, channel))
                if control is None or control.name is None:
                    continue
                previous = control.time
                control.update_time(delta, now)
                control.time = int(control.time)
                if previous == control.time:
                    control.time += 1
                for event in control.ordered.get(control.name, ()):
                    if self.core.combat.game_over or event.trigger_time > control.time:
                        break
                    if previous < event.trigger_time <= control.time and event.callback is not None:
                        try:
                            event.callback(event.par, event.args)
                        except UnsupportedCombat:
                            raise
                        except Exception:
                            logging.getLogger(__name__).exception('animation event callback failed: %s', event.index)
                if control.time >= control.length:
                    control.stop()
            if guid not in self.pending and not any(
                    self.controls[(guid, channel)].name for channel in (0, 1)
                    if (guid, channel) in self.controls):
                self.active.discard(guid)

    def close(self):
        for control in self.controls.values():
            control.release_events()
            control.callback = None
        self.controls.clear()
        self.active.clear()
        self.pending.clear()
