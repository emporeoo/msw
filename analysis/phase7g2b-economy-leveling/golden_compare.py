"""Phase 7G-2B golden comparison: split equivalence at the 39 s salary threshold.

The sealed 7G-2A traces stay untouched. Phase 7G-2B intentionally changes frames
once passive salary activates, so this gate compares the same 15 scenarios and
splits the expectation by match time:

* every frame generated before ``SALARY_MS`` must be byte-identical to the seal;
* the first difference, if any, must be at or after the first frame generated at
  ``total_tick >= SALARY_MS``;
* scenarios that never reach the threshold must be fully identical.

Per-scenario it also records which opcodes appear only after the threshold, so
the post-threshold differences can be explained opcode by opcode.

Run:
  .venv\\Scripts\\python.exe analysis/phase7g2b-economy-leveling/golden_compare.py \
      --out analysis/phase7g2b-economy-leveling/golden_comparison.json
"""
import argparse
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / 'analysis/phase7g2b-economy-leveling'
BASE = ROOT / 'analysis/phase7g2a-match-runtime'
SEAL = BASE / 'checkpoints/prechange/traces.json'
SALARY_MS = 39000

spec = importlib.util.spec_from_file_location('phase7g2a_golden', BASE / 'golden_replay.py')
golden = importlib.util.module_from_spec(spec)
spec.loader.exec_module(golden)


class TickRecorder(golden.Recorder):
    """Recorder that remembers the match time of every captured frame."""

    def __init__(self):
        super().__init__()
        self.ticks = []
        self._last = None

    def _note(self, index, frames, session):
        while len(self.ticks) <= index:
            self.ticks.append([])
        if session is not None and session.startup is not None:
            self._last = session.startup.total_tick
        for _ in frames:
            self.ticks[index].append(self._last)

    def capture(self, index, frames, session=None):
        self._note(index, frames, session)
        super().capture(index, frames, session)

    def capture_hex(self, index, name, frame):
        self._note(index, [frame], None)
        super().capture_hex(index, name, frame)


def replay(name, scenario):
    recorder = TickRecorder()
    times = golden.frozen_time()
    with times[0], times[1], times[2]:
        meta = scenario(recorder)
    return meta, recorder.sessions, recorder.ticks


def first_difference(a, b):
    for index, (left, right) in enumerate(zip(a, b)):
        if left != right:
            return index
    return None if len(a) == len(b) else min(len(a), len(b))


def boundary(ticks):
    """Index of the first frame generated at or after the salary threshold."""
    for index, tick in enumerate(ticks):
        if tick is not None and tick >= SALARY_MS:
            return index
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if golden.ASSETS is None:
        raise SystemExit('mapper assets are unavailable; cannot reproduce the seal')
    seal = json.loads(SEAL.read_text())
    results = {}
    passed = True
    for name, scenario in golden.SCENARIOS:
        meta, sessions, ticks = replay(name, scenario)
        sealed = seal['scenarios'][name]['sessions']
        entry = dict(frames=[], checks=[])
        for position, session in enumerate(sessions):
            after = [(frame_name, value) for frame_name, value in session['frames']]
            before = [(frame_name, value) for frame_name, value in sealed[position]['frames']]
            index = first_difference(before, after)
            edge = boundary(ticks[position])
            identical_prefix = (index is None or edge is None or index >= edge)
            if index is not None and edge is None:
                identical_prefix = False
            check = dict(session=position, sealed_frames=len(before), frames=len(after),
                         salary_boundary_index=edge, first_difference=index,
                         prefix_identical=identical_prefix)
            if index is not None:
                check['sealed_at_difference'] = before[index] if index < len(before) else None
                check['after_at_difference'] = after[index] if index < len(after) else None
                check['opcodes_only_after_boundary'] = sorted(
                    {frame_name for frame_name, _ in after[edge:]} - {frame_name for frame_name, _ in before})
            entry['checks'].append(check)
            entry['frames'].append(len(after))
            if not identical_prefix:
                passed = False
        results[name] = entry
    document = dict(
        phase='7G-2B',
        gate='B1 golden replay split at the passive salary threshold',
        salary_threshold_ms=SALARY_MS,
        rule=('every frame generated before the salary threshold is byte-identical to the '
              'sealed 7G-2A baseline; the first difference, if any, is at or after the first '
              'frame generated at total_tick >= 39000; a scenario that never reaches the '
              'threshold is fully identical'),
        seal=dict(path=str(SEAL.relative_to(ROOT)).replace('\\', '/'),
                  sha256=hashlib.sha256(SEAL.read_bytes()).hexdigest()),
        scenarios=results,
        passed=passed,
    )
    Path(args.out).write_text(json.dumps(document, indent=1, sort_keys=True) + '\n')
    summary = {name: [c['first_difference'] for c in body['checks']] for name, body in results.items()}
    print(json.dumps(dict(passed=passed, first_differences=summary), indent=1, sort_keys=True))
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
