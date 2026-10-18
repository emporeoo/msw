"""Independent data/formula oracle for the owner-approved 7G-2B trace deltas."""
from contextlib import ExitStack
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import time
from unittest.mock import patch

from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.hero_select import notify_frame
from server.combat_gateway.match_runtime import MatchRuntime
from server.combat_gateway.tests.test_selection_accept import unpack

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7g2b-economy-leveling'
BASE = ROOT / 'analysis/phase7g2a-match-runtime'
ROWS = json.loads((PHASE / 'match_economy_data.json').read_text())
CHANGED = frozenset(('single_surrender_shutdown', 'single_requeue_fresh_match',
                     'single_stall_catchup', 'paired_lost_hall_shutdown'))


def golden_module():
    spec = importlib.util.spec_from_file_location('rescope_golden', BASE / 'golden_replay.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def hero_state(hero):
    return {key: getattr(hero, key) for key in ('guid', 'unit_id', 'human', 'faction',
            'gold', 'total_gold', 'exp', 'total_exp', 'level', 'health', 'max_health',
            'mana', 'max_mana', 'attack_damage', 'attack_speed', 'spell_point')}


class SalaryOracle:
    def __init__(self, heroes):
        self.heroes = {}
        for hero in heroes.values():
            row = ROWS['heroes'][str(hero.unit_id)]
            state = hero_state(hero)
            state['org'] = dict(row['attr']['org'])
            state['pct'] = dict(row['attr']['pct'])
            initial = {key: state[key] for key in ('guid', 'unit_id', 'human', 'faction')}
            initial.update(gold=300, total_gold=300, exp=0, total_exp=0, level=1, spell_point=1)
            for current, attr in (('health', 'max_health'), ('max_health', 'max_health'),
                                  ('mana', 'max_mana'), ('max_mana', 'max_mana'),
                                  ('attack_damage', 'atk_damage'), ('attack_speed', 'atk_speed')):
                initial[current] = self.value(state, attr)
            assert hero_state(hero) == initial, 'golden hero must start at the source template'
            self.heroes[hero.guid] = state
        self.gold_rate = self.exp_rate = 0
        self.gold_index = self.exp_index = 0
        self.paid_ms = 0

    @staticmethod
    def value(hero, name):
        return (hero['org'].get(name, 0) + 0.0) * (1 + hero['pct'].get(name, 0))

    def grant(self, delta, tick):
        salary = ROWS['salary']
        for kind in ('gold', 'exp'):
            index = getattr(self, kind + '_index')
            row = salary[kind]
            if index < len(row['change_points_ms']) and tick > row['change_points_ms'][index]:
                setattr(self, kind + '_rate', row['val_per_sec'][index] / 1000.0)
                setattr(self, kind + '_index', index + 1)
        if not (self.gold_rate or self.exp_rate):
            return [], False
        self.paid_ms += delta
        events, combined = [], []
        codes = ROWS['constants']['attr_codes']
        for guid, hero in self.heroes.items():
            hero['gold'] += self.gold_rate * delta
            hero['total_gold'] += self.gold_rate * delta
            hero['exp'] += self.exp_rate * delta
            hero['total_exp'] += self.exp_rate * delta
            mods = []
            while hero['exp'] >= ROWS['exp']['exp_per_lv'][str(hero['level'])]:
                hero['exp'] -= ROWS['exp']['exp_per_lv'][str(hero['level'])]
                hero['level'] += 1
                assert hero['level'] < 18, 'golden scenarios must stay below max-level policy'
                growth = ROWS['heroes'][str(hero['unit_id'])]['growth']

                def attr(key):
                    return key[:-4] if key.endswith('_pct') else key

                for key in sorted(growth, key=lambda key: (codes.get(attr(key), 999), attr(key), key)):
                    name = attr(key)
                    before = self.value(hero, name)
                    target = hero['pct'] if key.endswith('_pct') else hero['org']
                    target[name] = target.get(name, 0) + growth[key] * (
                        0.7025 + 0.0175 * (2 * hero['level'] - 3))
                    after = self.value(hero, name)
                    if name in ('max_health', 'max_mana'):
                        current = 'health' if name == 'max_health' else 'mana'
                        hero[name] = after
                        hero[current] = min(hero[current] + (after - before), after)
                        events.append((('ALL',), 'NotifyUnitHealth' if current == 'health'
                                       else 'NotifyUnitMana', notify_frame(unit_ref(guid),
                                       hero[current], 255 if current == 'health' else 256)))
                    if name in codes and name not in mods:
                        mods.append(name)
                hero['attack_damage'] = self.value(hero, 'atk_damage')
                hero['attack_speed'] = self.value(hero, 'atk_speed')
                events.append((('ALL',), 'NotifyUnitLevel', notify_frame(guid, hero['level'],
                    0, hero['exp'], hero['health'], hero['max_health'], hero['mana'], 262)))
                hero['spell_point'] += 1
                if hero['human']:
                    row = ROWS['heroes'][str(hero['unit_id'])]['spells']
                    slots = {slot: 0 for slot, value in row.items()
                             if value['need_lv'] is not None}
                    assert all(row[slot]['need_lv'] > 0 for slot in slots)
                    eligible = [slot for slot in slots if row[slot]['need_lv'] <= hero['level']]
                    events.append((('RECIPIENT', guid), 'NotifySpellLvState',
                                   notify_frame(unit_ref(guid), slots, eligible, 92)))
            if mods:
                payload = []
                for name in mods:
                    org = int(hero['org'].get(name, 0) * 1000)
                    calc = int(self.value(hero, name) * 1000)
                    payload.append([codes[name], org if org == calc else (org, calc)])
                combined.append([guid, payload])
        events.append((('ALL',), 'NotifyAllUnitSalaryExp', notify_frame(
            [unit_ref(guid) for guid in self.heroes], [h['exp'] for h in self.heroes.values()],
            [h['total_exp'] for h in self.heroes.values()], 366)))
        return (events, combined), True


class Observation:
    def __init__(self):
        self.runtimes = {}
        self.emissions = {}
        self.validated = set()
        self.phases = []
        self._refs = []

    def runtime(self, runtime):
        if runtime not in self.runtimes:
            self.runtimes[runtime] = dict(generation=len(self.runtimes) + 1, accumulator=0, economy_events=0,
                oracle=SalaryOracle(runtime.combat.heroes) if runtime.combat else None)
        return self.runtimes[runtime]

    def install(self, stack):
        original_append = MatchRuntime._append
        original_accumulate = MatchRuntime._accumulate
        original_phases = MatchRuntime._phases

        def append(runtime, scope, name, frame):
            state = self.runtime(runtime)
            self._refs.append(frame)
            self.emissions[id(frame)] = dict(generation=state['generation'], tick=runtime.total_tick,
                grid_frame=(runtime.total_tick * 15 + 999) // 1000,
                runtime_frame=runtime.loop.frame_index, scope=list(scope))
            return original_append(runtime, scope, name, frame)

        def accumulate(runtime, delta):
            self.runtime(runtime)['accumulator'] += delta
            return original_accumulate(runtime, delta)

        def phases(runtime):
            state = self.runtime(runtime)
            delta, tick = state['accumulator'], runtime.total_tick
            assert delta == runtime.phase_1000, ('phase delta', delta, runtime.phase_1000)
            expected, active = [], False
            if delta >= 1000:
                state['accumulator'] = 0
                oracle = state['oracle']
                if oracle is not None:
                    expected, active = oracle.grant(delta, tick)
            before = len(runtime.journal)
            original_phases(runtime)
            actual = runtime.journal[before:]
            if not active:
                return
            events, combined = expected
            gold = [[g, int(h['gold'] * 100), int(h['total_gold'] * 100), 0, 0]
                    for g, h in state['oracle'].heroes.items()]
            events.append((('ALL',), 'NotifyTickTimeSync', notify_frame(tick, gold, False, 1, 235)))
            if combined:
                events.append((('ALL',), 'NotifyCombineUnitMod', notify_frame(combined, 261)))
            observed = [(scope, name, frame.encode().hex()) for _, scope, name, frame in actual]
            wanted = [(scope, name, frame.encode().hex()) for scope, name, frame in events]
            assert observed == wanted, ('salary payload/order', tick, observed, wanted)
            for _, _, _, frame in actual:
                self.validated.add(id(frame))
            state['economy_events'] += len(actual) - 1
            states = {g: hero_state(h) for g, h in runtime.combat.heroes.items()}
            for guid, hero in states.items():
                assert hero == {key: state['oracle'].heroes[guid][key] for key in hero}, (
                    'authoritative salary state', tick, guid,
                    {key: (value, state['oracle'].heroes[guid][key]) for key, value in hero.items()
                     if value != state['oracle'].heroes[guid][key]})
            self.phases.append(dict(generation=state['generation'], tick=tick, delta=delta,
                states=states, events=[dict(scope=list(scope), name=name, hex=frame.encode().hex())
                                      for scope, name, frame in events]))

        stack.enter_context(patch.object(MatchRuntime, '_append', append))
        stack.enter_context(patch.object(MatchRuntime, '_accumulate', accumulate))
        stack.enter_context(patch.object(MatchRuntime, '_phases', phases))

    def expected_result(self, old):
        oracles = [state['oracle'] for state in self.runtimes.values()
                   if state['oracle'] and state['oracle'].paid_ms]
        assert len(oracles) == 1
        heroes = oracles[0].heroes
        expected = deepcopy(old)
        result = expected[-2]
        minutes = max(result['total_time_sec'] // 60, 1)
        totals = [sum(h['total_gold'] for h in heroes.values() if h['faction'] == faction)
                  for faction in (1, 2)]
        maximum = max(h['total_gold'] for h in heroes.values())
        for data in result['hero_data'].values():
            hero = heroes[data['hero_guid']]
            data.update(lv=hero['level'], g=hero['total_gold'],
                        gpm=int(hero['total_gold'] / minutes),
                        gp=round(hero['total_gold'] / totals[hero['faction'] - 1], 4),
                        is_max_g=(hero['total_gold'] == maximum and sum(
                            h['total_gold'] == maximum for h in heroes.values()) == 1))
        result['faction_total_info']['total_gold'] = totals
        result['max_g'] = maximum
        return notify_frame(*expected)


def replay_checked(name, expected_sessions):
    module = golden_module()
    assert module.ASSETS is not None, 'mapper assets required; no vacuous golden pass'
    observation = Observation()

    class Recorder(module.Recorder):
        def __init__(self):
            super().__init__()
            self.raw = []
            self.projected_states = []

        def add(self):
            result = super().add()
            self.raw.append([])
            self.projected_states.append([])
            return result

        def capture(self, index, frames, session=None):
            self.raw[index].extend((n, f) for n, f in frames)
            super().capture(index, frames, session)
            if session is not None:
                if len(frames) == 1 and id(frames[0][1]) in observation.validated and unpack(frames[0][1])[-1] != 235:
                    return
                state = json.loads(json.dumps(self.sessions[index]['states'][-1]))
                combat = session.startup.world.combat if session.startup and session.startup.world else None
                if combat is not None and combat.runtime in observation.runtimes:
                    noted = observation.runtimes[combat.runtime]
                    if noted['oracle'] and noted['oracle'].paid_ms:
                        state['combat']['event_count'] -= noted['economy_events']
                        state['combat']['heroes'] = {str(g): [300, 300, 0, 0, 1]
                                                     for g in noted['oracle'].heroes}
                self.projected_states[index].append(state)

    recorder = Recorder()
    with ExitStack() as stack:
        stack.enter_context(patch.object(time, 'monotonic_ns', time.monotonic_ns))
        for context in module.frozen_time():
            stack.enter_context(context)
        observation.install(stack)
        dict(module.SCENARIOS)[name](recorder)
    assert len(recorder.sessions) == len(expected_sessions), 'golden session count changed'
    sessions = []
    for index, session in enumerate(recorder.sessions):
        original = expected_sessions[index]['frames']
        old_results = [row for row in original if row[0] == 'NotifyGameOver']
        projected, frames, result_index = [], [], 0
        for frame_name, frame in recorder.raw[index]:
            value = unpack(frame)
            meta = observation.emissions.get(id(frame))
            row = [frame_name, frame.encode().hex()]
            frames.append(dict(name=frame_name, hex=row[1], emission=meta))
            if id(frame) in observation.validated:
                if value[-1] != 235:
                    continue
                value[1] = [[g, 30000, 30000, 0, 0] for g, *_ in value[1]]
                row = [frame_name, notify_frame(*value).encode().hex()]
            elif value[-1] == 230 and name in CHANGED:
                assert result_index < len(old_results), 'extra result notification'
                old_row = old_results[result_index]
                from server.dev_gateway.framing import Frame
                from server.dev_gateway.protocol import decode
                import msgpack
                raw = bytes.fromhex(old_row[1])
                old = msgpack.unpackb(decode(Frame(int.from_bytes(raw[4:6], 'little'),
                    raw[6:]).payload, 'NotifyMessage')['message'], raw=False, strict_map_key=False)
                wanted = observation.expected_result(old)
                assert frame.encode() == wanted.encode(), 'unapproved result payload difference'
                row = old_row
                result_index += 1
            projected.append(row)
        sessions.append(dict(frames=frames, projected=projected, states=session['states'],
                             projected_states=recorder.projected_states[index]))
    return dict(name=name, sessions=sessions, phases=observation.phases)


def assert_scenario(test, name, expected_sessions):
    record = replay_checked(name, expected_sessions)
    post = json.loads((BASE / 'checkpoints/postchange/traces.json').read_text())
    for index, (session, expected) in enumerate(zip(record['sessions'], expected_sessions)):
        with test.subTest(recipient=index):
            test.assertTrue(expected['frames'])
            test.assertEqual(len(session['projected']), len(expected['frames']))
            for position, (actual, historical) in enumerate(zip(session['projected'], expected['frames'])):
                test.assertTrue(actual == historical, (name, index, position, actual[0], historical[0]))
            states = post['scenarios'][name]['sessions'][index]['states']
            test.assertEqual(len(session['projected_states']), len(states))
            for step, (actual, historical) in enumerate(zip(session['projected_states'], states)):
                test.assertEqual(actual, historical, (name, index, step))
    return record
