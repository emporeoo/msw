"""Phase 7I-1 live driver: tower combat with original client controls only.

Runs the established hall -> combat handoff for one retained guest, then serves the tower
combat that is already part of the production move stage. It injects **no** attack, damage,
death or position: the only inputs are the original client's own controls.

An optional, explicitly disclosed *positioning* fixture (`--position-fixture`) moves the
human's spawn next to an enemy tier-1 tower so the original client can walk into tower
range in one short joystick push. It changes x/z only, preserves every identity, stat and
tower, and is recorded in `position-fixture.json`.

Usage:
  .venv\\Scripts\\python.exe analysis/phase7i1-tower-combat/live_driver.py \\
      --out analysis/phase7i1-tower-combat/private/live/attempt-1 [--position-fixture]
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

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
ENEMY_TOWER = 24          # faction-2 lane-1 tier-1 tower (unit 4066)
ENEMY_TOWER_UNIT = 4066


class TowerGateway(CombatGateway):
    """Records tower state transitions from the authoritative match; injects nothing."""

    def __init__(self, *args, **kwargs):
        self.last_state = None
        self.state_index = 0
        self.first_masks = None
        self.complete = False
        self.last_tower = None
        super().__init__(*args, **kwargs)

    def update_gameplay(self):
        super().update_gameplay()
        session = self.sessions.current
        if not session or not session.gameplay or not session.startup.world:
            return
        world = session.startup.world
        engine = world.combat
        if engine is None or engine.towers is None:
            return
        assert not engine.scheduled and not engine.target, 'controlled fixtures invalidate organic proof'
        masks = {str(key): hashlib.sha256(grid.cells).hexdigest()
                 for key, grid in self.mapper_assets.grids.items()}
        if self.first_masks is None:
            self.first_masks = masks
        assert masks == self.first_masks
        towers = engine.towers
        key = (sum(s.attacks for s in towers.spells.values()),
               sum(s.hits for s in towers.spells.values()),

               len(engine.deaths), tuple(sorted(engine.reborn)),
               len(towers.spells),
               tuple(sorted((g, round(world.lifecycle.hp[g], 3)) for g in towers.spells)))
        if key != self.last_state:
            self.last_state = key
            self.state_index += 1
            record = dict(tick=engine.tick, state=engine.snapshot(),
                          towers=towers.snapshot(),
                          building_hp={str(g): world.lifecycle.hp[g]
                                       for g in sorted(world.lifecycle.hp)},
                          masks=masks, masks_unchanged=True, injected_damage=False,
                          injected_input=False)
            self.save('tower-state-%04d.json' % self.state_index, record)
            self.save('tower-current.json', record)
            self.event('phase7i1_tower_state', index=self.state_index,
                       attacks=key[0], hits=key[1], deaths=len(engine.deaths))
        if engine.deaths:
            last = engine.deaths[-1]
            if engine.tick > last['tick'] + 13000 and not engine.reborn and not self.complete:
                self.save('tower-final.json', dict(tick=engine.tick, state=engine.snapshot(),
                    towers=towers.snapshot(), masks=masks, masks_unchanged=True,
                    injected_damage=False, injected_input=False))
                self.complete = True

    def poll(self):
        value = super().poll()
        return 'post_reply_observation_complete' if self.complete else value


def install_fixture(out):
    """Disclosed positioning-only fixture: the human spawns near an enemy tier-1 tower."""
    original = StaticWorld.create_heroes

    def create(world, session, hall):
        frames = original(world, session, hall)
        before = deepcopy(world.heroes)
        main = next(hero for hero in world.heroes if hero['guid'] == 11)
        from server.combat_gateway.static_world import DATA as STARTUP
        proto = next(p for p in STARTUP['buildings'] if p['unit_id'] == ENEMY_TOWER_UNIT)
        tower = dict(guid=21 + STARTUP['buildings'].index(proto), unit_id=ENEMY_TOWER_UNIT,
                     x=round(float(proto['pos'][0]), 2), z=round(float(proto['pos'][2]), 2))
        main['x'], main['z'] = tower['x'] + 60.0, tower['z']
        with (out / 'position-fixture.json').open('x', encoding='utf-8') as stream:
            json.dump(dict(before=before, after=world.heroes,
                           changes='x/z only for the human; every unit identity, stat and '
                                   'tower is unchanged',
                           tower=dict(guid=tower['guid'], unit_id=tower['unit_id'],
                                      x=tower['x'], z=tower['z'])),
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
    watcher = subprocess.Popen(
        [sys.executable, str(PHASE / 'live/guest_proofs.py'), str(out), epoch],
        stdout=watcher_log, stderr=watcher_log, creationflags=subprocess.CREATE_NO_WINDOW)
    assets = MapperAssets(PHASE.parent / 'phase7c9-collision-replication/private/maps')

    def factory(hall, emit, save):
        return TowerGateway('192.168.1.42', 22105, hall, emit, save, 'move', assets)

    original = install_fixture(out) if args.position_fixture else None
    pins = {name: hashlib.sha256((ROOT / 'server/combat_gateway' / name).read_bytes()).hexdigest()
            for name in ('combat_damage.py', 'tower_combat.py', 'tower_data.json',
                         'building_entities.py', 'static_world.py', 'basic_attack.py',
                         'match_runtime.py', 'paired_match.py')}
    try:
        return hall_server.run('192.168.1.42', 22104, out, 900, 900, 'live-client',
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
                json.dump(dict(production_hashes=pins, positioning_fixture=args.position_fixture,
                    observer_sha256=hashlib.sha256((client / 'observer.nxs').read_bytes()).hexdigest(),
                    input_injected=False, damage_injected=False,
                    death_injected=False), stream, indent=2)


if __name__ == '__main__':
    raise SystemExit(main())
