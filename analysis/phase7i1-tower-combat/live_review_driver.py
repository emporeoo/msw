"""Phase 7I-1 review live driver: tower reception and the tower-kill record, client controls only.

A thin wrapper over the delivered ``live_driver.py`` (unmodified). The only difference is
the disclosed positioning fixture's offset: the human spawns ``--offset`` metres east of the
enemy tier-1 tower 24 (default 30, inside both the tower's attack area and Captain
America's melee reach of 25 + the tower's 15 model radius; review-2 uses 95, just outside
the 87 m attack area, and walks in with the client's own joystick). Only x/z of
the human change; no attack, damage, death, HP or position is injected after spawn.

Usage:
  .venv\\Scripts\\python.exe analysis/phase7i1-tower-combat/live_review_driver.py \\
      --out analysis/phase7i1-tower-combat/private/live/review-1 [--offset 30]
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
sys.path.insert(0, str(PHASE))
import live_driver  # noqa: E402  (delivered driver, reused unmodified)
from server.combat_gateway.static_world import StaticWorld, unit_frame  # noqa: E402


def install_review_fixture(out, offset):
    original = StaticWorld.create_heroes

    def create(world, session, hall):
        frames = original(world, session, hall)
        before = deepcopy(world.heroes)
        main = next(hero for hero in world.heroes if hero['guid'] == 11)
        from server.combat_gateway.static_world import DATA as STARTUP
        proto = next(p for p in STARTUP['buildings'] if p['unit_id'] == live_driver.ENEMY_TOWER_UNIT)
        tower = dict(guid=21 + STARTUP['buildings'].index(proto),
                     unit_id=live_driver.ENEMY_TOWER_UNIT,
                     x=round(float(proto['pos'][0]), 2), z=round(float(proto['pos'][2]), 2))
        main['x'], main['z'] = tower['x'] + offset, tower['z']
        with (out / 'position-fixture.json').open('x', encoding='utf-8') as stream:
            json.dump(dict(before=before, after=world.heroes, offset=offset,
                           changes='x/z only for the human; every unit identity, stat and '
                                   'tower is unchanged (review driver)',
                           tower=tower), stream, indent=2)
        records = iter(world.heroes)
        return [(name, unit_frame(next(records)) if name == 'NotifyCreateUnit' else frame)
                for name, frame in frames]

    StaticWorld.create_heroes = create
    return original


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--offset', type=float, default=30.0)
    args = cli.parse_args()
    out = args.out.resolve()
    # 15-40 spawns inside melee reach (review-1); up to 120 spawns outside the tower's
    # 87 m attack area so the client's intro camera cannot cost the hero before it walks in.
    if not 15.0 < args.offset < 120.0:
        raise ValueError('offset must keep the human near the enemy tier-1 tower')
    if not out.is_relative_to(PHASE / 'private/live') or out.exists():
        raise ValueError('fresh phase-local run required')
    # Route the delivered driver's ``--position-fixture`` through the review offset.
    live_driver.install_fixture = lambda target: install_review_fixture(target, args.offset)
    sys.argv = [sys.argv[0], '--out', str(out), '--position-fixture']
    return live_driver.main()


if __name__ == '__main__':
    raise SystemExit(main())
