"""Build ``native_movement_oracle.json`` from the private Stage A capture.

Tracks only what the review needs: case inputs, per-frame positions, every record, the
probe/log hashes and the native library hash. Raw probe source stays in ``private/``.
"""
import hashlib
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
PRIVATE = PHASE / 'private/client0'
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    capture = json.loads((PRIVATE / 'phase7j0-movement.json').read_text())
    if capture['errors']:
        raise SystemExit('probe reported errors: %r' % capture['errors'])
    cases = []
    for entry in capture['cases']:
        frames = []
        for frame in entry['frames']:
            frames.append(dict(frame=frame['frame'], elapsed=frame['elapsed'], dt=frame['dt'],
                               issued=frame['issued'],
                               position=None if frame['position'] is None else dict(
                                   x=frame['position']['x'], z=frame['position']['z'],
                                   y=frame['position']['y'], o=frame['position']['o']),
                               records={str(k): v for k, v in frame['records'].items() if v},
                               observer=frame.get('observer')))
        cases.append(dict(case=entry['case'], frames=frames))
    record = dict(
        phase='7J-0', tier='CONFIRMED (client-native oracle)',
        description='Exact ARM64 client mapper in RUN_ENV_SERVER; the client native is a '
                    'stand-in for the unavailable dedicated server, never proof of it',
        native_library_sha256=NATIVE,
        mapper_api=dict(create="mapper.Create('', '5v5_marvel', 0)", fps=30,
                        run_env='RUN_ENV_SERVER', message_mode='MESSAGE_REMOTE',
                        sight_map='EnableSightMap(True, True)',
                        subtile='CreateSubTile(3, …, 5v5_marvel_inquanshui, …)',
                        buildings='42 startup buildings from mapper_buildings.json',
                        frame_order='Update(dt) → GetCurrentPositionInfo → GetAllMovementInfo'
                                    '(1,2,NEUTRAL) → CleanupMovementInfoPool',
                        isolation='a fresh mapper instance per case'),
        constants=capture['constants'],
        probe=dict(probe_sha256=sha(PHASE / 'private/movement_probe.py'),
                   observer_sha256=sha(PRIVATE / 'observer.nxs'),
                   runtime_log_sha256=sha(PRIVATE / 'probe-runtime.txt'),
                   marker='PHASE7J0_MOVEMENT_OK 11 0',
                   cases_run=len(cases), errors=capture['errors']),
        movement_path_sha256=sha(PHASE / 'movement_path.json'),
        cases=cases)
    (PHASE / 'native_movement_oracle.json').write_text(json.dumps(record, indent=2) + '\n')
    positions = sum(1 for c in cases for f in c['frames'] if f['position'])
    records = sum(len(f['records']) for c in cases for f in c['frames'])
    print(json.dumps(dict(cases=len(cases), frames=positions, record_frames=records)))


if __name__ == '__main__':
    main()
