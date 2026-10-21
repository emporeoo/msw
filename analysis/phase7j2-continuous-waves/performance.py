"""Measured 30-minute continuous real-map simulation with per-frame draining."""
import argparse
from collections import Counter
import ctypes
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import time

PHASE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('phase7j2_perf_fixture', PHASE / 'fixture.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def memory_bytes():
    if os.name != 'nt':
        return None
    class Counters(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong), ('page_faults', ctypes.c_ulong),
                    ('peak_working_set', ctypes.c_size_t), ('working_set', ctypes.c_size_t),
                    ('peak_paged_pool', ctypes.c_size_t), ('paged_pool', ctypes.c_size_t),
                    ('peak_nonpaged_pool', ctypes.c_size_t), ('nonpaged_pool', ctypes.c_size_t),
                    ('pagefile', ctypes.c_size_t), ('peak_pagefile', ctypes.c_size_t)]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    current_process = ctypes.windll.kernel32.GetCurrentProcess
    current_process.restype = ctypes.c_void_p
    get_info = ctypes.windll.psapi.GetProcessMemoryInfo
    get_info.argtypes = (ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong)
    process = current_process()
    ok = get_info(process, ctypes.byref(counters), counters.cb)
    return dict(working_set=counters.working_set, peak_working_set=counters.peak_working_set,
                private_commit=counters.pagefile) if ok else None


def cpu_name():
    if os.name == 'nt':
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
            return winreg.QueryValueEx(key, 'ProcessorNameString')[0].strip()
    return platform.processor()


def retained(combat, runtime):
    scheduler = combat.waves.scheduler
    towers = combat.towers
    return dict(alive_soldiers=sum(not u.is_dead for u in combat.wave_units.values()),
        wave_units=len(combat.wave_units), units=len(combat.units), mapper_units=len(combat.mapper_units),
        journal=len(runtime.journal), journal_base=runtime.journal_base,
        combat_events=len(combat.events), combat_event_base=combat.event_base,
        event_factions=len(combat.event_factions), event_recipients=len(combat.event_recipients),
        journal_consumers=len(runtime.journal_consumers), event_consumers=len(combat.event_consumers),
        ai_states=len(combat.soldier_ai.states), ai_active=len(combat.soldier_ai.active),
        movers=len(combat.ai_movement.movers), queued_moves=len(combat.ai_movement.queued),
        soldier_casts=len(combat.soldier_combat.casts),
        soldier_cooldowns=len(combat.soldier_combat.cooldowns),
        soldier_timers=len(combat.soldier_combat.timers), soldier_loops=len(combat.soldier_combat.loops),
        soldier_loop_counts=len(combat.soldier_combat.loop_counts),
        soldier_magic_guids=len(combat.soldier_combat.magic_guids),
        soldier_missiles=len(combat.soldier_combat.missiles),
        missile_authorizations=len(combat.soldier_combat.damage_contexts),
        sight_masks=len(combat.wave_sight.masks), sight_last_seen=len(combat.wave_sight.last_seen),
        scheduled_events=len(scheduler.events), pending_enhance=len(scheduler.pending_enhance),
        lane_queues=[len(queue) for queue in combat.waves.queues],
        hate_notifications=len(combat.soldier_ai.hate_notifications),
        deaths=len(combat.deaths), results=len(combat.results), trace=len(combat.waves.trace),
        soldier_results=len(combat.soldier_combat.results), ai_results=len(combat.soldier_ai.results),
        tower_results=len(towers.results), attack_results=len(combat.attacks.results),
        tower_targets=len(towers.targets), tower_bullets=len(towers.bullets),
        tower_soldier_trigger_entries=sum(len(s.soldier_enemy_set) for s in towers.spells.values()),
        tower_total_trigger_entries=sum(len(s.total_enemy_set) for s in towers.spells.values()),
        tower_activation_timers=sum(len(s.activate_timers) for s in towers.spells.values()),
        tower_hate_entries=sum(len(s.hate_heroes) for s in towers.spells.values()),
        objective_protections=len(towers.structures.protected),
        fountain_inside=len(towers.structures.inside),
        building_attackers=len(towers.buildings.combat_attackers),
        hero_attribution=sum(len(h.be_attacked) for h in combat.heroes.values()),
        tower_attribution=sum(len(t.be_attacked) for t in towers.targets.values()),
        pending_delete=len(combat.pending_delete), pending_deaths=len(combat.death_queue))


