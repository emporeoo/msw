"""Run the proven hall allocation with a separate bounded combat gateway."""
import argparse
import ipaddress
from pathlib import Path

from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import GuestBridge
from server.persistence.db import database_url, migrate
from server.persistence.guests import GuestRepository
from .gateway import CombatGateway
from .mapper import MapperAssets

ROOT = Path(__file__).resolve().parents[2]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--bind', required=True)
    cli.add_argument('--port', type=int, default=22104)
    cli.add_argument('--combat-port', type=int, default=22105)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--project-guest-device', required=True)
    cli.add_argument('--stage', choices=('connect', 'session', 'observe', 'bootstrap', 'select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'), default='connect')
    cli.add_argument('--duration', type=float, default=3600)
    cli.add_argument('--observation', type=float, default=900)
    cli.add_argument('--mapper-assets', type=Path)
    cli.add_argument('--waves', action='store_true', help='enable the source first wave (24 soldiers, one pass)')
    cli.add_argument('--tower-levels', action='store_true', help='enable source map-unit tower level scaling')
    cli.add_argument('--kits', action='store_true', help='enable the 7K-1A shared spell core (learning, recall)')
    cli.add_argument('--wave-schedule', choices=('first', 'continuous'), default='first',
                     help='continuous requires --waves; first preserves the accepted one-pass schedule')
    args = cli.parse_args()
    if args.wave_schedule == 'continuous' and not args.waves:
        cli.error('--wave-schedule continuous requires --waves')
    address = ipaddress.IPv4Address(args.bind)
    if not address.is_private:
        cli.error('bind must be private LAN or loopback')
    if not (1 <= args.port <= 65535 and 1 <= args.combat_port <= 65535 and args.port != args.combat_port
            and 0 < args.duration <= 3600 and 0 < args.observation <= 900):
        cli.error('invalid ports or bounded observation duration')
    out = args.out.resolve()
    roots = [ROOT / ('analysis/' + phase + '/private') for phase in
             ('phase7j2-continuous-waves', 'phase7j1-first-wave', 'phase7b-combat-login', 'phase7c1-battle-bootstrap', 'phase7c2-hero-select', 'phase7c3-hero-confirm', 'phase7c4-loading-boundary', 'phase7c5-map-init-boundary', 'phase7c6-startup-map-init', 'phase7c7-pre228-startup', 'phase7c8-sync', 'phase7c9-collision-replication')]
    if not any(out.is_relative_to(private) and out != private for private in roots):
        cli.error('out must be a new directory inside Phase 7B or 7C private evidence')
    if args.stage == 'move' and args.mapper_assets is None:
        cli.error('--stage move requires verified --mapper-assets')
    if args.waves and args.stage != 'move':
        cli.error('--waves requires --stage move')
    if args.tower_levels and args.stage != 'move':
        cli.error('--tower-levels requires --stage move')
    if args.kits and args.stage != 'move':
        cli.error('--kits requires --stage move')
    assets = MapperAssets(args.mapper_assets) if args.mapper_assets is not None else None
    dsn = database_url()
    migrate(dsn)
    bridge = GuestBridge(args.project_guest_device)
    def factory(hall, emit, save):
        hall.waves_enabled = args.waves
        hall.wave_schedule = args.wave_schedule
        hall.tower_levels_enabled = args.tower_levels
        hall.kits_enabled = args.kits
        return CombatGateway(str(address), args.combat_port, hall, emit, save, args.stage, assets)
    return hall_server.run(str(address), args.port, out, args.duration, args.observation, 'live-client',
        account_avatar=True, become_player=True, hall_bootstrap=True,
        persistent=(GuestRepository(dsn), bridge), practice=True, match=('handoff', args.combat_port),
        combat_factory=factory)


if __name__ == '__main__':
    raise SystemExit(main())
