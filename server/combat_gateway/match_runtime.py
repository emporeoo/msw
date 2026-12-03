"""One authoritative match clock, owner lanes and an ordered match journal.

Phase 7G-2A: the match, not a connected session, owns the simulation. There is
exactly one :class:`MatchRuntime` per match. Any eligible session poll (or the
gateway's pending-OVER poll) may *drive* it by supplying wall time, but only the
runtime advances frames, and every due frame runs exactly once.

The runtime reuses ``CombatDamage.lock`` (an ``RLock``) as its simulation lock,
so there is no second competing simulation lock. It owns:

* the only :class:`FrameLoop` for the match, on the accepted 15 Hz integer grid;
* the per-frame phase order and the 500/1000 ms accumulators;
* one *lane* per bound human unit, keyed by unit GUID;
* an ordered journal of ``(frame_index, scope, name, frame)``.

Sessions hold a reference to the runtime and their own journal cursor. They do
not simulate, and they only send after the runtime returns, outside every
simulation and paired lock.
"""
from dataclasses import dataclass
from threading import RLock

import msgpack

from .frame_loop import FrameLoop
from .hero_select import notify_frame

ALL = ('ALL',)


def FACTION(faction):
    return ('FACTION', faction)


def RECIPIENT(unit_guid):
    return ('RECIPIENT', unit_guid)


def _scope(audience):
    """Map a subsystem audience to a journal scope.

    ``None`` is match-global, an integer is a faction, and the two-tuple form is
    a single-owner notification (for example 92 ``NotifySpellLvState``).
    """
    if audience is None:
        return ALL
    if isinstance(audience, tuple):
        return RECIPIENT(audience[1])
    return FACTION(audience)


@dataclass
class Lane:
    """One bound human unit's per-frame state, owned by the match runtime."""
    unit_guid: int
    actor_guid: int
    faction: int
    movement: object
    intro_layers: object = None
    fountain: object = None
    wall_origin: int = 0
    assets: object = None


