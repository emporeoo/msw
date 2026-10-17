"""Observe the original surrender/results/re-queue flow without initiating gameplay."""
import argparse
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


class MatchEndProofGateway(CombatGateway):
    def __init__(self, *args, **kwargs):
        self.proof_refs = []
        self.proof_keys = set()
        self.proof_done = False
        super().__init__(*args, **kwargs)

    def event(self, name, **values):
        result = super().event(name, **values)
        if name in ('match_game_over', 'match_shutdown'):
            self.save('match-%s-%s.json' % (len(self.proof_refs), name), values)
        return result

    def update_gameplay(self):
        session = self.sessions.current
        generation = self.hall.allocations.generation
        if session and session.gameplay and generation not in self.proof_keys:
            # The outer 1800-second proof bound replaces the inherited three-minute capture boundary.
            self.stop_at = time.monotonic() + 1800
            world = session.startup.world
            engine, end = world.combat, session.gameplay.match_end
            fresh = dict(generation=generation, map_guid=session.allocation.map_guid,
                combat=engine.snapshot(), lifecycle=world.lifecycle.snapshot(), match_end=end.snapshot(),
                cursors=[session.gameplay.combat_cursor, session.gameplay.lifecycle_cursor,
                         session.gameplay.match_end_cursor],
                fresh_objects=all(engine is not old[0] and engine.guids is not old[1] and end is not old[2]
                                  for old in self.proof_refs),
                old_objects_closed=all(old[0].closed and not old[0].heroes and not old[0].events
                    and not old[0].scheduled and not old[0].death_queue and old[2].closed
                    and not old[2].events and not old[2].votes for old in self.proof_refs),
                gameplay_injected=False)
            self.save('match-%s-fresh.json' % generation, fresh)
            self.proof_refs.append((engine, engine.guids, end))
            self.proof_keys.add(generation)
        super().update_gameplay()
        session = self.sessions.current
        if generation >= 2 and session and session.startup.total_tick >= 6000 and not self.proof_done:
            self.save('second-match-healthy.json', dict(generation=generation,
                gameplay=session.gameplay.snapshot(session), gateway_restarted=False))
            self.proof_done = True

    def poll(self):
        result = super().poll()
        if self.proof_done:
            return 'post_reply_observation_complete'
        return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(OUT / 'private') and not out.exists()
    assets = MapperAssets(OUT.parent / 'phase7c9-collision-replication/private/maps')
    bridge = GuestBridge('127.0.0.1:16384')
    factory = lambda hall, emit, save: MatchEndProofGateway('192.168.1.42', 22105,
        hall, emit, save, 'move', assets)
    raise SystemExit(hall_server.run('192.168.1.42', 22104, out, 1800, 1800, 'live-client',
        account_avatar=True, become_player=True, hall_bootstrap=True,
        persistent=(GuestRepository(database_url()), bridge), practice=True,
        match=('handoff', 22105), combat_factory=factory))
