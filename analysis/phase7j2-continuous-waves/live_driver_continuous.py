"""Original retained-client continuous-wave capture; all staging is disclosed."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.mapper import MapperAssets
from server.combat_gateway.static_world import StaticWorld, unit_frame
from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import CREDENTIAL_PATH, GuestBridge
from server.persistence.db import database_url
from server.persistence.guests import GuestRepository, credential_hash


class ContinuousProofGateway(CombatGateway):
    proof_out = None
    proof_seconds = 900

    def __init__(self, *args, **kwargs):
        self.proof_generations = {}
        self.proof_previous = None
        self.proof_seen_trace = set()
        self.proof_seen_deaths = set()
        self.proof_staged = set()
        super().__init__(*args, **kwargs)

    def event(self, name, **values):
        result = super().event(name, **values)
        if name in ('match_game_over', 'match_shutdown'):
            self.save('proof-%s-%s.json' % (self.hall.allocations.generation, name), values)
        return result

    def _new_rows(self, values, seen):
        result = []
        for row in values:
            key = json.dumps(row, sort_keys=True)
            if key not in seen:
                seen.add(key)
                result.append(row)
        return result

    def update_gameplay(self):
        session = self.sessions.current
        generation = self.hall.allocations.generation
        if session and session.gameplay and generation not in self.proof_generations:
            self.stop_at = time.monotonic() + self.proof_seconds
            world = session.startup.world
            engine, end = world.combat, session.gameplay.match_end
            self.save('proof-%s-fresh.json' % generation, dict(
                generation=generation, tick=engine.tick, wave_units=len(engine.wave_units),
                wave_trace=list(engine.waves.trace), allocator=repr(engine.guids),
                fresh_objects=all(engine is not old[0] and engine.guids is not old[1]
                                  and end is not old[2] for old in self.proof_generations.values()),
                old_objects_closed=all(old[0].closed and not old[0].heroes and not old[0].events
                    and not old[0].wave_units and old[2].closed
                    for old in self.proof_generations.values())))
            self.proof_generations[generation] = engine, engine.guids, end
            self.proof_seen_trace.clear()
            self.proof_seen_deaths.clear()
        super().update_gameplay()
        session = self.sessions.current
        if not session or not session.gameplay or not session.startup.world:
            return
        world = session.startup.world
        engine, end = world.combat, session.gameplay.match_end
        key = generation, engine.tick
        if engine is None or key == self.proof_previous:
            return
        self.proof_previous = key
        control = self.proof_out / 'stage-enemy-tier3.json'
        if control.exists() and generation not in self.proof_staged and not end.is_gameover:
            request = json.loads(control.read_text())
            if set(request) != {'unit_id', 'not_before_tick'} or request['unit_id'] not in (4068, 4061, 4074):
                raise ValueError('staging permits only one faction-2 tier-3 tower death')
            if engine.tick >= request['not_before_tick']:
                matches = [guid for guid, source in world.lifecycle.catalog.items()
                           if source['unit_id'] == request['unit_id']]
                if len(matches) != 1:
                    raise ValueError('staged tower identity is ambiguous')
                guid = matches[0]
                with engine.lock:
                    if world.lifecycle.units[guid]['is_dead']:
                        raise ValueError('requested staged tower already dead')
                    previous_hp = world.lifecycle.hp[guid]
                    world.lifecycle.hp[guid] = 0
                    engine.towers._destroy_tower(guid, 11)
                self.proof_staged.add(generation)
                self.save('proof-%s-staged-tier3.json' % generation, dict(
                    tick=engine.tick, guid=guid, unit_id=request['unit_id'], previous_hp=previous_hp,
                    path='TowerCombat._destroy_tower -> BuildingEntities.kill_tower',
                    tower_death_staged=True, soldier_spawn_stats_rewards_staged=False))
        record = dict(generation=generation, tick=engine.tick, gameover=end.is_gameover,
            match_end=end.snapshot(),
            heroes=[dict(guid=u.guid, faction=u.faction, x=u.x, z=u.z, health=u.health,
                         gold=u.gold, exp=u.exp, level=u.level, dead=u.is_dead)
                    for u in engine.heroes.values()],
            units=[dict(guid=u.guid, unit_id=u.unit_id, faction=u.faction, x=u.x, z=u.z,
                        health=u.health, max_health=u.max_health, level=u.level,
                        attack=u.attack_damage, speed=u.speed, armor=u.armor, dead=u.is_dead)
                   for u in engine.wave_units.values()],
            trace=self._new_rows(engine.waves.trace, self.proof_seen_trace),
            deaths=self._new_rows(engine.deaths, self.proof_seen_deaths))
        with (self.proof_out / 'server-wave.jsonl').open('a') as stream:
            stream.write(json.dumps(record) + '\n')

    def poll(self):
        if (self.proof_out / 'STOP').exists():
            return 'post_reply_observation_complete'
        return super().poll()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--bind', required=True)
    cli.add_argument('--session', default=os.environ.get('PHASE7J2_SESSION', 'completion-client0'))
    cli.add_argument('--hero-x', type=float, default=-320)
    cli.add_argument('--hero-z', type=float, default=-350)
    cli.add_argument('--waves', action='store_true', required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to((PHASE / 'private/live').resolve()) or out.exists():
        raise ValueError('fresh phase-local evidence directory required')
    if not re.fullmatch('completion-client[0-9]+', args.session):
        raise ValueError('phase-local session required')
    client = PHASE / 'private' / args.session
    bridge = GuestBridge.__new__(GuestBridge)
    bridge.device = '127.0.0.1:16384'
    raw = bridge.adb('shell', 'cat', CREDENTIAL_PATH).stdout
    before = json.loads((client / 'documents-before.json').read_text())
    if hashlib.sha256(raw).hexdigest() != before['project-guest-v1']:
        raise ValueError('retained guest drift')
    bridge.credential = raw.decode('ascii')
    bridge.digest = credential_hash(bridge.credential)
    out.parent.mkdir(parents=True, exist_ok=True)
    watcher_log = (out.parent / (out.name + '-watcher.txt')).open('x')
    watcher_env = dict(os.environ, PHASE7J2_SESSION=args.session)
    watcher = subprocess.Popen([sys.executable, str(PHASE / 'live/guest_proofs.py'), str(out),
        (client / 'epoch.txt').read_text().strip()], stdout=watcher_log, stderr=watcher_log,
        env=watcher_env, creationflags=subprocess.CREATE_NO_WINDOW)
    assets = MapperAssets(PHASE.parent / 'phase7c9-collision-replication/private/maps')
    original = StaticWorld.create_heroes

    def heroes(world, session, hall):
        frames = original(world, session, hall)
        for hero in world.heroes:
            if hero['guid'] == 11:
                hero['x'], hero['z'] = args.hero_x, args.hero_z
        records = iter(world.heroes)
        return [(name, unit_frame(next(records)) if name == 'NotifyCreateUnit' else frame)
                for name, frame in frames]

    def factory(hall, emit, save):
        hall.waves_enabled = True
        hall.wave_schedule = 'continuous'
        gateway = ContinuousProofGateway(args.bind, 22105, hall, emit, save, 'move', assets)
        gateway.proof_out = out
        return gateway

    StaticWorld.create_heroes = heroes
    try:
        return hall_server.run(args.bind, 22104, out, 14400, 14400, 'live-client',
            account_avatar=True, become_player=True, hall_bootstrap=True,
            persistent=(GuestRepository(database_url()), bridge), practice=True,
            match=('handoff', 22105), combat_factory=factory)
    finally:
        StaticWorld.create_heroes = original
        if watcher.poll() is None:
            watcher.terminate()
            watcher.wait(10)
        watcher_log.close()
        if out.exists():
            (out / 'proof-provenance.json').write_text(json.dumps(dict(
                test_only_hero_initial_position=[args.hero_x, args.hero_z],
                client_gameplay_state_assigned=False, server_authoritative=True,
                packet_spoofing=False, explicit_fixture_visibility_entitlement=False,
                sight_eligibility='INFERRED bounded radius model', wave_schedule='continuous',
                combat_window_seconds=900, production_capture_boundary_changed=False,
                wave_scheduling_and_stats_staged=False), indent=2) + '\n')


if __name__ == '__main__':
    raise SystemExit(main())
