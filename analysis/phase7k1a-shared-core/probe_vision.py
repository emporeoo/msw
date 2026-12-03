"""Compare the source vision/selection producers against the ported kit damage path."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path('analysis/phase7k1a-shared-core').resolve()))
from review_source_sol2 import source

body = source.text('gcore/systems/damage_system.py')
for number, line in enumerate(body.splitlines(), 1):
    if 'NotifyVisionBlown' in line or 'expose_vision' in line or 'hit_flash' in line:
        print(number, line.strip()[:180])
