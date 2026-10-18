"""Owner-attended guest rehearsal or stock-window economy proof; no identity changes."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from queue import Queue
import subprocess
import sys
from threading import Thread
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PHASE = OUT.parent
sys.path.insert(0, str(ROOT))
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.mapper import MapperAssets
from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import GuestBridge, CREDENTIAL_PATH
from server.persistence.db import database_url
from server.persistence.guests import GuestRepository, credential_hash

DEVICE = '127.0.0.1:16384'
RUNTIME_LOG = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt'
OPS = {235, 366, 262, 255, 256, 261, 92}
MILESTONES = ((38000, 'before-salary'), (39000, 'first-salary'),
              (89000, 'level-2'), (161000, 'level-3'))


def capture(folder, label):
    with (folder / (label + '.png')).open('xb') as stream:
        subprocess.run(['adb', '-s', DEVICE, 'exec-out', 'screencap', '-p'],
                       stdout=stream, stderr=subprocess.PIPE, check=True, timeout=20)
    target = folder / (label + '-runtime.txt')
    if target.exists():
        raise ValueError('capture file already exists')
    subprocess.run(['adb', '-s', DEVICE, 'pull', RUNTIME_LOG, str(target)],
                   capture_output=True, check=True, timeout=20)


class CaptureWorker:
    def __init__(self, folder, capture_function=capture):
        self.folder = folder
        self.capture = capture_function
        self.queue = Queue(maxsize=8)
        self.results = []
        self.thread = Thread(target=self.run, name='economy-capture', daemon=True)
        self.thread.start()

    def submit(self, label, state):
        self.queue.put_nowait((label, deepcopy(state)))

    def run(self):
        while True:
            item = self.queue.get()
            if item is None:
                self.queue.task_done()
                return
            label, state = item
            result = dict(label=label, server_state=state,
                          capture_started_utc=datetime.now(timezone.utc).isoformat(),
                          capture_started_monotonic_ms=time.monotonic_ns() // 1000000)
            try:
                self.capture(self.folder, label)
                result['captured'] = True
            except Exception as error:
                result.update(captured=False, error=type(error).__name__)
            result['capture_finished_monotonic_ms'] = time.monotonic_ns() // 1000000
            try:
                with (self.folder / ('observation-' + label + '.json')).open('x') as stream:
                    json.dump(result, stream, indent=2)
                    stream.write('\n')
            except Exception as error:
                result.update(captured=False, record_write_error=type(error).__name__)
            self.results.append(result)
            self.queue.task_done()

    def close(self):
        self.queue.put(None)
        self.thread.join(55)
        if self.thread.is_alive():
            raise ValueError('capture worker did not finish within bounded cleanup')


class ProofGateway(CombatGateway):
    def __init__(self, *args, mode, folder, worker, watcher, **kwargs):
        super().__init__(*args, **kwargs)
        self.mode, self.folder, self.worker, self.watcher = mode, folder, worker, watcher
        self.milestones = []
        self.delivered = []
        self.guest_ready_at = None

    def send_local(self, name, frame):
        super().send_local(name, frame)
        if name in ('NotifyTickTimeSync', 'NotifyAllUnitSalaryExp', 'NotifyUnitLevel',
                    'NotifyUnitHealth', 'NotifyUnitMana', 'NotifyCombineUnitMod', 'NotifySpellLvState'):
            session = self.sessions.current
            self.delivered.append(dict(name=name, hex=frame.encode().hex(),
                tick=session.startup.total_tick if session and session.startup else None,
                sent_monotonic_ms=time.monotonic_ns() // 1000000))

    def poll(self):
        result = super().poll()
        if result:
            return result
        if self.watcher is not None and self.watcher.poll() not in (None, 0):
            return 'guest_proof_failed'
        if self.mode == 'guest':
            if (self.folder / 'guest-online.json').exists():
                if self.guest_ready_at is None:
                    self.guest_ready_at = time.monotonic()
                    self.worker.submit('guest-hall', dict(guest_only=True))
                if time.monotonic() - self.guest_ready_at >= 5:
                    return 'guest_prerequisite_ready'
            return None
        session = self.sessions.current
        if session is None or session.startup is None or session.startup.world is None:
            return None
        combat = session.startup.world.combat
        if combat is None or combat.closed:
            return None
        with combat.lock:
            tick = session.startup.total_tick
            for due, label in MILESTONES:
                if tick < due or label in self.milestones:
                    continue
                hero = combat.heroes[session.gameplay.movement.unit_guid]
                state = dict(due=due, tick=tick, clock_origin_ms=combat.runtime.start_ms,
                    snapshot_monotonic_ms=time.monotonic_ns() // 1000000,
                    hero={key: getattr(hero, key) for key in ('guid', 'level', 'gold', 'total_gold',
                          'exp', 'total_exp', 'health', 'max_health', 'mana', 'spell_point')},
                    salary_phases=combat.economy.salary_phases, delivered=deepcopy(self.delivered),
                    journal=[dict(frame=frame, scope=scope, name=name, hex=packet.encode().hex())
                             for frame, scope, name, packet in combat.runtime.journal])
                self.worker.submit(label, state)
                self.milestones.append(label)
        return None


def retained_bridge(session):
    bridge = GuestBridge.__new__(GuestBridge)
    bridge.device = DEVICE
    before = json.loads((PHASE / 'private/continuation' / ('device-' + session)
                         / 'documents-before.json').read_text())
    raw = bridge.adb('shell', 'cat', CREDENTIAL_PATH).stdout
    if hashlib.sha256(raw).hexdigest() != before['project-guest-v1']:
        raise ValueError('retained guest differs; no new credential is created')
    bridge.credential = raw.decode('ascii')
    bridge.digest = credential_hash(bridge.credential)
    return bridge


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--mode', choices=('guest', 'economy'), required=True)
    cli.add_argument('--session', required=True)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(PHASE / 'private/continuation') and not out.exists()
    assert args.session.isalnum() or all(c.isalnum() or c == '-' for c in args.session)
    if args.mode == 'economy':
        prerequisite = json.loads((OUT / 'guest_prerequisite.json').read_text())
        assert prerequisite['passed'], 'guest-only prerequisite is mandatory'
    folder = PHASE / 'private/continuation' / ('device-' + args.session)
    epoch = (folder / 'epoch.txt').read_text().strip()
    bridge = retained_bridge(args.session)
    watcher_log = (PHASE / 'private/continuation' / (out.name + '-watcher.txt')).open('x')
    watcher = subprocess.Popen([sys.executable, str(OUT / 'guest_proofs.py'), str(out), epoch],
        stdout=watcher_log, stderr=watcher_log, creationflags=subprocess.CREATE_NO_WINDOW)
    holder = {}

    def factory(hall, emit, save):
        worker = CaptureWorker(out)
        gateway = ProofGateway('192.168.1.42', 22105, hall, emit, save, 'move',
            MapperAssets(ROOT / 'analysis/phase7c9-collision-replication/private/maps'),
            mode=args.mode, folder=out, worker=worker, watcher=watcher)
        holder.update(worker=worker, gateway=gateway)
        return gateway

    try:
        code = hall_server.run('192.168.1.42', 22104, out, 420, 420, 'live-client',
            account_avatar=True, become_player=True, hall_bootstrap=True,
            persistent=(GuestRepository(database_url()), bridge), practice=True,
            match=('handoff', 22105), combat_factory=factory)
    finally:
        if watcher.poll() is None:
            watcher.terminate()
            watcher.wait(10)
        watcher_log.close()
        if 'worker' in holder:
            holder['worker'].close()
    summary = dict(mode=args.mode, hall_exit=code, watcher_exit=watcher.returncode,
        milestones=holder['gateway'].milestones,
        observations=[dict(label=row['label'], captured=row['captured']) for row in holder['worker'].results])
    (out / 'driver_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))
    return 0 if code == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
