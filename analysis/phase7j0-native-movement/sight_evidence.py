"""Inventory preserved sight records and source wire projection; not a sight model."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import struct
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pack(record):
    row = [record['id'], record['type'], int(100 * record['x1']), int(100 * record['z1'])]
    if record['type'] == 1:
        row += [int(100 * record[k]) for k in ('x2', 'z2', 'x3', 'z3')]
        row.append(record['speed'])
    elif record['type'] == 4:
        row.append(record['speed'])
    else:
        assert record['type'] in (2, 3), 'unsupported record in evidence'
    return row


def refresh_schedule(count, main, secondary):
    a = b = 0
    first_full = None
    rows = []
    for i in range(count):
        dt = (i + 1) * 1000 // 15 - i * 1000 // 15
        a, b = a + dt, b + dt
        refresh, full = a >= main, False
        if refresh:
            a = 0
            if b >= secondary:
                b, full = 0, True
                if first_full is None:
                    first_full = i
        rows.append(dict(frame=i, elapsed=(i + 1) * 1000 // 15, refresh=refresh, full=full))
    # A successful full raster build defers mask assignment to the next Update here.
    return rows, first_full + 1


def main():
    label = sys.argv[1]
    assert re.fullmatch('[a-z0-9-]+', label)
    target = PHASE / ('sight-evidence-' + label + '.json')
    assert not target.exists(), 'fresh label required'
    library = ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so'
    assert sha(library) == NATIVE
    spec = importlib.util.spec_from_file_location('sight_elf_reader', ROOT / 'analysis/phase7d2-removal-lifecycle/scan_native_refs.py')
    elf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(elf)
    data = library.read_bytes()
    segments, _ = elf.parse(data)
    main_ms, secondary_ms, height, fade_ms = struct.unpack_from('<4i', data, elf.v2o(segments, 0x1dc5510))
    assert (main_ms, secondary_ms, height, fade_ms) == (200, 400, 50, 800)
    source = ROOT / 'recovered-client/original/py/49a0d5ef.py'
    config = {key: int(re.search(r"config\['" + key + r"'\] = (\d+)", source.read_text()).group(1))
              for key in ('sight_map_update_interval_main', 'sight_map_update_interval_secondary', 'sight_fade_away_time')}
    oracle_path = PHASE / 'native_movement_oracle.json'
    raw_path = PHASE / 'private/client0/phase7j0-movement.json'
    oracle, raw = json.loads(oracle_path.read_text()), json.loads(raw_path.read_text())
    assert not raw['errors'] and len(raw['cases']) == len(oracle['cases']) == 11
    evidence, count_raw, count_wire, count_neutral = [], 0, 0, 0
    for case, captured in zip(oracle['cases'], raw['cases']):
        assert case['case'] == captured['case'] and len(case['frames']) == len(captured['frames'])
        frames, counts = [], {f: {} for f in ('0', '1', '2')}
        distances = []
        for frame, original in zip(case['frames'], captured['frames']):
            assert frame['position'] == original['position']
            assert frame['records'] == {k: v for k, v in original['records'].items() if v}
            players, neutral = {}, frame['records'].get('0', [])
            for faction in ('0', '1', '2'):
                records = frame['records'].get(faction, [])
                count_raw += len(records)
                for r in records:
                    key = str(r['type'])
                    counts[faction][key] = counts[faction].get(key, 0) + 1
                if faction != '0' and records:
                    players[faction] = [pack(r) for r in records]
                    count_wire += len(records)
            count_neutral += len(neutral)
            if players or neutral:
                frames.append(dict(frame=frame['frame'], elapsed=frame['elapsed'],
                                   player_wire_records=players, discarded_neutral_records=neutral))
            if frame['position'] and frame['observer']:
                distances.append(math.hypot(*(frame['position'][k] - frame['observer'][k] for k in ('x', 'z'))))
        row = dict(case=case['case']['name'], record_counts=counts, frames=frames)
        if distances:
            row['sampled_separation'] = dict(min=min(distances), max=max(distances))
        enters = [f for f in case['frames'] if any(r['id'] == 900001 and r['type'] == 4 and r['speed'] == 1
                  for r in f['records'].get('1', []))]
        stops = [f for f in case['frames'] if any(r['id'] == 900001 and r['type'] == 2
                 for r in f['records'].get('1', []))]
        if enters and stops:
            first, last = enters[0], stops[-1]
            positions = {(f['position']['x'], f['position']['z']) for f in case['frames']
                         if first['frame'] <= f['frame'] <= last['frame'] and f['position']}
            row['observed_entry_to_stop_window'] = dict(start_frame=first['frame'], stop_frame=last['frame'],
                elapsed_ms=last['elapsed'] - first['elapsed'], distinct_authoritative_positions=len(positions),
                original_client_live_proof=False)
        evidence.append(row)
    schedule, first_assignment = refresh_schedule(12, main_ms, secondary_ms)
    source_schedule, predicted_source_assignment = refresh_schedule(6, config['sight_map_update_interval_main'], config['sight_map_update_interval_secondary'])
    inputs = [Path(__file__), oracle_path, raw_path, source,
              ROOT / 'recovered-client/original/py/32acf5e0.py',
              ROOT / 'recovered-client/original/py/d2fcdf88.py',
              ROOT / 'recovered-client/original/py/7d81771c.py',
              PHASE / 'fit_rule_v3.py', PHASE / 'sol-diagnosis-verification-1.json']
    exports = sorted(PHASE.glob('sight-export-*.json'))
    for path in exports:
        meta = json.loads(path.read_text())
        assert meta['native_sha256'] == NATIVE and meta['readonly'] and meta['noanalysis'] and not meta['armv7_used']
        for name, digest in meta['files'].items():
            assert sha(ROOT / name) == digest
    result = dict(date='2026-10-20', tier='CONFIRMED raw inventory and source projection; static-derived refresh schedule',
                  native_sha256=NATIVE, native_sight_model_implemented=False,
                  full_native_parity_claimed=False, raw_oracle_records_identical=True,
                  counts=dict(cases=11, raw_records_by_faction= count_raw, player_wire_records=count_wire,
                              neutral_records_discarded=count_neutral),
                  native_defaults=dict(main_ms=main_ms, secondary_ms=secondary_ms, height_threshold=height, fade_ms=fade_ms),
                  default_refresh_schedule=schedule, default_first_post_build_mask_frame=first_assignment,
                  recovered_server_configuration=config, source_configuration_schedule=source_schedule,
                  source_first_post_build_mask_frame_prediction=predicted_source_assignment,
                  prediction_limit='Source-profile timing is a static prediction only; not a native measurement or an authorized replacement oracle.',
                  hashes={f.relative_to(ROOT).as_posix(): sha(f) for f in inputs + exports}, cases=evidence)
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('counts', 'native_defaults', 'default_first_post_build_mask_frame', 'source_first_post_build_mask_frame_prediction', 'full_native_parity_claimed')}))


if __name__ == '__main__':
    main()
