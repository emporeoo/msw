"""Build only project-authored probe code into the established reversible overlay."""
import argparse
import json
from pathlib import Path
import sys

from phase import PHASE, ROOT, NATIVE, load, sha, write


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('probe')
    parser.add_argument('--session', default='session0')
    args = parser.parse_args()
    private = PHASE / 'private' / args.session
    packages = json.loads((private / 'package-hashes-before.json').read_text())
    assert packages[1] == NATIVE
    sys.path.insert(0, str(ROOT / 'dev-overrides'))
    prepare = load('k0_prepare', ROOT / 'dev-overrides/prepare.py')
    original = prepare.build
    source = (PHASE / args.probe).read_bytes()
    assert (PHASE / args.probe).resolve().is_relative_to(PHASE)
    if b'__NATIVE_CASES__' in source:
        if args.probe == 'geometry_probe.py':
            from geometry_specs import cases
        elif args.probe == 'extreme_probe.py':
            from extreme_specs import cases
        elif args.probe == 'grazing_probe.py':
            from grazing_specs import cases
        else:
            from native_specs import cases
        import source as s
        rows=cases()
        buildings=json.loads((ROOT/'analysis/phase7c9-collision-replication/mapper_buildings.json').read_text())
        source=source.replace(b'__NATIVE_CASES__',repr(rows).encode()).replace(b'__BUILDINGS__',repr(buildings).encode())
        track=s.table('game_data/ResPathProto_sub_Trk.py')[70065]['path']
        source=source.replace(b'__TRACK_PATH__',repr(track).encode())
        write('native_probe_inputs.json',dict(cases=rows,buildings_sha256=sha(ROOT/'analysis/phase7c9-collision-replication/mapper_buildings.json')))
    prepare.build = lambda text, name: original(text + b'\n' + source, name)
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    generated = ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs'
    (private / 'observer.nxs').write_bytes(generated.read_bytes())
    write('probe-build-' + Path(args.probe).stem + '.json', dict(native_sha256=NATIVE,
        probe=args.probe, probe_sha256=sha(PHASE / args.probe), overlay_sha256=sha(generated)))


if __name__ == '__main__':
    main()
