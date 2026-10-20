"""Original-client proof driver for one explicitly entitled, server-owned 4039 fixture."""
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
    fixture = json.loads((PHASE / 'movement_path.json').read_text())
    original_heroes = StaticWorld.create_heroes

    def heroes(world, session, hall):
        frames = original_heroes(world, session, hall)
        for hero in world.heroes:
            if hero['guid'] == 11:
                hero['x'], hero['z'] = fixture['staging']['hero']
        records = iter(world.heroes)
        return [(name, unit_frame(next(records)) if name == 'NotifyCreateUnit' else frame)
                for name, frame in frames]

    class Gateway(CombatGateway):
        commanded = False
        hooked = False

        def update_gameplay(self):
            super().update_gameplay()
            session = self.sessions.current
            if session is None or session.startup is None or session.startup.world is None:
                return
            engine = session.startup.world.combat
            if engine is None or engine.game_over:
                return
            if engine.tick >= 16000 and engine.target is None:
                x, z = fixture['staging']['fixture_start']
                engine.create_target(engine.context(11), x, z, 0.)
                assert engine.ai_movement.grant_visibility(engine.target.guid, 11)
                self.event('scripted_fixture_created', unit_id=4039, explicit_entitlement=True)
                original_step = engine.ai_movement.step

                def step(delta):
                    result = original_step(delta)
                    unit = engine.target
                    mover = engine.ai_movement.movers.get(unit.guid)
                    with (out / 'server-movement.jsonl').open('a') as stream:
                        stream.write(json.dumps(dict(tick=engine.tick, delta=delta,
                            x=unit.x, z=unit.z, yaw=unit.yaw,
                            moving=mover.moving if mover else False, records=result)) + '\n')
                    return result

                engine.ai_movement.step = step
                self.hooked = True
            if (self.hooked and not self.commanded and (out / 'MOVE').exists()):
                assert engine.ai_movement.move_path(engine.target.guid,
                    [dict(x=x, z=z) for x, z in fixture['path']])
                self.commanded = True
                self.event('scripted_fixture_commanded', server_owned=True)
                (out / 'command.json').write_text(json.dumps(dict(tick=engine.tick,
                    path=fixture['path'], guid=engine.target.guid)))

        def poll(self):
            if (out / 'STOP').exists():
                return 'post_reply_observation_complete'
            if self.stop_reason == 'gameplay_active':
                self.stop_at = time.monotonic() + 14400
            return super().poll()

    def factory(hall, emit, save):
        return Gateway(args.bind, 22105, hall, emit, save, 'move', assets)

    StaticWorld.create_heroes = heroes
    try:
        return hall_server.run(args.bind, 22104, out, 14400, 14400, 'live-client',
            account_avatar=True, become_player=True, hall_bootstrap=True,
            persistent=(GuestRepository(database_url()), bridge), practice=True,
            match=('handoff', 22105), combat_factory=factory)
    finally:
        StaticWorld.create_heroes = original_heroes
        if watcher.poll() is None:
            watcher.terminate()
            watcher.wait(10)
        watcher_log.close()
        if out.exists():
            (out / 'proof-provenance.json').write_text(json.dumps(dict(
                scripted_fixture=4039, test_only_hero_initial_position=True,
                explicit_visibility_entitlement=True, native_sight_eligibility_reproduced=False,
                client_gameplay_state_assigned=False, client_movement_input=False,
                server_authoritative=True, packet_spoofing=False), indent=2))


if __name__ == '__main__':
    raise SystemExit(main())
