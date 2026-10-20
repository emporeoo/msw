"""Retained original-client first-wave proof with disclosed server hero staging."""
import argparse
import hashlib
import json
from pathlib import Path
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


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--bind', required=True)
    cli.add_argument('--session', default='completion-client0')
    cli.add_argument('--hero-x', type=float, default=-320)
    cli.add_argument('--hero-z', type=float, default=-350)
    cli.add_argument('--waves', action='store_true', required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(PHASE / 'private/live') or out.exists():
        raise ValueError('fresh phase-local evidence directory required')
    import re
    assert re.fullmatch('completion-client[0-9]+', args.session)
    client = PHASE / 'private' / args.session
    bridge = GuestBridge.__new__(GuestBridge)
    bridge.device = '127.0.0.1:16384'
    raw = bridge.adb('shell', 'cat', CREDENTIAL_PATH).stdout
    before = json.loads((client / 'documents-before.json').read_text())
    assert hashlib.sha256(raw).hexdigest() == before['project-guest-v1'], 'guest drift'
    bridge.credential = raw.decode('ascii')
    bridge.digest = credential_hash(bridge.credential)
    out.parent.mkdir(parents=True, exist_ok=True)
    watcher_log = (out.parent / (out.name + '-watcher.txt')).open('x')
    watcher = subprocess.Popen([sys.executable, str(PHASE / 'live/guest_proofs.py'), str(out),
        (client / 'epoch.txt').read_text().strip()], stdout=watcher_log, stderr=watcher_log,
        creationflags=subprocess.CREATE_NO_WINDOW)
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

    class Gateway(CombatGateway):
        previous_tick = -1

        def update_gameplay(self):
            super().update_gameplay()
            session = self.sessions.current
            if session is None or session.startup is None or session.startup.world is None:
                return
            engine = session.startup.world.combat
            if engine is None or engine.tick == self.previous_tick:
                return
            self.previous_tick = engine.tick
            record = dict(tick=engine.tick,
                heroes=[dict(guid=u.guid, x=u.x, z=u.z, health=u.health, gold=u.gold,
                             exp=u.exp, level=u.level, dead=u.is_dead) for u in engine.heroes.values()],
                units=[dict(guid=u.guid, unit_id=u.unit_id, faction=u.faction, x=u.x, z=u.z,
                            health=u.health, dead=u.is_dead) for u in engine.wave_units.values()],
                trace=engine.waves.trace, deaths=engine.deaths)
            with (out / 'server-wave.jsonl').open('a') as stream:
                stream.write(json.dumps(record) + '\n')

        def poll(self):
            if (out / 'STOP').exists():
                return 'post_reply_observation_complete'
            return super().poll()

    def factory(hall, emit, save):
        hall.waves_enabled = args.waves
        return Gateway(args.bind, 22105, hall, emit, save, 'move', assets)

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
                sight_eligibility='INFERRED bounded radius model', max_waves=1,
                wave_scheduling_and_stats_staged=False), indent=2))


if __name__ == '__main__':
    raise SystemExit(main())
