"""Version candidate hashes without overwriting earlier manifests."""
import argparse
import json
from pathlib import Path

from preflight import ROOT, PHASE, sha


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('version',type=int)
    args=cli.parse_args()
    target=PHASE/('implementation_pins_v%d.json'%args.version)
    if target.exists():
        raise ValueError('manifest already exists')
    names=[p for p in (ROOT/'server/combat_gateway').glob('*') if p.suffix in ('.py','.json')]
    names += [p for p in (ROOT/'server/combat_gateway/tests').glob('test_phase7i2*.py')]
    names += [ROOT/'HANDOFF.md', ROOT/'ROADMAP.md', ROOT/'server/combat_gateway/README.md']
    names += [p for p in PHASE.rglob('*') if p.is_file() and 'private' not in p.parts
              and '__pycache__' not in p.parts]
    pins={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(set(names))}
    target.write_text(json.dumps(dict(phase='7I-2',version=args.version,pins=pins),indent=2)+'\n',encoding='utf-8')
    print('pinned',len(pins),'files, version',args.version)


if __name__=='__main__':
    main()
