"""Run exactly two independently authenticated development clients in one PvE match."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ipaddress
from pathlib import Path

from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import GuestBridge
from server.persistence.db import database_url, migrate
from server.persistence.guests import GuestRepository
from .gateway import CombatGateway
from .mapper import MapperAssets
from .paired_match import PairedMatch

ROOT = Path(__file__).resolve().parents[2]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--bind',required=True)
    cli.add_argument('--devices',nargs=2,required=True)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--mapper-assets',type=Path,required=True)
    args = cli.parse_args()
    address = ipaddress.IPv4Address(args.bind)
    out = args.out.resolve()
    private_roots = [ROOT / 'analysis' / phase / 'private' for phase in
                     ('phase7c9-collision-replication', 'phase7d1-dynamic-collision')]
    if not address.is_private or len(set(args.devices)) != 2:
        cli.error('two distinct development devices and a private bind address are required')
    if not any(out.is_relative_to(root) and out != root for root in private_roots) or out.exists():
        cli.error('out must be a fresh collision-phase private attempt directory')
    assets = MapperAssets(args.mapper_assets)
    shared = PairedMatch()
    dsn = database_url()
    migrate(dsn)
    bridges = [GuestBridge(device) for device in args.devices]
    if bridges[0].digest == bridges[1].digest:
        cli.error('independent guest credentials are required; cloning a guest is forbidden')
    out.mkdir()

    def serve(index):
        combat_port = 22105+index*10
        factory = lambda hall,emit,save: CombatGateway(str(address),combat_port,hall,emit,save,'move',assets)
        return hall_server.run(str(address),22104+index*10,out/('client%d'%index),3600,900,
            'live-client',account_avatar=True,become_player=True,hall_bootstrap=True,
            persistent=(GuestRepository(dsn),bridges[index]),practice=True,match=('handoff',combat_port),
            combat_factory=factory,player_entity_id=shared.entity_ids[index],shared_match=shared)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(serve,range(2)))
    return max(results)


if __name__ == '__main__':
    raise SystemExit(main())
