"""First-wave match on the retained static map, without client simulation."""
import importlib.util
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('j1_tower_fixture',
    ROOT / 'analysis/phase7i1-tower-combat/fixture.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
_assets = None


def full_match(*, enabled=True):
    global _assets
    from server.combat_gateway.mapper import MapperAssets
    from server.combat_gateway.movement import Movement
    if _assets is None:
        _assets = MapperAssets(ROOT / 'analysis/phase7c9-collision-replication/private/maps')
    combat, runtime = prior.full_match()
    combat.towers.buildings.guids = combat.guids
    if enabled:
        combat.enable_waves()
    hero = combat.heroes[11]
    movement = Movement(hero.guid, hero.actor_guid, hero.x, hero.z, 36)
    combat.attacks.bind_owner(movement)
    runtime.register_lane(movement, hero.faction, assets=_assets)
    return combat, runtime


def drive(runtime, until):
    frame = runtime.loop.frame_index
    while runtime.total_tick < until:
        frame += 1
        runtime.advance_to(frame * 1000 // 15)
