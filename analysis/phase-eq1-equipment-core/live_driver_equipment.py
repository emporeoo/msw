"""EQ-1 original-client capture; explicit initial position/gold and one stationary 4039 fixture."""
import argparse
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

PHASE=Path(__file__).resolve().parent
ROOT=PHASE.parents[1]
sys.path.insert(0,str(ROOT))
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.mapper import MapperAssets
from server.combat_gateway.static_world import StaticWorld,unit_frame,DATA
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.hero_select import notify_frame
from server.dev_gateway import server as hall_server
from server.dev_gateway.guest_bridge import CREDENTIAL_PATH,GuestBridge
from server.persistence.db import database_url
from server.persistence.guests import GuestRepository,credential_hash


def install_fixture(out):
    original_heroes, original_combat = StaticWorld.create_heroes, StaticWorld.init_combat
    def heroes(world, session, hall):
        frames = original_heroes(world, session, hall)
        for hero in world.heroes:
            if hero['guid'] == 11:
                hero['x'], hero['z'] = -350., -450.
        records = iter(world.heroes)
        return [(name, unit_frame(next(records)) if name == 'NotifyCreateUnit' else frame)
                for name, frame in frames]
    def combat(world, session, hall, **kwargs):
        engine = original_combat(world, session, hall, **kwargs)
        if not getattr(engine, '_eq1_staged_gold', False):
            engine.heroes[11].gold = engine.heroes[11].total_gold = 1000.
            engine._eq1_staged_gold = True
        return engine
    StaticWorld.create_heroes, StaticWorld.init_combat = heroes, combat
    return original_heroes, original_combat


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True)
    args=cli.parse_args()
    out=args.out.resolve()
    if not out.is_relative_to(PHASE/'private/live') or out.exists():
        raise ValueError('fresh phase-local evidence directory required')
    client=PHASE/'private/client0'
    bridge=GuestBridge.__new__(GuestBridge)
    bridge.device='127.0.0.1:16384'
    raw=bridge.adb('shell','cat',CREDENTIAL_PATH).stdout
    before=json.loads((client/'documents-before.json').read_text())
    if hashlib.sha256(raw).hexdigest()!=before['project-guest-v1']:
        raise ValueError('retained guest drift')
    bridge.credential=raw.decode('ascii')
    bridge.digest=credential_hash(bridge.credential)
    out.parent.mkdir(parents=True,exist_ok=True)
    watcher_log=(out.parent/(out.name+'-watcher.txt')).open('x')
    watcher=subprocess.Popen([sys.executable,str(PHASE/'live/guest_proofs.py'),str(out),
        (client/'epoch.txt').read_text().strip()],stdout=watcher_log,stderr=watcher_log,
        creationflags=subprocess.CREATE_NO_WINDOW)
    assets=MapperAssets(PHASE.parent/'phase7c9-collision-replication/private/maps')

    class Gateway(CombatGateway):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.last_state=None
        def update_gameplay(self):
            super().update_gameplay()
            session=self.sessions.current
            if session is None or session.startup is None or session.startup.world is None:
                return
            engine=session.startup.world.combat
            if engine is None:
                return
            if engine.tick >= 15000 and engine.target is None and not engine.game_over:
                hero = engine.heroes[11]
                engine.create_target(engine.context(11), hero.x + 24, hero.z, hero.orientation)
                self.event('eq1_stationary_target', unit_id=4039, hp=1226, attack_injected=False)
            state = dict(tick=engine.tick, combat=engine.snapshot(),
                equipment={str(g):engine.equipment.slots(g) for g in engine.heroes},
                attack=engine.heroes[11].attack_damage, armor=engine.heroes[11].armor,
                max_health=engine.heroes[11].max_health)
            key = (tuple(engine.equipment.slots(11)), engine.heroes[11].gold,
                   engine.heroes[11].attack_damage, len(engine.attacks.results))
            if key != self.last_state:
                self.last_state = key
                self.save('equipment-current.json', state)
                with (out/'equipment-states.jsonl').open('a') as stream:
                    stream.write(json.dumps(state)+'\n')
        def poll(self):
            if (out/'STOP').exists():
                return 'post_reply_observation_complete'
            if self.stop_reason=='gameplay_active':
                self.stop_at=time.monotonic()+14400
            return super().poll()

    def factory(hall,emit,save):
        return Gateway('192.168.1.42',22105,hall,emit,save,'move',assets)

    original=install_fixture(out)
    try:
        return hall_server.run('192.168.1.42',22104,out,14400,14400,'live-client',
            account_avatar=True,become_player=True,hall_bootstrap=True,
            persistent=(GuestRepository(database_url()),bridge),practice=True,
            match=('handoff',22105),combat_factory=factory)
    finally:
        StaticWorld.create_heroes,StaticWorld.init_combat=original
        if watcher.poll() is None:
            watcher.terminate()
            watcher.wait(10)
        watcher_log.close()
        if out.exists():
            (out/'proof-provenance.json').write_text(json.dumps(dict(
                test_only_positions=True,test_only_hp=False,test_only_initial_gold=1000,stationary_target=4039,prerequisite_deaths_staged=[],
                target_hp_set_to_one_before_actual_melee_hit=[],
                ally_12_initial_half_health=False,enemy_16_initial_friendly_well_position=False,
                attack_input_injected=False,victory_helper_called=False,
                production_damage_amount_modified=False),indent=2))


if __name__=='__main__':
    raise SystemExit(main())
