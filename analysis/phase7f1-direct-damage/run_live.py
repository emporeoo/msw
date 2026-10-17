"""Opt-in controlled direct-action proof against one original retained client."""
import argparse
import hashlib
import math
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.mapper import MapperAssets
from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import GuestBridge
from server.persistence.db import database_url
from server.persistence.guests import GuestRepository


class DamageProofGateway(CombatGateway):
    def __init__(self, *args, **kwargs):
        self.proof_start = None
        self.proof_states = set()
        self.masks = None
        super().__init__(*args, **kwargs)

    def update_gameplay(self):
        super().update_gameplay()
        session = self.sessions.current
        world = session.startup.world
        engine = world.combat
        movement = session.gameplay.movement
        tick = session.startup.total_tick
        masks = {str(k): hashlib.sha256(g.cells).hexdigest() for k, g in self.mapper_assets.grids.items()}
        if self.masks is None:
            self.masks = masks
        assert self.masks == masks
        if self.proof_start is None and tick >= 15000:
            if (movement.direction is not None or movement.last_input_ms is None
                    or time.monotonic_ns() // 1000000 - movement.last_input_ms < 1500):
                return
            x, z = movement.x + 24, movement.z
            if not self.mapper_assets.grid(1, 0).clear(x, z):
                return
            others = [h for h in engine.heroes.values() if h.faction == 1 and h.guid != movement.unit_guid]
            if any(math.hypot(h.x - x, h.z - z) <= 110 for h in others):
                return
            context = engine.context(movement.unit_guid)
            yaw = next(h['yaw'] for h in world.heroes if h['guid'] == movement.unit_guid)
            target = engine.create_target(context, x, z, yaw)
            self.proof_start = tick
            for key, delay, base in [('first', 4000, 100), ('second', 8000, 100),
                                     ('lethal', 12000, 1026), ('post-death', 15000, 1026)]:
                engine.schedule_damage(key, tick + delay, context, target, base)
            self.event('phase7f1_controlled_fixture', guid=target.guid, unit_id=4039,
                hp=1226, development_only=True, organic_attack=False, spell_id=context.spell_id)
        if self.proof_start is not None:
            state = engine.snapshot()
            key = '%s-%s' % (state['target']['health'], len(state['results']))
            if key not in self.proof_states:
                self.save('damage-state-%s.json' % key, dict(tick=tick, state=state, masks=masks))
                self.proof_states.add(key)
            if tick >= self.proof_start + 17000:
                self.save('damage-final.json', dict(tick=tick, state=state, masks=masks,
                    masks_unchanged=self.masks == masks, lifecycle=world.lifecycle.snapshot()))

    def poll(self):
        result = super().poll()
        session = self.sessions.current
        if (self.proof_start is not None and session and session.gameplay
                and session.startup.total_tick >= self.proof_start + 18000):
            self.event('phase7f1_proof_complete', controlled_instrumentation=True, organic_attack=False)
            return 'post_reply_observation_complete'
        return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--prove-direct-damage', action='store_true', required=True)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(OUT / 'private') and not out.exists()
    assets = MapperAssets(OUT.parent / 'phase7c9-collision-replication/private/maps')
    bridge = GuestBridge('127.0.0.1:16384')
    factory = lambda hall, emit, save: DamageProofGateway('192.168.1.42', 22105,
        hall, emit, save, 'move', assets)
    raise SystemExit(hall_server.run('192.168.1.42', 22104, out, 600, 600, 'live-client',
        account_avatar=True, become_player=True, hall_bootstrap=True,
        persistent=(GuestRepository(database_url()), bridge), practice=True,
        match=('handoff', 22105), combat_factory=factory))
