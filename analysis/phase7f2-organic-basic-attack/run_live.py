"""Place and observe one fixture; attacks must arrive from the original UI."""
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


class AttackProofGateway(CombatGateway):
    def __init__(self, *args, **kwargs):
        self.fixture_tick = None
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
        if self.fixture_tick is None and tick >= 15000:
            if (movement.direction is not None or movement.last_input_ms is None
                    or time.monotonic_ns() // 1000000 - movement.last_input_ms < 1500):
                return
            x, z = movement.x + 24, movement.z
            if not self.mapper_assets.grid(1, 0).clear(x, z):
                return
            if any(h.guid != movement.unit_guid and math.hypot(h.x - x, h.z - z) <= 110
                   for h in engine.heroes.values()):
                return
            hero = engine.heroes[movement.unit_guid]
            if (hero.unit_id, hero.current_atk1, hero.layer) != (1001, 100101, 0):
                return
            target = engine.create_target(engine.context(movement.unit_guid), x, z, hero.orientation)
            self.fixture_tick = tick
            self.event('phase7f2_fixture', guid=target.guid, unit_id=4039, hp=1226,
                       controlled_placement=True, attack_injected=False)
        if self.fixture_tick is not None:
            state = engine.snapshot()
            key = '%s-%s' % (state['target']['health'], len(state['attacks']['results']))
            if key not in self.proof_states:
                self.save('attack-state-%s.json' % key, dict(tick=tick, state=state, masks=masks))
                self.proof_states.add(key)
            if state['target']['is_dead'] and tick >= state['target']['death_tick'] + 6000:
                self.save('attack-final.json', dict(tick=tick, state=state, masks=masks,
                    masks_unchanged=self.masks == masks, lifecycle=world.lifecycle.snapshot()))

    def poll(self):
        result = super().poll()
        session = self.sessions.current
        if self.fixture_tick is not None and session and session.gameplay:
            target = session.startup.world.combat.target
            if target.is_dead and session.startup.total_tick >= target.death_tick + 6500:
                self.event('phase7f2_proof_complete', injected_damage=False)
                return 'post_reply_observation_complete'
        return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--prove-organic-attack', action='store_true', required=True)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(OUT / 'private') and not out.exists()
    assets = MapperAssets(OUT.parent / 'phase7c9-collision-replication/private/maps')
    bridge = GuestBridge('127.0.0.1:16384')
    factory = lambda hall, emit, save: AttackProofGateway('192.168.1.42', 22105,
        hall, emit, save, 'move', assets)
    raise SystemExit(hall_server.run('192.168.1.42', 22104, out, 600, 600, 'live-client',
        account_avatar=True, become_player=True, hall_bootstrap=True,
        persistent=(GuestRepository(database_url()), bridge), practice=True,
        match=('handoff', 22105), combat_factory=factory))
