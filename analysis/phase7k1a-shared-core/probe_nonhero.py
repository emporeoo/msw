"""Locate the nonhero reduction-callback refusal and its source counterpart."""
import sys
from pathlib import Path

sys.path.insert(0, '.')
lines = Path('server/combat_gateway/kit_damage.py').read_text(encoding='utf-8').splitlines()
for number, line in enumerate(lines, 1):
    if 'nonhero' in line.lower() or 'non-hero' in line.lower():
        print('kit_damage', number, line.strip()[:170])

sys.path.insert(0, str(Path('analysis/phase7k1a-shared-core').resolve()))
from review_source_sol2 import source
body = source.text('gcore/systems/damage_system.py').splitlines()
for number, line in enumerate(body, 1):
    if 'ON_CALC_DAMAGE_REDUCE' in line or 'ON_DAMAGE_BEFORE_MOD_SHIELD' in line:
        print('source', number, line.strip()[:170])