class MatchRuntime:
    """The single authoritative simulation clock for one match."""

    # Reserved phase slots. 7G-2A reserved them; 7H-1 runs the source reborn countdown
    # in 500_1. 500_2 still runs no hero combat-status work.
    PHASE_MS = 500
    SYNC_MS = 1000
    # Source phase start thresholds: a phase only accumulates from total >= start.
    PHASE_START = dict(phase_500_1=100, phase_500_2=200, phase_500_3=300)

    def __init__(self, combat, origin_ms, *, lifecycle=None, gold_rows=(), multi_tick_times=1, waves_enabled=False, wave_schedule='first'):
        if type(origin_ms) is not int or origin_ms < 0:
            raise ValueError('match runtime requires an integer gameplay origin')
        self.combat = combat
        if waves_enabled:
            if combat is None:
                raise ValueError('waves require a combat owner')
            combat.enable_waves(schedule=wave_schedule)
        elif wave_schedule != 'first':
            raise ValueError('continuous schedule requires waves')
        self.lifecycle = lifecycle
        self.lock = combat.lock if combat is not None else RLock()
        self.start_ms = origin_ms
        self.loop = FrameLoop(origin_ms)
        self.multi_tick_times = multi_tick_times
        self.initial_gold = [list(row) for row in gold_rows]
        self.lanes = {}
        self.fanned_layers = set()
        self.journal = []
        self.journal_base = 0
        self.journal_consumers = {}
        # Human units whose lane has registered (or departed) at least once.
        self.bound_humans = set()
        self.lifecycle_cursor = 0
        self.combat_cursor = 0
        self.match_end_cursor = 0
        self.current_tick = 0
        self.total_tick = 0
        self.over_tick = None
        self.last_seen_ms = None
        self.phase_500_1 = 0
        self.phase_500_2 = 0
        self.phase_500_3 = 0
        self.phase_1000 = 0
        self.phase_counts = dict(p500_1=0, p500_2=0, p500_3=0, p1000=0)
        self.sync_sent = 0
        self.frames_advanced = 0
        self.lag_ms = 0
        self.closed = False
        if combat is not None:
            combat.register_event_consumer(self, 0)

    # -- ownership ---------------------------------------------------------

    def register_lane(self, movement, faction, *, intro_layers=None, fountain=None,
                      wall_origin=0, assets=None):
        with self.lock:
            if self.closed:
                raise ValueError('match runtime is closed')
            existing = self.lanes.get(movement.unit_guid)
            if existing is not None and existing.movement is not movement:
                raise ValueError('unit lane is already bound to another movement owner')
            lane = Lane(movement.unit_guid, movement.actor_guid, faction, movement,
                        intro_layers, fountain, wall_origin, assets)
            kits = self.combat.kits if self.combat is not None else None
            if kits is not None and movement.unit_guid in kits.heroes:
                kits.speed.bind_lane(lane)
            self.lanes[movement.unit_guid] = lane
            self.journal_consumers.setdefault(('lane', movement.unit_guid), self.journal_base)
            self.bound_humans.add(movement.unit_guid)
            return lane

    def unregister_lane(self, unit_guid):
        with self.lock:
            removed = self.lanes.pop(unit_guid, None) is not None
            self.journal_consumers.pop(('lane', unit_guid), None)
            self.bound_humans.add(unit_guid)
            self._compact_journal()
            return removed

    # -- clock -------------------------------------------------------------

    def advance_to(self, now_ms):
        """Advance the match to ``now_ms``. Returns the number of replayed frames.

        A stale ``now_ms`` (at or before the last one seen) is a harmless no-op:
        two driver threads can read the clock in one order and take the lock in
        the other. A time before the match origin is still an error.
        """
        with self.lock:
            if self.closed:
                return 0
            if type(now_ms) is not int or now_ms < self.start_ms:
                raise ValueError('invalid monotonic frame time')
            if self.last_seen_ms is not None and now_ms <= self.last_seen_ms:
                return 0
            self.last_seen_ms = now_ms
            deltas = self.loop.advance(now_ms)
            before = self.loop.total_tick - sum(deltas)
            lag = before - self.current_tick
            if lag > 0:
                self._lump(lag, before)
            for delta in deltas:
                self._frame(delta)
            # Match-end output is drained once per advance, after the frames, so
            # the accepted intra-update order (frame output, then 236/237/230) holds.
            end = self.match_end
            if end is not None:
                if end.is_gameover:
                    self._copy_subsystems()
                self._copy_match_end()
            return len(deltas)

    def _lump(self, lag, tick):
        """Collapse older backlog into one lag lump (scoping §7).

        The lump advances the match clock, the match-end deadline and every phase
        accumulator by the full lumped milliseconds. Movement, animation and
        attack timing still consume only replayed frames, as today.
        """
        self.current_tick = tick
        if self.over_tick is None:
            self.total_tick = tick
        self.lag_ms += lag
        self._accumulate(lag)
        end = self.match_end
        if end is not None:
            end.advance(tick)
            if end.is_gameover:
                self._freeze(end.over_tick)

    def _frame(self, delta):
        self.frames_advanced += 1
        self.current_tick += delta
        end = self.match_end
        if end is not None:
            end.advance(self.current_tick)
            if end.is_gameover:
                # OVER freezes normal gameplay; only queued output still drains.
                self._freeze(end.over_tick)
                return
        self.total_tick += delta
        self._accumulate(delta)
        self._ai_movement(delta)
        self._lanes(delta)
        self._lifecycle(delta)
        if end is not None and end.is_gameover:
            self._freeze(end.over_tick)
            return
        self._phases()

    def _freeze(self, over_tick):
        self.over_tick = over_tick
        self.total_tick = over_tick

    @property
    def match_end(self):
        return self.combat.match_end if self.combat is not None else None

    # -- phases ------------------------------------------------------------

    def _ai_movement(self, delta):
        if self.combat is None:
            return
        mover = self.combat.ai_movement
        if mover.movers:
            self._copy_combat()
        for faction, records in mover.step(delta):
            self._append(FACTION(faction), 'NotifyAIMovement', notify_frame(records, 6))

    def _lanes(self, delta):
        if not self.lanes or self.combat is None:
            return
        changes = {}
        for guid in sorted(self.lanes):
            lane = self.lanes[guid]
            if lane.intro_layers is not None:
                changes[guid] = lane.intro_layers.advance(self.total_tick)
        count = max((len(values) for values in changes.values()), default=0)
        for index in range(count):
            entries = []
            for guid in sorted(changes):
                values = changes[guid]
                if index >= len(values):
                    continue
                lane = self.lanes[guid]
                layer = values[index]
                previous = (lane.movement.x, lane.movement.z)
                if lane.movement.mapper is not None and lane.assets is not None:
                    lane.movement.mapper.set_grid(lane.assets.grid(lane.faction, layer))
                    lane.movement.x, lane.movement.z = (lane.movement.mapper.x,
                                                        lane.movement.mapper.z)
                entries.append((guid, layer, previous))
            if entries:
                self._layer_frames(entries)
        frame_ms = self.start_ms + self.total_tick
        for guid in sorted(self.lanes):
            lane = self.lanes[guid]
            frame = self.combat.attacks.update_movement(
                lane.movement, delta, frame_ms, lane.wall_origin + self.total_tick)
            if frame is not None:
                self._append(RECIPIENT(guid), 'NotifyPosToAllList', frame)
            if lane.fountain is not None:
                kits = self.combat.kits
                frames = (kits.speed.update_fountain(lane, self.total_tick)
                          if kits is not None and guid in kits.heroes
                          else lane.fountain.update(lane.movement, self.total_tick))
                for name, frame in frames:
                    if (name == 'NotifyQuanshuiStatus' and self.combat.towers is not None
                            and self.combat.towers.structures is not None):
                        continue
                    self._append(RECIPIENT(guid), name, frame)

    def _layer_frames(self, entries):
        """Emit one intro-layer fan-out in unit-GUID order (source NotifyAll shape).

        A bound human lane is ``RECIPIENT``-scoped: its own session notifies it,
        exactly as today. Computer units are match-global. A human unit whose
        session is gone has no lane and is deliberately not fanned out, which
        preserves the carried N1 gap rather than silently repairing it here.

        Each lane's own frame carries that lane's layer. Computer tiles are
        match-global, so each layer fans out once per match: a lane registered
        late reads the earlier fan-out from the journal instead of a duplicate.
        """
        layers = {guid: layer for guid, layer, _ in entries}
        previous = {guid: position for guid, _, position in entries}
        fan_out = [layer for layer in dict.fromkeys(layers.values())
                   if layer not in self.fanned_layers]
        self.fanned_layers.update(fan_out)
        for guid in sorted(self.combat.heroes):
            if guid in previous:
                x, z = previous[guid]
                self._append(RECIPIENT(guid), 'NotifySetParentTile',
                             notify_frame(_unit_ref(guid), layers[guid], x, z, 4))
                continue
            hero = self.combat.heroes[guid]
            if hero.human:
                continue
            for layer in fan_out:
                self._append(ALL, 'NotifySetParentTile',
                             notify_frame(_unit_ref(guid), layer, hero.x, hero.z, 4))

    def _hero_rows(self):
        rows = []
        layer = 0
        for lane in self.lanes.values():
            if lane.intro_layers is not None:
                layer = lane.intro_layers.layer
                break
        for guid, hero in self.combat.heroes.items():
            lane = self.lanes.get(guid)
            if lane is not None:
                rows.append(dict(guid=guid, faction=hero.faction, is_dead=hero.is_dead,
                                 unit_type=1, x=lane.movement.x, z=lane.movement.z,
                                 layer=lane.intro_layers.layer if lane.intro_layers else 0))
            else:
                rows.append(dict(guid=guid, faction=hero.faction, is_dead=hero.is_dead,
                                 unit_type=1, x=hero.x, z=hero.z, layer=layer))
        return rows

    def _lifecycle(self, delta):
        if self.combat is None or self.lifecycle is None:
            return
        heroes = self._hero_rows()
        self.lifecycle.advance(self.total_tick, heroes)
        self._copy_lifecycle()
        self.combat.advance(self.total_tick, heroes, delta_ms=delta)
        self._copy_combat()

    def _accumulate(self, delta):
        for name, start in self.PHASE_START.items():
            if self.total_tick >= start:
                setattr(self, name, getattr(self, name) + delta)
        self.phase_1000 += delta

    def _phases(self):
        """Source `CoreGameUpdateFrame` phase slots, in source order.

        500_1 runs the source ``UpdateFrame_UnitReborn`` countdown (Phase 7H-1); 500_2
        runs the source hero combat-status expiry (Phase 7H-2). 500_3 runs
        regeneration and emits nothing: the source passes ``is_notify=False`` and the
        sync client predicts regen locally. 1000 runs salary gold, salary EXP with
        level-ups, then 235. The combined 261 for queued level-up mods flushes once per
        frame afterwards.
        """
        if self.phase_500_1 >= self.PHASE_MS:
            delta = self.phase_500_1
            self.phase_500_1 = 0
            self.phase_counts['p500_1'] += 1
            if self.combat is not None:
                self.combat.reborn_phase(delta)
                self._copy_combat()
        if self.phase_500_2 >= self.PHASE_MS:
            self.phase_500_2 = 0
            self.phase_counts['p500_2'] += 1
            if self.combat is not None:
                self.combat.combat_status_phase()
        if self.phase_500_3 >= self.PHASE_MS:
            delta = self.phase_500_3
            self.phase_500_3 = 0
            self.phase_counts['p500_3'] += 1
            if self.combat is not None:
                self.combat.economy.regen(delta)
                towers = self.combat.towers
                if towers is not None and towers.structures is not None:
                    towers.structures.regen(delta)
        if self.phase_1000 >= self.SYNC_MS:
            delta = self.phase_1000
            self.phase_1000 = 0
            self.phase_counts['p1000'] += 1
            self.sync_sent += 1
            if self.combat is not None:
                self.combat.economy.salary(delta, self.total_tick)
                if self.combat.towers is not None and self.combat.towers.levels is not None:
                    self.combat.towers.levels.update(self.total_tick)
                # 366 and the level-up chain are journaled before 235.
                self._copy_combat()
            self._append(ALL, 'NotifyTickTimeSync',
                         notify_frame(self.total_tick, self.gold_rows(), False,
                                      self.multi_tick_times, 235))
        if self.combat is not None:
            self.combat.economy.flush_mods()
            self._copy_combat()

    # -- journal -----------------------------------------------------------

    def _append(self, scope, name, frame):
        self.journal.append((self.loop.frame_index, scope, name, frame))

    def _copy_lifecycle(self):
        if self.lifecycle is None:
            return
        self.lifecycle_cursor, events = self.lifecycle.events_since(self.lifecycle_cursor)
        for audience, name, frame in events:
            self._append(ALL if audience is None else FACTION(audience), name, frame)

    def _copy_combat(self):
        if self.combat is None:
            return
        self.combat_cursor, events = self.combat.events_since(self.combat_cursor, consumer=self)
        for audience, name, frame in events:
            self._append(_scope(audience), name, frame)

    def _copy_match_end(self):
        end = self.match_end
        if end is None:
            return
        self.match_end_cursor, events = end.events_since(self.match_end_cursor)
        for audience, name, frame in events:
            self._append(ALL if audience is None else FACTION(audience), name, frame)

    def _copy_subsystems(self):
        self._copy_lifecycle()
        self._copy_combat()

    @property
    def continuous_waves(self):
        return (self.combat is not None and self.combat.waves is not None
                and getattr(self.combat.waves, 'schedule', None) == 'continuous')

    def register_consumer(self, consumer, cursor=None):
        """Register a recorder before advancing; return its starting absolute cursor."""
        with self.lock:
            cursor = self.journal_base if cursor is None else cursor
            if type(cursor) is not int or not self.journal_base <= cursor <= self.journal_base + len(self.journal):
                raise ValueError('invalid match journal cursor')
            self.journal_consumers.setdefault(consumer, cursor)
            return self.journal_consumers[consumer]

    def unregister_consumer(self, consumer):
        with self.lock:
            self.journal_consumers.pop(consumer, None)
            self._compact_journal()

    def _compact_journal(self):
        if not self.continuous_waves:
            return
        # A lane that binds late starts at the journal base. Until every human lane has
        # bound, keep the whole journal so a late peer replays it from 0, as in first-wave mode.
        if any(hero.human and guid not in self.bound_humans
               for guid, hero in self.combat.heroes.items()):
            return
        through = min(self.journal_consumers.values(), default=self.journal_base + len(self.journal))
        count = through - self.journal_base
        if count > 0:
            del self.journal[:count]
            self.journal_base = through

    def drain(self, cursor, faction=None, unit_guid=None, *, consumer=None):
        """Return this recipient's authorized frames after ``cursor``."""
        with self.lock:
            if self.closed:
                raise ValueError('match runtime is closed')
            end = self.journal_base + len(self.journal)
            if type(cursor) is not int or not self.journal_base <= cursor <= end:
                raise ValueError('invalid match journal cursor')
            frames = []
            for _, scope, name, frame in self.journal[cursor - self.journal_base:]:
                kind = scope[0]
                if kind == 'ALL':
                    frames.append((name, frame))
                elif kind == 'FACTION':
                    if faction is not None and scope[1] == faction:
                        frames.append((name, frame))
                elif unit_guid is not None and scope[1] == unit_guid:
                    frames.append((name, frame))
            if consumer is None:
                consumer = (('lane', unit_guid) if unit_guid in self.lanes
                            else ('observer', faction, unit_guid))
            self.journal_consumers[consumer] = end
            self._compact_journal()
            return end, frames

    def gold_rows(self):
        if self.combat is not None:
            return self.combat.gold_rows()
        return [list(row) for row in self.initial_gold]

    # -- lifetime ----------------------------------------------------------

    def snapshot(self):
        with self.lock:
            return dict(start_ms=self.start_ms, frame_index=self.loop.frame_index,
                        current_tick=self.current_tick, total_tick=self.total_tick,
                        over_tick=self.over_tick, lag_ms=self.lag_ms,
                        frames_advanced=self.frames_advanced,
                        phases=dict(p500_1=self.phase_500_1, p500_2=self.phase_500_2,
                                    p500_3=self.phase_500_3, p1000=self.phase_1000),
                        phase_counts=dict(self.phase_counts),
                        lanes=sorted(self.lanes), journal_entries=len(self.journal),
                        cursors=dict(lifecycle=self.lifecycle_cursor, combat=self.combat_cursor,
                                     match_end=self.match_end_cursor),
                        sync_sent=self.sync_sent, closed=self.closed, persisted=False)

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.closed = True
            if self.combat is not None:
                self.combat.ai_movement.clear()
                if self.combat.waves is not None:
                    self.combat.soldier_ai.close()
                    self.combat.soldier_combat.close()
                    self.combat.wave_sight.close()
                    self.combat.waves.close()
            self.lanes.clear()
            self.journal.clear()
            self.journal_base = 0
            self.journal_consumers.clear()
            self.bound_humans.clear()
            if self.combat is not None:
                self.combat.unregister_event_consumer(self)
            self.lifecycle_cursor = self.combat_cursor = self.match_end_cursor = 0
            self.combat = self.lifecycle = None


def _unit_ref(guid):
    return msgpack.ExtType(43, str(guid).encode())
