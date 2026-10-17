"""Opt-in one-client lifecycle mechanism proof, never a damage gameplay claim."""
import argparse
import hashlib
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.mapper import MapperAssets
from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import GuestBridge
from server.persistence.db import database_url, migrate
from server.persistence.guests import GuestRepository


class LifecycleProofGateway(CombatGateway):
    def __init__(self, *args, **kwargs):
        self.proof_triggers = set()
        super().__init__(*args, **kwargs)

    def update_gameplay(self):
        super().update_gameplay()
        session = self.sessions.current
        engine = session.startup.world.lifecycle
        for due, tower_id, with_spell in ((18000, 37, True), (23000, 38, False)):
            if session.startup.total_tick < due or tower_id in self.proof_triggers:
                continue
            masks = {str(k): hashlib.sha256(g.cells).hexdigest() for k, g in self.mapper_assets.grids.items()}
            if with_spell:
                engine.register_tower_spell(tower_id, engine.catalog[tower_id]['tower_spell'])
            engine.kill_tower(tower_id, session.gameplay.movement.unit_guid)
            after = {str(k): hashlib.sha256(g.cells).hexdigest() for k, g in self.mapper_assets.grids.items()}
            assert masks == after
            start = session.gameplay
            start.lifecycle_cursor, frames = engine.frames_since(start.lifecycle_cursor, 1)
            for name, frame in frames:
                self.send(name, frame)
            self.proof_triggers.add(tower_id)
            self.event('phase7e1_lifecycle_mechanism', tower=tower_id, spell_present=with_spell,
                       development_only=True, damage_gameplay=False, collision_hashes_unchanged=True)
            self.save('lifecycle-%d.json' % tower_id, dict(state=engine.snapshot(), collision_hashes=masks))

    def poll(self):
        result = super().poll()
        session = self.sessions.current
        if (session and session.gameplay and session.startup.total_tick >= 28000
                and self.proof_triggers == {37, 38}):
            self.event('phase7e1_mechanism_complete', development_only=True)
            return 'post_reply_observation_complete'
        return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--prove-lifecycle', action='store_true', required=True)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(OUT / 'private') and not out.exists()
    assets = MapperAssets(OUT.parent / 'phase7c9-collision-replication/private/maps')
    dsn = database_url()
    migrate(dsn)
    bridge = GuestBridge('127.0.0.1:16384')
    factory = lambda hall, emit, save: LifecycleProofGateway('192.168.1.42', 22105,
        hall, emit, save, 'move', assets)
    raise SystemExit(hall_server.run('192.168.1.42', 22104, out, 600, 600, 'live-client',
        account_avatar=True, become_player=True, hall_bootstrap=True,
        persistent=(GuestRepository(dsn), bridge), practice=True,
        match=('handoff', 22105), combat_factory=factory))
