"""One bounded dev-controlled obstacle proof, with one or two retained guests."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.dynamic_obstacles import DynamicMapperAssets
from server.combat_gateway.paired_match import PairedMatch
from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import GuestBridge
from server.persistence.db import database_url, migrate
from server.persistence.guests import GuestRepository
from live_control import LiveControl, ProofGateway


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--clients', type=int, choices=(1, 2), required=True)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    run = args.out.resolve()
    assert run.is_relative_to(OUT / 'private') and not run.exists()
    assets = DynamicMapperAssets(OUT / 'private/maps')
    shared = PairedMatch() if args.clients == 2 else None
    dsn = database_url()
    migrate(dsn)
    bridges = [GuestBridge('127.0.0.1:%d' % (16384 + index * 32)) for index in range(args.clients)]
    assert len({bridge.digest for bridge in bridges}) == args.clients
    run.mkdir()
    control = LiveControl(run, assets)

    def serve(index):
        combat_port = 22105 + index * 10
        factory = lambda hall, emit, save: ProofGateway('192.168.1.42', combat_port,
            hall, emit, save, 'move', assets, control=control)
        return hall_server.run('192.168.1.42', 22104 + index * 10,
            run / ('client%d' % index), 1800, 900, 'live-client',
            account_avatar=True, become_player=True, hall_bootstrap=True,
            persistent=(GuestRepository(dsn), bridges[index]), practice=True,
            match=('handoff', combat_port), combat_factory=factory,
            player_entity_id=PairedMatch.entity_ids[index], shared_match=shared)

    with ThreadPoolExecutor(max_workers=args.clients) as executor:
        result = list(executor.map(serve, range(args.clients)))
    raise SystemExit(max(result))
