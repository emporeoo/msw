import importlib.util, sys, traceback
from collections import Counter
from pathlib import Path
ROOT = Path(r'D:/projects/superwar'); sys.path.insert(0, str(ROOT))
s = importlib.util.spec_from_file_location('j1_fixture_rev', ROOT/'analysis/phase7j1-first-wave/fixture.py'); fx = importlib.util.module_from_spec(s); s.loader.exec_module(fx)
from server.combat_gateway import soldier_combat as sc
origins = Counter(); dead_self = 0
orig = sc.SoldierCombat.stop
def stop(self, guid):
    global dead_self
    if guid in self.loops:
        stack = [f.name for f in traceback.extract_stack()[:-1]][-4:]
        origins[' > '.join(stack)] += 1
        u = self.combat.wave_units.get(guid)
        if u is not None and u.is_dead: dead_self += 1
    return orig(self, guid)
sc.SoldierCombat.stop = stop
combat, runtime = fx.full_match()
for frame in range(1, 1351):
    runtime.advance_to(frame * 1000 // 15)
for k, v in origins.most_common(): print(v, k)
print('128 for already-dead soldier', dead_self)
print('total 127', sum(1 for _, _, n, _ in runtime.journal if 'CastSpell' in n and 'Stop' not in n), 'total 128', sum(1 for _, _, n, _ in runtime.journal if 'StopCast' in n))
combat.close()
