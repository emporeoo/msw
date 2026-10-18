"""Original controls only: optional real-hero spawn positioning, no injected damage."""
import argparse
from copy import deepcopy
import hashlib
import json
import math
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

DEVICE = '127.0.0.1:16384'


class OrganicGateway(CombatGateway):
    def __init__(self, *args, **kwargs):
        self.proof_start = None
        self.last_state = None
        self.state_index = 0
        self.first_masks = None
        self.complete = False
        super().__init__(*args, **kwargs)

    def update_gameplay(self):
        super().update_gameplay()
        session = self.sessions.current
        if not session or not session.gameplay or not session.startup.world:
            return
        world = session.startup.world
        engine = world.combat
        if engine is None:
            return
        assert not engine.scheduled and not engine.results, 'controlled events invalidate organic proof'
        masks = {str(key): hashlib.sha256(grid.cells).hexdigest()
                 for key, grid in self.mapper_assets.grids.items()}
        if self.first_masks is None:
            self.first_masks = masks
        assert masks == self.first_masks
        results = engine.attacks.results
        starts = sum(row['event'] == 'start' for row in results)
        hits = [row for row in results if row['event'] == 'hit' and row.get('applied')]
        if starts and self.proof_start is None:
            self.proof_start = engine.tick
            self.event('phase7h2_organic_attack_started', source='original client 489', organic_attack=True)
        key = len(hits), len(engine.deaths), tuple(sorted(engine.reborn))
        if key != self.last_state:
            self.last_state = key
            self.state_index += 1
            record = dict(tick=engine.tick, state=engine.snapshot(), masks=masks,
                          masks_unchanged=True, organic_attack=True, injected_damage=False)
            self.save('organic-state-%04d.json' % self.state_index, record)
            self.save('organic-current.json', record)
        if engine.deaths and not engine.reborn and engine.tick > engine.deaths[-1]['tick'] + 13000:
            self.save('organic-final.json', dict(tick=engine.tick, state=engine.snapshot(),
                masks=masks, masks_unchanged=True, organic_attack=True, injected_damage=False))
            self.complete = True

    def poll(self):
        value = super().poll()
        return 'post_reply_observation_complete' if self.complete else value


def install_fixture(out):
    original = StaticWorld.create_heroes

    def create(world, session, hall):
        frames = original(world, session, hall)
        before = deepcopy(world.heroes)
        main = next(hero for hero in world.heroes if hero['guid'] == 11)
        for guid, dz in ((16, 0), (17, 5)):
            target = next(hero for hero in world.heroes if hero['guid'] == guid)
            target['x'], target['z'] = main['x'] + 20, main['z'] + dz
        with (out / 'position-fixture.json').open('x', encoding='utf-8') as stream:
            json.dump(dict(before=before, after=world.heroes, changes='x/z only for existing enemies 16/17'),
                      stream, indent=2)
        records = iter(world.heroes)
        return [(name, unit_frame(next(records)) if name == 'NotifyCreateUnit' else frame)
                for name, frame in frames]

    StaticWorld.create_heroes = create
    return original


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--position-fixture', action='store_true')
    args = cli.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(PHASE / 'private/live') or out.exists():
        raise ValueError('fresh phase-local run required')
    client = PHASE / 'private/client0'
    bridge = GuestBridge.__new__(GuestBridge)
    bridge.device = DEVICE
    raw = bridge.adb('shell', 'cat', CREDENTIAL_PATH).stdout
    before = json.loads((client / 'documents-before.json').read_text())
    if hashlib.sha256(raw).hexdigest() != before['project-guest-v1']:
        raise ValueError('retained guest drift; no replacement is created')
    bridge.credential = raw.decode('ascii')
    bridge.digest = credential_hash(bridge.credential)
    epoch = (client / 'epoch.txt').read_text().strip()
    out.parent.mkdir(parents=True, exist_ok=True)
    watcher_log = (out.parent / (out.name + '-watcher.txt')).open('x')
    watcher = subprocess.Popen([sys.executable, str(PHASE / 'live/guest_proofs.py'), str(out), epoch],
        stdout=watcher_log, stderr=watcher_log, creationflags=subprocess.CREATE_NO_WINDOW)
    assets = MapperAssets(PHASE.parent / 'phase7c9-collision-replication/private/maps')
    factory = lambda hall, emit, save: OrganicGateway('192.168.1.42', 22105, hall, emit, save, 'move', assets)
    original = install_fixture(out) if args.position_fixture else None
    source_pins = {name: hashlib.sha256((ROOT / 'server/combat_gateway' / name).read_bytes()).hexdigest()
        for name in ('attack_input.py', 'basic_attack.py', 'combat_damage.py',
                     'match_runtime.py', 'gameplay_start.py', 'hero_combat_data.json')}
    try:
        return hall_server.run('192.168.1.42', 22104, out, 600, 600, 'live-client',
            account_avatar=True, become_player=True, hall_bootstrap=True,
            persistent=(GuestRepository(database_url()), bridge), practice=True,
            match=('handoff', 22105), combat_factory=factory)
    finally:
        if original is not None:
            StaticWorld.create_heroes = original
        if watcher.poll() is None:
            watcher.terminate()
            watcher.wait(10)
        watcher_log.close()
        if out.exists():
            with (out / 'proof-provenance.json').open('x', encoding='utf-8') as stream:
                json.dump(dict(production_hashes=source_pins, positioning_fixture=args.position_fixture,
                    observer_sha256=hashlib.sha256((client / 'observer.nxs').read_bytes()).hexdigest(),
                    input_injected=False, damage_injected=False), stream, indent=2)


if __name__ == '__main__':
    raise SystemExit(main())
