"""7K-1A live driver: committed gateways with the default-off --kits core enabled."""
import argparse
import json
from pathlib import Path
import sys

PHASE=Path(__file__).resolve().parents[1]
ROOT=PHASE.parents[1]
sys.path.insert(0,str(ROOT))
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.mapper import MapperAssets
from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import CREDENTIAL_PATH,GuestBridge
from server.persistence.db import database_url
from server.persistence.guests import GuestRepository,credential_hash
import hashlib
import os
import subprocess


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True)
    parser.add_argument('--session',required=True)
    parser.add_argument('--bind',default='192.168.1.42')
    args=parser.parse_args()
    out=(PHASE/'private'/args.out).resolve()
    assert out.is_relative_to(PHASE/'private') and not out.exists()
    before=json.loads((PHASE/'private'/args.session/'documents-before.json').read_text())
    bridge=GuestBridge.__new__(GuestBridge)
    bridge.device='127.0.0.1:16384'
    raw=bridge.adb('shell','cat',CREDENTIAL_PATH).stdout
    assert hashlib.sha256(raw).hexdigest()==before['project-guest-v1']
    bridge.credential=raw.decode('ascii')
    bridge.digest=credential_hash(bridge.credential)
    assets=MapperAssets(ROOT/'analysis/phase7c9-collision-replication/private/maps')
    class CaptureGateway(CombatGateway):
        def poll(self):
            if (out/'STOP').exists():return 'post_reply_observation_complete'
            return super().poll()
    def factory(hall,emit,save):
        hall.kits_enabled=True
        return CaptureGateway(args.bind,22105,hall,emit,save,'move',assets)
    watcher_log=(out.parent/(out.name+'-watcher.txt')).open('x')
    watcher=subprocess.Popen([sys.executable,str(PHASE/'live/guest_proofs.py'),str(out),
        (PHASE/'private'/args.session/'epoch.txt').read_text().strip()],
        env=dict(os.environ,PHASE7K0_SESSION=args.session),stdout=watcher_log,stderr=watcher_log,
        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        return hall_server.run(args.bind,22104,out,3600,900,'live-client',account_avatar=True,
            become_player=True,hall_bootstrap=True,persistent=(GuestRepository(database_url()),bridge),
            practice=True,match=('handoff',22105),combat_factory=factory)
    finally:
        if watcher.poll() is None:
            watcher.terminate()
            watcher.wait(10)
        watcher_log.close()


if __name__=='__main__':raise SystemExit(main())
