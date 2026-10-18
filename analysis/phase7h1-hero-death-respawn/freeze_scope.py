"""Freeze the Phase 7H-1 pre-implementation scoping record.

Run once, before any 7H-1 production or test change. It records the baseline commit,
the frozen SCOPING.md digest, the recovered-source digests and the pre-change hashes of
every production file 7H-1 is expected to touch, so an independent reviewer can prove
what the scoper chose before any code existed.
"""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
EXPECTED = ('server/combat_gateway/combat_damage.py',
            'server/combat_gateway/match_runtime.py',
            'server/combat_gateway/match_economy.py',
            'server/combat_gateway/basic_attack.py',
            'server/combat_gateway/economy_data.json',
            'server/combat_gateway/damage_data.json',
            'server/combat_gateway/startup_data.json')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.run(['git'] + list(args), cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout.strip()


def main():
    target = OUT / 'scoping_frozen.json'
    if target.exists():
        raise SystemExit('the scoping record is already frozen')
    record = dict(
        phase='7H-1',
        kind='frozen pre-implementation scoping decision and evidence record',
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        scoper='DeepSeek (sole primary scoper and implementer)',
        independent_review='not performed; Opus review is pending and is not claimed',
        baseline=dict(branch=git('rev-parse', '--abbrev-ref', 'HEAD'),
                      head=git('rev-parse', 'HEAD'),
                      origin_main=git('rev-parse', 'origin/main'),
                      status_porcelain=git('status', '--porcelain=v1', '--untracked-files=no'),
                      note='7G-2B owner-closed baseline; HEAD equals origin/main'),
        decision='GO',
        decision_reason='bounded, source-derived, no accepted-test supersession, '
                        'death and the full 8-10 s respawn fit inside the unchanged 180 s boundary',
        scoping=dict(path='analysis/phase7h1-hero-death-respawn/SCOPING.md',
                     sha256=sha(OUT / 'SCOPING.md')),
        recovered_source_hashes=dict(
            path='analysis/phase7h1-hero-death-respawn/source_hashes.json',
            sha256=sha(OUT / 'source_hashes.json'),
            entries=len(json.loads((OUT / 'source_hashes.json').read_text()))),
        derived_data=dict(path='analysis/phase7h1-hero-death-respawn/hero_death_data.json',
                          sha256=sha(OUT / 'hero_death_data.json'),
                          generator='analysis/phase7h1-hero-death-respawn/extract_hero_death_data.py',
                          generator_sha256=sha(OUT / 'extract_hero_death_data.py')),
        pre_change_production_hashes={name: sha(ROOT / name) for name in EXPECTED},
        historical_seals_left_untouched=[
            'analysis/phase7g2b-economy-leveling/closure/tests-closure-1.json',
            'analysis/phase7g2b-economy-leveling/closure/tests-closure-2.json',
            'analysis/phase7g2b-economy-leveling/continuation/golden-candidate.json',
            'analysis/phase7g2a-match-runtime/checkpoints/prechange/traces.json'],
        persisted=False)
    target.write_text(json.dumps(record, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(frozen=record['timestamp_utc'], decision=record['decision'],
                          head=record['baseline']['head'],
                          scoping_sha256=record['scoping']['sha256']), indent=1))


if __name__ == '__main__':
    main()
