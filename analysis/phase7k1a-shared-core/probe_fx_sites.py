"""Locate every source FX-emission site so the ported coverage can be stated exactly."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path('analysis/phase7k1a-shared-core').resolve()))
from review_source_sol2 import source

for path in sorted(source.LOCK['sources']):
    try:
        body = source.text(path)
    except Exception:
        continue
    for number, line in enumerate(body.splitlines(), 1):
        if 'CombineCreateHitFx' in line or 'Action_DealCure(' in line and 'def ' not in line:
            print(path, number, line.strip()[:160])
