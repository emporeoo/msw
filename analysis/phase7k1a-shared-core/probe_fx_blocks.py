"""Print the FX block and its neighbours in Action_DealCure/Action_ReduceResource."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path('analysis/phase7k1a-shared-core').resolve()))
from review_source_sol2 import source

lines = source.text('gcore/action/damage_action.py').splitlines()
for start, end in ((142, 158), (222, 240)):
    print('--- lines %d-%d ---' % (start, end))
    for n in range(start - 1, end):
        print(n + 1, lines[n].rstrip()[:170])