def measure(duration_ms=1800000):
    inputs_before = inputs()
    combat, runtime = fixture.full_match(base_health=1000000000)
    buildings = combat.towers.buildings
    recorder = runtime.register_consumer('seal')
    lane = 0
    times = []
    counts, deaths, checkpoints = Counter(), Counter(), {}
    peak_alive = 0
    started = time.perf_counter()
    memory_start = memory_bytes()
    try:
        for tick in fixture.frames(duration_ms):
            before = time.perf_counter_ns()
            runtime.advance_to(tick)
            lane, recorder = fixture.drain(runtime, lane, recorder)
            elapsed = (time.perf_counter_ns() - before) / 1000000
            times.append(elapsed)
            counts.update(row['event'] for row in fixture.current_rows(combat.waves.trace, tick))
            deaths.update(row.get('killer_kind', 'unknown')
                          for row in fixture.current_rows(combat.deaths, tick))
            alive = sum(not unit.is_dead for unit in combat.wave_units.values())
            peak_alive = max(peak_alive, alive)
            if tick in (300000, 600000, 1200000, 1800000):
                checkpoints[str(tick)] = dict(retained=retained(combat, runtime),
                    peak_alive_so_far=peak_alive, counters=dict(counts),
                    deaths=dict(deaths), process_memory=memory_bytes())
                print(json.dumps(dict(checkpoint_ms=tick, peak_alive=peak_alive,
                    created=counts['create'], deaths=sum(deaths.values()),
                    elapsed_seconds=round(time.perf_counter() - started, 2))), flush=True)
        ordered = sorted(times)
        mean = sum(times) / len(times)
        p99 = ordered[math.ceil(len(ordered) * .99) - 1]
        maximum = max(times)
        result = dict(schema=1, evidence='INTEGRATION: reconstructed server on accepted real static grid',
            staging='Stationary original ten-hero roster, towers and objectives, continuous waves, '
                    'no player inputs. Both base current/max HP staged to 1,000,000,000 solely to sustain '
                    'the full 30-minute integration stress run; all other stats unchanged.',
            duration_ms=runtime.total_tick, frames=len(times), elapsed_seconds=time.perf_counter() - started,
            timing_scope='MatchRuntime.advance_to plus both lane11 and evidence recorder drains; '
                         'checkpoint inspection and Python measurement bookkeeping excluded',
            hardware=dict(os=platform.platform(), machine=platform.machine(), cpu_name=cpu_name(),
                processor=platform.processor(), processor_identifier=os.environ.get('PROCESSOR_IDENTIFIER'),
                logical_cpu_count=os.cpu_count(), python=platform.python_version()),
            per_frame_ms=dict(mean=mean, p99=p99, max=maximum),
            budget_ms=dict(mean=10, p99=33, max=66),
            full_duration_passed=runtime.total_tick == duration_ms and not combat.game_over,
            performance_passed=(runtime.total_tick == duration_ms and not combat.game_over
                                and mean <= 10 and p99 <= 33 and maximum <= 66),
            over_tick=runtime.over_tick,
            peak_alive_soldiers=peak_alive, counters=dict(counts), deaths=dict(deaths),
            checkpoints=checkpoints, final_retained=retained(combat, runtime),
            memory_start=memory_start, memory_end=memory_bytes(),
            input_sha256=inputs_before, inputs_unchanged=inputs_before == inputs())
    finally:
        combat.close()
    result['teardown'] = dict(combat_closed=combat.closed, runtime_closed=runtime.closed,
        wave_units=len(combat.wave_units), units=len(combat.units), events=len(combat.events),
        journal=len(runtime.journal), ai_states=len(combat.soldier_ai.states),
        soldier_missiles=len(combat.soldier_combat.missiles), movers=len(combat.ai_movement.movers),
        soldier_results=len(combat.soldier_combat.results), ai_results=len(combat.soldier_ai.results),
        trace=len(combat.waves.trace), notified=len(combat.waves.notified),
        mod_queue=len(combat.economy.mod_queue),
        building_death_subscribers=len(buildings.building_die_subscribers),
        pending_enhance=len(combat.waves.scheduler.pending_enhance),
        queues=sum(len(queue) for queue in combat.waves.queues))
    result['teardown_passed'] = all(value is True if name.endswith('_closed') else value == 0
                                    for name, value in result['teardown'].items())
    return result


def inputs():
    paths = sorted((fixture.ROOT / 'server/combat_gateway').glob('*.py'))
    paths += sorted((fixture.ROOT / 'server/combat_gateway').glob('*.json'))
    paths += [PHASE / 'fixture.py', PHASE / 'performance.py']
    return {path.relative_to(fixture.ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in paths}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    parser.add_argument('--duration-ms', type=int, default=1800000)
    args = parser.parse_args()
    if not args.label.replace('-', '').replace('_', '').isalnum():
        raise SystemExit('label must contain only letters, digits, hyphens or underscores')
    target = PHASE / ('performance-%s.json' % args.label)
    if target.exists():
        raise SystemExit('record exists; choose a fresh label')
    record = measure(args.duration_ms)
    target.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(dict(path=str(target), passed=record['performance_passed'],
        per_frame_ms=record['per_frame_ms'], counters=record['counters'], deaths=record['deaths']), sort_keys=True))
