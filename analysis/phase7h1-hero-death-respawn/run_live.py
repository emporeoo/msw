"""Opt-in controlled hero-death and respawn proof against one original retained client.

Bounded and honest by construction: the driver only *schedules* two source-backed
type-7 damage events on the match clock through the production ``CombatDamage`` entry
point. It never writes HP, dead, reborn or position state, never fires a fabricated
result packet and never moves the clock. Everything after the lethal hit is production
code.

Run (owner-attended, emulator already reachable):

    .venv\\Scripts\\python.exe analysis/phase7h1-hero-death-respawn/run_live.py \
        --prove-hero-death --out analysis/phase7h1-hero-death-respawn/private/live/attempt-1.json

The original client must log in with the retained project guest and enter the ordinary
practice match; the driver then kills one existing enemy computer hero (GUID 16) and
waits for the source 8 s countdown to respawn it at the faction well.

Review F9: the events fire once the idle human stands within ``NEAR_RADIUS`` of the victim
(so the kill and the reborn at the adjacent well are on screen), or at ``FALLBACK_TICK``
for receipt-only evidence. A screenshot and the client runtime log are captured on a
background thread at each stage, so the gateway loop is never blocked by ADB.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import threading
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway import hero_lifecycle
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.mapper import MapperAssets
from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import CREDENTIAL_PATH, GuestBridge
from server.persistence.db import database_url
from server.persistence.guests import GuestRepository, credential_hash

VICTIM = 16
START_TICK = 15000
NON_LETHAL = 500
PROOF_WINDOW_MS = 22000
NEAR_RADIUS = 450
FALLBACK_TICK = 110000
DEVICE = '127.0.0.1:16384'
RUNTIME_LOG = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt'
# (label, ms after the controlled schedule): probe hit at +1000, lethal at +4000,
# reborn registered for 8000 ms, so the victim is back by about +12500.
CAPTURES = (('fire', 0), ('probe', 1600), ('dead', 4700), ('dead-late', 9000),
            ('reborn', 13500), ('final', 20000))


def capture(folder, label):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / (label + '.png')).open('wb') as stream:
        subprocess.run(['adb', '-s', DEVICE, 'exec-out', 'screencap', '-p'], stdout=stream,
                       stderr=subprocess.PIPE, timeout=30)
    subprocess.run(['adb', '-s', DEVICE, 'pull', RUNTIME_LOG, str(folder / (label + '-runtime.txt'))],
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60)


class HeroDeathProofGateway(CombatGateway):
    def __init__(self, *args, **kwargs):
        self.proof_start = None
        self.proof_states = set()
        self.masks = None
        self.events = []
        self.folder = None
        self.captured = set()
        self.fire = None
        super().__init__(*args, **kwargs)

    def _capture(self, label, tick):
        if label in self.captured or self.folder is None:
            return
        self.captured.add(label)
        self.save('capture-%s.json' % label, dict(label=label, tick=tick, wall=time.time()))
        threading.Thread(target=capture, args=(self.folder, label), daemon=True).start()

    def update_gameplay(self):
        super().update_gameplay()
        session = self.sessions.current
        if session is None or session.startup is None or session.startup.world is None:
            return
        world = session.startup.world
        engine = world.combat
        if engine is None or session.gameplay is None:
            return
        movement = session.gameplay.movement
        tick = session.startup.total_tick
        masks = {str(key): hashlib.sha256(grid.cells).hexdigest()
                 for key, grid in self.mapper_assets.grids.items()}
        if self.masks is None:
            self.masks = masks
        assert self.masks == masks
        if self.proof_start is None and tick >= START_TICK:
            if (movement.direction is not None or movement.last_input_ms is None
                    or time.monotonic_ns() // 1000000 - movement.last_input_ms < 1500):
                return
            victim = engine.hero_victim(VICTIM)
            human = engine.heroes[movement.unit_guid]
            distance = math.hypot(human.x - victim.x, human.z - victim.z)
            if distance > NEAR_RADIUS and tick < FALLBACK_TICK:
                return
            context = engine.context(movement.unit_guid)
            self.proof_start = tick
            self.fire = dict(tick=tick, reason='near_victim' if distance <= NEAR_RADIUS else 'fallback',
                             distance=round(distance, 2), human=[human.x, human.z],
                             victim=[victim.x, victim.z])
            self.save('fire.json', self.fire)
            engine.schedule_hero_damage('probe', tick + 1000, context, victim, NON_LETHAL)
            engine.schedule_hero_damage('lethal', tick + 4000, context, victim,
                                        int(victim.health))
            self.event('phase7h1_controlled_hero_damage', victim=VICTIM,
                       victim_unit_id=victim.unit_id, victim_faction=victim.faction,
                       victim_level=victim.level, victim_health=victim.health,
                       victim_position=[victim.x, victim.z], start_tick=tick,
                       non_lethal=NON_LETHAL, lethal_delay_ms=4000,
                       controlled_instrumentation=True, organic_attack=False,
                       writes_state=False)
        if self.proof_start is not None:
            for label, offset in CAPTURES:
                if tick >= self.proof_start + offset:
                    self._capture(label, tick)
            state = engine.snapshot()
            key = (state['target'] is None, len(state['deaths']), tuple(sorted(state['reborn'])))
            if key not in self.proof_states:
                self.proof_states.add(key)
                self.save('hero-state-%s.json' % '-'.join(str(part) for part in key),
                          dict(tick=tick, state=state, masks=masks,
                               victim=dict(health=engine.heroes[VICTIM].health,
                                           is_dead=engine.heroes[VICTIM].is_dead,
                                           status=engine.heroes[VICTIM].status,
                                           x=engine.heroes[VICTIM].x,
                                           z=engine.heroes[VICTIM].z,
                                           level=engine.heroes[VICTIM].level)))
            if tick >= self.proof_start + PROOF_WINDOW_MS:
                victim = engine.heroes[VICTIM]
                self.save('hero-final.json', dict(tick=tick, state=state, masks=masks,
                    masks_unchanged=self.masks == masks,
                    victim=dict(health=victim.health, max_health=victim.max_health,
                                mana=victim.mana, is_dead=victim.is_dead, status=victim.status,
                                x=victim.x, z=victim.z, level=victim.level),
                    expected_well=list(hero_lifecycle.well_position(victim.faction)),
                    attacker=dict(guid=movement.unit_guid, gold=engine.heroes[movement.unit_guid].gold,
                                  exp=engine.heroes[movement.unit_guid].exp,
                                  kill_count=engine.heroes[movement.unit_guid].kill_count),
                    lifecycle=world.lifecycle.snapshot()))

    def poll(self):
        result = super().poll()
        session = self.sessions.current
        if (self.proof_start is not None and session and session.gameplay
                and session.startup.total_tick >= self.proof_start + PROOF_WINDOW_MS + 1000):
            self.event('phase7h1_proof_complete', controlled_instrumentation=True,
                       organic_attack=False)
            return 'post_reply_observation_complete'
        return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--prove-hero-death', action='store_true', required=True)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(OUT / 'private/live') and not out.exists()
    assets = MapperAssets(OUT.parent / 'phase7c9-collision-replication/private/maps')
    # Review F9: the retained guest only (never a new credential), as the accepted 7G-2B
    # continuation driver does; and the guest-proof watcher the hall gateway waits for.
    client0 = OUT / 'private/client0'
    bridge = GuestBridge.__new__(GuestBridge)
    bridge.device = DEVICE
    raw = bridge.adb('shell', 'cat', CREDENTIAL_PATH).stdout
    before = json.loads((client0 / 'documents-before.json').read_text())
    if hashlib.sha256(raw).hexdigest() != before['project-guest-v1']:
        raise SystemExit('retained guest differs from the backup; no new credential is created')
    bridge.credential = raw.decode('ascii')
    bridge.digest = credential_hash(bridge.credential)
    epoch = (client0 / 'epoch.txt').read_text().strip()
    watcher_log = (OUT / 'private/live' / (out.name + '-watcher.txt')).open('x')
    watcher = subprocess.Popen([sys.executable, str(OUT / 'live/guest_proofs.py'), str(out), epoch],
                               stdout=watcher_log, stderr=watcher_log,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    gateway_ref = {}

    def factory(hall, emit, save):
        gateway = HeroDeathProofGateway('192.168.1.42', 22105, hall, emit, save, 'move', assets)
        gateway.folder = out
        gateway_ref['gateway'] = gateway
        return gateway

    started = time.monotonic()
    try:
        code = hall_server.run('192.168.1.42', 22104, out, 600, 600, 'live-client',
            account_avatar=True, become_player=True, hall_bootstrap=True,
            persistent=(GuestRepository(database_url()), bridge), practice=True,
            match=('handoff', 22105), combat_factory=factory)
    finally:
        if watcher.poll() is None:
            watcher.terminate()
            watcher.wait(10)
        watcher_log.close()
    gateway = gateway_ref.get('gateway')
    summary = dict(exit=code, watcher_exit=watcher.returncode,
                   wall_seconds=round(time.monotonic() - started, 1),
                   fire=None if gateway is None else gateway.fire,
                   captures=[] if gateway is None else sorted(gateway.captured),
                   stop_reason=None if gateway is None else getattr(gateway, 'stop_reason', None))
    (out / 'live_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(summary)
    raise SystemExit(code)
