"""Project both private, hash-gated device runs into public native evidence."""
import hashlib
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def main():
    cases, runs = [], []
    for number in (0, 1):
        directory = PHASE / 'private' / ('native-client%d' % number)
        packages = json.loads((directory / 'package-hashes-before.json').read_text())
        assert packages[1] == NATIVE
        capture = directory / 'phase7j1-movement.json'
        data = json.loads(capture.read_text())
        assert data['errors'] == []
        cases.extend(data['cases'])
        runs.append(dict(run=number, capture_sha256=hashlib.sha256(capture.read_bytes()).hexdigest(),
            **json.loads((directory / 'probe_hashes.json').read_text())))
    record = dict(phase='7J-1', tier='CONFIRMED client-native RUN_ENV_SERVER observations',
        dedicated_server_parity='UNKNOWN', native_library_sha256=NATIVE,
        fresh_mapper_per_case=True, static_buildings=42,
        frame_order=['Update', 'GetCurrentPositionInfo', 'GetAllMovementInfo(1,2,0)', 'CleanupMovementInfoPool'],
        constants=data['constants'], runs=runs, cases=cases)
    (PHASE / 'native_wave_oracle.json').write_text(json.dumps(record, indent=1) + '\n')
    print('native cases', len(cases), 'frames', sum(len(c['frames']) for c in cases))


if __name__ == '__main__':
    main()
