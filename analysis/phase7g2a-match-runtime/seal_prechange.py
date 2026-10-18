"""Seal the pre-change golden replay: hashes, provenance and immutable evidence.

Run once, before any 7G-2A production edit. Refuses to overwrite an existing seal.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / 'analysis/phase7g2a-match-runtime'
PRE = PHASE / 'checkpoints/prechange'

PRODUCTION = (
    'server/combat_gateway/gameplay_start.py',
    'server/combat_gateway/frame_loop.py',
    'server/combat_gateway/sync.py',
    'server/combat_gateway/gateway.py',
    'server/combat_gateway/paired_match.py',
    'server/combat_gateway/combat_damage.py',
    'server/combat_gateway/basic_attack.py',
    'server/combat_gateway/static_world.py',
    'server/combat_gateway/match_end.py',
    'server/combat_gateway/movement.py',
    'server/combat_gateway/attack_input.py',
    'server/combat_gateway/fountain.py',
    'server/combat_gateway/mapper.py',
    'server/combat_gateway/building_entities.py',
)

TOOLS = (
    'analysis/phase7g2a-match-runtime/golden_replay.py',
    'analysis/phase7g2a-match-runtime/seal_prechange.py',
)


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.run(('git', *args), cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout.strip()


def main():
    manifest_path = PRE / 'manifest.json'
    if manifest_path.exists():
        raise SystemExit('pre-change seal already exists; it is immutable')
    traces = PRE / 'traces.json'
    if not traces.exists():
        raise SystemExit('traces.json is missing; capture it first')
    document = dict(
        phase='7G-2A',
        kind='prechange golden replay (accepted implementation, before any production edit)',
        head=git('rev-parse', 'HEAD'),
        branch=git('rev-parse', '--abbrev-ref', 'HEAD'),
        origin_main=git('rev-parse', 'origin/main'),
        worktree=git('status', '--porcelain=v1').splitlines(),
        traces_sha256=digest('analysis/phase7g2a-match-runtime/checkpoints/prechange/traces.json'),
        traces_bytes=traces.stat().st_size,
        production_hashes={path: digest(path) for path in PRODUCTION},
        tool_hashes={path: digest(path) for path in TOOLS},
        determinism='two independent runs compared equal (label field excluded)',
        clock='injected integer milliseconds; wall clock pinned to 1700000000000 ms, epoch 1700000000 s',
        roster_ids='secrets.token_hex patched to a deterministic counter (ai_fill_* only)',
        seeds='no RNG beyond the pinned roster ids; mapper assets hashed by MapperAssets',
        invocation='.venv\\Scripts\\python.exe analysis/phase7g2a-match-runtime/golden_replay.py '
                   '--out analysis/phase7g2a-match-runtime/checkpoints/prechange/traces.json '
                   '--label prechange',
        coverage_gaps=[
            'No original-client capture: the oracle is the accepted project implementation.',
            'The peer-departure stop frame stamps the real monotonic clock; the harness pins it.',
            'Fountain and lifecycle scenarios run on the real mapper assets but a synthetic rocker path.',
        ],
    )
    manifest_path.write_text(json.dumps(document, indent=1, sort_keys=True) + '\n')
    print(json.dumps(document, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
