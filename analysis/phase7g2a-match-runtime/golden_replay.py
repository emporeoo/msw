"""Phase 7G-2A golden replay harness.

Drives the accepted pre-change implementation through focused deterministic
scenarios and records, per session, the exact outbound wire frame bytes in
generation order, plus a compact state snapshot as secondary proof.

The harness is intentionally phase-local and read-only with respect to
production code. It imports the accepted test fixtures so the scenarios are
the same ones the accepted suite already exercises.

Run:  .venv\\Scripts\\python.exe analysis/phase7g2a-match-runtime/golden_replay.py \
          --out analysis/phase7g2a-match-runtime/checkpoints/prechange/traces.json
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from collections import deque
from dataclasses import replace
from pathlib import Path
import itertools
import json
import sys
from threading import Barrier, Lock
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import msgpack

from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.gameplay_start import GameplayStart
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.mapper import MapperAssets
from server.combat_gateway.movement import Movement
from server.combat_gateway.paired_match import PairedMatch
from server.combat_gateway.pregame import DATA as PREGAME
from server.combat_gateway.tests.test_movement import intent, moving_session
from server.combat_gateway.tests.test_phase7f2_attack import attack, request
from server.combat_gateway.tests.test_pregame import pregame_session
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.match_results import MatchResults

ASSETS_DIR = ROOT / 'analysis/phase7c9-collision-replication/private/maps'
ASSETS = MapperAssets(ASSETS_DIR) if ASSETS_DIR.is_dir() else None
WALL_MS = 1700000000000
WALL_NS = WALL_MS * 1000000
EPOCH_S = 1700000000


def frozen_time():
    """Both wall clocks the gameplay path reads, plus the opaque AI roster ids."""
    counter = itertools.count()

    def token_hex(length=32):
        width = 2 * length
        return ('%0*x' % (width, next(counter)))[-width:]

    return (patch('time.time_ns', return_value=WALL_NS),
            patch('time.time', return_value=EPOCH_S),
            patch('secrets.token_hex', side_effect=token_hex))


def clock(ms):
    return patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=ms * 1000000)


def state(session):
    gameplay = session.gameplay
    startup = session.startup
    combat = startup.world.combat if startup and startup.world else None
    lifecycle = startup.world.lifecycle if startup and startup.world else None
    end = gameplay.match_end if gameplay else None
    movement = gameplay.movement if gameplay else None
    loop = gameplay.loop if gameplay else None
    return dict(
        session_state=session.state,
        frame_index=loop.frame_index if loop else None,
        dropped_frames=loop.dropped_frames if loop else None,
        dropped_ms=loop.dropped_ms if loop else None,
        current_tick=startup.current_tick if startup else None,
        total_tick=startup.total_tick if startup else None,
        sync=(gameplay.sync.accumulator, gameplay.sync.sent) if gameplay and gameplay.sync else None,
        movement=None if movement is None else dict(
            x=movement.x, z=movement.z, direction=movement.direction,
            speed=movement.speed, snapshots_sent=movement.snapshots_sent,
            layer=movement.mapper.grid.layer if movement.mapper else None),
        in_well=gameplay.fountain.in_well if gameplay and gameplay.fountain else None,
        combat=None if combat is None else dict(
            tick=combat.tick, event_count=len(combat.events), closed=combat.closed,
            deaths=len(combat.deaths), results=len(combat.results),
            target_health=None if combat.target is None else combat.target.health,
            heroes={str(g): [h.gold, h.total_gold, h.exp, h.total_exp, h.level]
                    for g, h in combat.heroes.items()}),
        lifecycle=None if lifecycle is None else dict(
            event_count=len(lifecycle.events), timers_completed=sum(
                d['timer_done'] for d in lifecycle.delay.values()),
            cures=sorted(lifecycle.cures), closed=lifecycle.closed),
        match_end=None if end is None else dict(
            tick=end.tick, is_gameover=end.is_gameover, over_tick=end.over_tick,
            shutdown=end.shutdown, shutdown_count=end.shutdown_count,
            event_count=len(end.events)),
    )


class Recorder:
    def __init__(self):
        self.sessions = []

    def add(self):
        self.sessions.append(dict(frames=[], states=[]))
        return len(self.sessions) - 1

    def capture(self, index, frames, session=None):
        entry = self.sessions[index]
        entry['frames'].extend([name, frame.encode().hex()] for name, frame in frames)
        if session is not None:
            entry['states'].append(state(session))

    def capture_hex(self, index, name, frame):
        self.sessions[index]['frames'].append([name, frame.encode().hex()])


def moving_session_assets():
    _, _, startup, session, hall = pregame_session()
    session.gameplay = start = GameplayStart()
    start.release(session, hall)
    start.post_start(session, hall)
    start.loaded(session, hall)
    start.start_loop(session, hall, 0, movement=True, mapper_assets=ASSETS)
    return start, startup, session, hall


# --------------------------------------------------------------------------- single


def scenario_clock_only(rec):
    index = rec.add()
    _, _, startup, session, hall = pregame_session()
    session.gameplay = start = GameplayStart()
    start.release(session, hall)
    start.post_start(session, hall)
    start.loaded(session, hall)
    start.start_loop(session, hall, 100)
    rec.capture(index, [], session)
    for now in (165, 1100, 1200, 2200, 60000):
        rec.capture(index, start.update(session, hall, now), session)
    return dict(sessions=[0])


def scenario_single_intro(rec):
    index = rec.add()
    start, startup, session, hall = moving_session()
    rec.capture(index, [], session)
    for now in (500, 1000, 1100, 7000, 7100, 8000):
        rec.capture(index, start.update(session, hall, now), session)
    return dict(sessions=[0])


def scenario_single_movement(rec):
    index = rec.add()
    start, startup, session, hall = moving_session_assets()
    rec.capture(index, [], session)
    with patch('server.combat_gateway.gameplay_start.time.monotonic_ns', return_value=0):
        start.receive(intent(data=[0, 0]), session, hall)
    for now in range(66, 3000, 66):
        rec.capture(index, start.update(session, hall, now), session)
    with patch('server.combat_gateway.gameplay_start.time.monotonic_ns',
               return_value=3000 * 1000000):
        start.receive(intent(action=2), session, hall)
    for now in (3066, 3133, 3200, 4000):
        rec.capture(index, start.update(session, hall, now), session)
    return dict(sessions=[0])


def scenario_single_fountain(rec):
    index = rec.add()
    start, startup, session, hall = moving_session_assets()
    trigger = next(t for t in PREGAME['quanshui_triggers']
                   if t[3] == 1 and t[4] == [100025])
    start.movement.x = start.movement.mapper.x = trigger[0]
    start.movement.z = start.movement.mapper.z = trigger[1]
    rec.capture(index, [], session)
    for now in range(200, 8200, 200):
        rec.capture(index, start.update(session, hall, now), session)
    return dict(sessions=[0])


def scenario_single_lifecycle(rec):
    index = rec.add()
    start, startup, session, hall = moving_session()
    rec.capture(index, [], session)
    for now in range(100, 13200, 100):
        rec.capture(index, start.update(session, hall, now), session)
    return dict(sessions=[0])


def scenario_single_damage(rec):
    index = rec.add()
    start, startup, session, hall = moving_session()
    engine = startup.world.combat
    context = engine.context(start.movement.unit_guid)
    victim = engine.create_target(context, 0., 0., 0.)
    for key, due, base in [('a', 66, 100), ('b', 132, 100), ('c', 198, 1026)]:
        engine.schedule_damage(key, due, context, victim, base)
    rec.capture(index, [], session)
    for tick in (66, 132, 198, 264, 1200, 2400):
        rec.capture(index, start.update(session, hall, tick), session)
    return dict(sessions=[0])


def scenario_single_attack(rec):
    index = rec.add()
    start, startup, session, hall = moving_session()
    engine = startup.world.combat
    rec.capture(index, [], session)
    rec.capture(index, start.update(session, hall, 8000), session)
    start.movement.x = start.movement.z = 0
    hero = engine.heroes[11]
    hero.x, hero.z = 0, 0
    victim = engine.create_target(engine.context(11), 20, 0, 0)
    start.receive(attack(start.movement, victim), session, hall)
    rec.capture(index, start.update(session, hall, 8066), session)
    for tick in range(8133, 24000, 66):
        rec.capture(index, start.update(session, hall, tick), session)
    start.receive(request(unit_ref(11), 3, [1, victim.guid], False, 489), session, hall)
    start.receive(request(unit_ref(11), 297), session, hall)
    for tick in (24000, 25000, 26000, 27000):
        rec.capture(index, start.update(session, hall, tick), session)
    if not victim.is_dead:
        raise AssertionError('attack scenario did not complete the source kill sequence')
    return dict(sessions=[0])


def single_gateway_session():
    start, startup, session, hall = moving_session()
    hall.player_entity_id = session.entity_id
    hall.reply = lambda *a, **kw: None
    hall.match_results = MatchResults(hall)
    hall.match_results.loaded(session.allocation)
    sent = []
    gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                            lambda *a: None, stage='move')
    gateway.sessions.current = session
    gateway.stop_reason = 'gameplay_active'
    gateway.stop_at = float('inf')
    gateway.send_local = lambda name, frame: sent.append((name, frame))
    return gateway, start, session, hall, sent


def scenario_single_surrender(rec):
    index = rec.add()
    gateway, start, session, hall, sent = single_gateway_session()
    end = start.match_end
    rec.capture(index, [], session)
    with clock(428000):
        gateway.update_gameplay()
    start.receive(request(11, 1, 511), session, hall)
    for now in (434000, 436000, 437000):
        with clock(now):
            gateway.update_gameplay()
        while sent:
            rec.capture(index, [sent.pop(0)], session)
        rec.capture(index, [], session)
    if not (end.closed and end.shutdown_count == 1):
        raise AssertionError('surrender scenario did not reach OVER and shutdown')
    return dict(sessions=[0])


def scenario_single_requeue(rec):
    index = rec.add()
    gateway, start, session, hall, sent = single_gateway_session()
    end = start.match_end
    with clock(428000):
        gateway.update_gameplay()
    session.gameplay.receive(request(11, 1, 511), session, hall)
    for now in (434000, 437000):
        with clock(now):
            gateway.update_gameplay()
        while sent:
            rec.capture(index, [sent.pop(0)], session)
        if session.gameplay is not None:
            rec.capture(index, [], session)
    if not (end.closed and end.shutdown_count == 1):
        raise AssertionError('requeue scenario did not reach OVER and shutdown')
    gateway.disconnect('scenario_cleanup')
    rec.capture(index, [], session)
    second, startup, session2, hall2 = moving_session()
    rec.capture(index, [], session2)
    rec.capture(index, second.update(session2, hall2, 1000), session2)
    return dict(sessions=[0])


def scenario_single_stall(rec):
    index = rec.add()
    start, startup, session, hall = moving_session()
    start.movement.receive(intent(data=[0, 0]), 0)
    rec.capture(index, [], session)
    rec.capture(index, start.update(session, hall, 66), session)
    for now in (60000, 60000, 60067, 61000, 61066):
        rec.capture(index, start.update(session, hall, now), session)
    return dict(sessions=[0])


def scenario_single_boundaries(rec):
    index = rec.add()
    start, startup, session, hall = moving_session()
    rec.capture(index, [], session)
    for now in (933, 1000, 1066, 1933, 2000, 2001, 2933, 3000):
        rec.capture(index, start.update(session, hall, now), session)
    return dict(sessions=[0])


# --------------------------------------------------------------------------- paired


def end_state(end):
    return end is not None and end.closed and end.shutdown_count == 1


def paired_sessions():
    prepared = [pregame_session() for _ in range(2)]
    shared = PairedMatch()
    shared.map_guid = prepared[0][3].allocation.map_guid
    first = prepared[0][3]
    members = deepcopy(first.selection.members)
    second_old = first.startup.actors[2].member_guid
    member = members.pop(second_old)
    member.update({0: shared.entity_ids[1].hex().encode(), 4: 1, 14: 1, 15: b'team2', 28: 2})
    members[member[0]] = member
    actors = dict(first.startup.actors)
    actors[2] = replace(actors[2], member_guid=member[0], is_computer=False)
    heroes = deepcopy(first.startup.world.heroes)
    heroes[1]['member_guid'] = member[0].decode()
    queues, gateways, sent = [], [], []
    for index, (_, _, startup, session, hall) in enumerate(prepared):
        entity = shared.entity_ids[index]
        session.entity_id = entity
        hall.player_entity_id = entity
        hall.shared_match = shared
        session.allocation.map_guid = shared.map_guid
        session.allocation.humans = shared.member_guids
        session.bootstrap.game_info[b'guid'] = shared.map_guid.encode()
        session.selection.members = deepcopy(members)
        startup.actors = dict(actors)
        startup.world.heroes = deepcopy(heroes)
        if index == 0:
            shared.building_entities = startup.world.lifecycle
        else:
            startup.world.lifecycle.close()
            startup.world.lifecycle = shared.building_entities
        startup.world.shared_lifecycle = True
        queue = deque()
        shared.register_hall(hall, queue.append)
        queues.append(queue)
        hall.reply = lambda *a, **kw: None
        hall.match_results = MatchResults(hall)
        hall.match_results.loaded(session.allocation)
        log = []
        gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                lambda *a: None, stage='move')
        gateway.sessions.current = session
        gateway.stop_reason = 'gameplay_active'
        gateway.stop_at = float('inf')
        gateway.send_local = lambda name, frame, log=log: log.append((name, frame))
        session.gameplay = start = GameplayStart(sent=True, post_start_sent=True, game_loaded={})
        start.start_loop(session, hall, 0, movement=True)
        gateways.append(gateway)
        sent.append(log)
    return shared, gateways, queues, sent


def drain(queues):
    while any(queues):
        for queue in queues:
            while queue:
                queue.popleft()()


def paired_tick(shared, gateways, sent, rec, indexes, now, order):
    for position in order:
        gateway = gateways[position]
        shared.flush(gateway)
        with clock(now):
            gateway.update_gameplay()
        while sent[position]:
            rec.capture(indexes[position], [sent[position].pop(0)],
                        gateway.sessions.current)
        rec.capture(indexes[position], [], gateway.sessions.current)


def scenario_paired_movement(rec, order):
    indexes = [rec.add(), rec.add()]
    shared, gateways, queues, sent = paired_sessions()
    for position, gateway in enumerate(gateways):
        rec.capture(indexes[position], [], gateway.sessions.current)
    for position, gateway in enumerate(gateways):
        session = gateway.sessions.current
        guid = session.gameplay.movement.unit_guid
        with patch('server.combat_gateway.gameplay_start.time.monotonic_ns', return_value=0):
            session.gameplay.receive(intent(data=[0, 0] if position == 0 else [7854, 0],
                                            unit=unit_ref(guid)), session, gateway.hall)
    for now in range(66, 2000, 66):
        paired_tick(shared, gateways, sent, rec, indexes, now, order)
    return dict(sessions=[0, 1])


def scenario_paired_concurrent(rec):
    indexes = [rec.add(), rec.add()]
    shared, gateways, queues, sent = paired_sessions()
    for position, gateway in enumerate(gateways):
        rec.capture(indexes[position], [], gateway.sessions.current)
    for position, gateway in enumerate(gateways):
        session = gateway.sessions.current
        guid = session.gameplay.movement.unit_guid
        with patch('server.combat_gateway.gameplay_start.time.monotonic_ns', return_value=0):
            session.gameplay.receive(intent(data=[0, 0] if position == 0 else [7854, 0],
                                            unit=unit_ref(guid)), session, gateway.hall)
    guard = Lock()
    for now in range(66, 2000, 66):
        barrier = Barrier(2)

        def drive(position):
            barrier.wait()
            gateway = gateways[position]
            with clock(now):
                gateway.update_gameplay()
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(drive, (0, 1)))
        # Flush and capture sequentially so the recording stays ordered.
        for position in (0, 1):
            shared.flush(gateways[position])
            with guard:
                while sent[position]:
                    rec.capture(indexes[position], [sent[position].pop(0)],
                                gateways[position].sessions.current)
    return dict(sessions=[0, 1])


def scenario_paired_lost_hall(rec):
    indexes = [rec.add(), rec.add()]
    shared, gateways, queues, sent = paired_sessions()
    end = shared.combat.match_end
    for position, gateway in enumerate(gateways):
        rec.capture(indexes[position], [], gateway.sessions.current)
    for position, gateway in enumerate(gateways):
        with clock(428000):
            gateway.update_gameplay()
        while sent[position]:
            rec.capture(indexes[position], [sent[position].pop(0)],
                        gateway.sessions.current)
    # The first peer's hall loop exits; its inbox is never drained again.
    # The peer-departure stop frame stamps the real monotonic clock, so pin it.
    shared.disconnect_hall(gateways[0].hall)
    with patch('time.monotonic_ns', return_value=428000 * 1000000):
        gateways[0].close()
    queues[0].clear()
    survivor = gateways[1]
    session = survivor.sessions.current
    session.gameplay.receive(request(12, 1, 511), session, survivor.hall)
    for now in (434000, 437000):
        with clock(now):
            survivor.update_gameplay()
        drain(queues)
        shared.flush(survivor)
        while sent[1]:
            rec.capture(indexes[1], [sent[1].pop(0)], survivor.sessions.current)
        if survivor.sessions.current is not None:
            rec.capture(indexes[1], [], survivor.sessions.current)
    if not end_state(end):
        raise AssertionError('lost-hall scenario did not reach OVER and shutdown')
    return dict(sessions=[0, 1])


SCENARIOS = (
    ('clock_only', scenario_clock_only),
    ('single_intro', scenario_single_intro),
    ('single_movement_collision', scenario_single_movement),
    ('single_fountain', scenario_single_fountain),
    ('single_lifecycle', scenario_single_lifecycle),
    ('single_damage', scenario_single_damage),
    ('single_attack_kill', scenario_single_attack),
    ('single_surrender_shutdown', scenario_single_surrender),
    ('single_requeue_fresh_match', scenario_single_requeue),
    ('single_stall_catchup', scenario_single_stall),
    ('single_timer_boundaries', scenario_single_boundaries),
    ('paired_movement_order_forward', lambda rec: scenario_paired_movement(rec, (0, 1))),
    ('paired_movement_order_reverse', lambda rec: scenario_paired_movement(rec, (1, 0))),
    ('paired_concurrent_drivers', scenario_paired_concurrent),
    ('paired_lost_hall_shutdown', scenario_paired_lost_hall),
)


def run():
    if ASSETS is None:
        raise SystemExit('mapper assets are unavailable; cannot build a reproducible baseline')
    traces = {}
    for name, scenario in SCENARIOS:
        recorder = Recorder()
        times = frozen_time()
        with times[0], times[1], times[2]:
            meta = scenario(recorder)
        traces[name] = dict(meta=meta, sessions=recorder.sessions)
    return traces


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--label', default=None)
    args = parser.parse_args()
    traces = run()
    document = dict(
        phase='7G-2A', label=args.label, wall_ms=WALL_MS, epoch_s=EPOCH_S,
        mapper_assets='analysis/phase7c9-collision-replication/private/maps',
        clock='injected integers; 15 Hz integer grid',
        frame_oracle='per-session outbound (name, plain-frame hex) in generation order',
        scenarios=traces)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, sort_keys=True) + '\n')
    summary = {name: sum(len(s['frames']) for s in body['sessions'])
               for name, body in traces.items()}
    print(json.dumps(dict(scenarios=len(traces), frames=summary), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
