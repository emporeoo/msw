"""One original-client live run for Phase 7G-2B inside the stock 180 s boundary.

Starts the ordinary development hall gateway (22104) and one combat gateway
(22105) on the map's stock capture boundary, records the server-side match
journal and hero economy state, and captures a screenshot plus the client runtime
log at each economy milestone. It widens nothing: the combat gateway keeps its
inherited 180 s stop.

Run (device staged, PostgreSQL started):
  .venv\\Scripts\\python.exe analysis/phase7g2b-economy-leveling/run_live.py \
      --out analysis/phase7g2b-economy-leveling/private/live1
"""
import argparse
from pathlib import Path
import subprocess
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

DEVICE = '127.0.0.1:16384'
RUNTIME = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt'
MILESTONES = ((39000, 'first-salary'), (89000, 'level-2'), (161000, 'level-3'))


def capture(folder, label):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / (label + '.png')).open('wb') as stream:
        subprocess.run(['adb', '-s', DEVICE, 'exec-out', 'screencap', '-p'], stdout=stream,
                       stderr=subprocess.PIPE, timeout=30)
    subprocess.run(['adb', '-s', DEVICE, 'pull', RUNTIME, str(folder / (label + '-runtime.txt'))],
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60)


class EconomyProofGateway(CombatGateway):
    """Records the economy milestones; the stop boundary is inherited unchanged."""

    def __init__(self, *args, **kwargs):
        self.milestones = []
        self.seen = set()
        self.folder = None
        super().__init__(*args, **kwargs)

    def poll(self):
        session = self.sessions.current
        if session is not None and session.startup is not None and session.startup.world is not None:
            combat = session.startup.world.combat
            if combat is not None and not combat.closed:
                tick = session.startup.total_tick
                for due, label in MILESTONES:
                    if tick >= due and label not in self.seen:
                        self.seen.add(label)
                        hero = combat.heroes.get(session.movement.unit_guid)
                        record = dict(label=label, due_ms=due, total_tick=tick,
                                      frame_index=session.gameplay.loop.frame_index,
                                      gold=None if hero is None else hero.gold,
                                      total_gold=None if hero is None else hero.total_gold,
                                      exp=None if hero is None else hero.exp,
                                      level=None if hero is None else hero.level,
                                      average_level=combat.economy.hero_average_level,
                                      salary_phases=combat.economy.salary_phases,
                                      level_ups=combat.economy.level_ups,
                                      journal=len(combat.runtime.journal) if combat.runtime else 0)
                        self.milestones.append(record)
                        self.save('milestone-%s.json' % label, record)
                        if self.folder is not None:
                            capture(self.folder, label)
        return super().poll()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(OUT / 'private') and not out.exists()
    assets = MapperAssets(OUT.parent / 'phase7c9-collision-replication/private/maps')
    bridge = GuestBridge('127.0.0.1:16384')
    gateway_ref = {}

    def factory(hall, emit, save):
        gateway = EconomyProofGateway('192.168.1.42', 22105, hall, emit, save, 'move', assets)
        gateway.folder = out
        gateway_ref['gateway'] = gateway
        return gateway

    started = time.monotonic()
    code = hall_server.run('192.168.1.42', 22104, out, 420, 420, 'live-client',
                           account_avatar=True, become_player=True, hall_bootstrap=True,
                           persistent=(GuestRepository(database_url()), bridge), practice=True,
                           match=('handoff', 22105), combat_factory=factory)
    gateway = gateway_ref.get('gateway')
    summary = dict(exit=code, wall_seconds=round(time.monotonic() - started, 1),
                   milestones=[] if gateway is None else gateway.milestones,
                   stop_reason=None if gateway is None else gateway.stop_reason)
    (out / 'live_summary.json').write_text(__import__('json').dumps(summary, indent=2) + '\n')
    print(summary)
    raise SystemExit(0)
