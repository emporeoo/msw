"""Assign every selectable hero the native/server contracts its kit depends on.

Reads only the project-owned, already published tables of the 7K/EQ-2 master investigation
(`analysis/phase7k-eq2-master-investigation/data/`). It reads no recovered source and imports
nothing recovered. Output is deterministic and written next to this tool's parent folder:

    data/hero_contract_plan.csv
    data/contract_summary.json

Usage: .venv\\Scripts\\python.exe -I analysis/phase7-master-scope-revision-v1/tools/derive_coverage_plan.py [--check]
"""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE = HERE.parent
SRC = PHASE.parent / 'phase7k-eq2-master-investigation' / 'data'
OUT = PHASE / 'data'

INPUTS = ('hero_kit_matrix.csv', 'hero_families.json', 'proposed_batches.json')

# Contracts. "core" contracts are planned for the shared kit foundations (7K-0 measures them,
# 7K-1A/1B implement them). "gate" contracts are planned for dedicated gate milestones.
CORE = ('C-SHAPE', 'C-GUIDED', 'C-CRASH', 'C-BULLET', 'C-FORCEMOVE', 'C-KNOCK', 'C-TELEPORT',
        'C-TRIGGER', 'C-SIGHT')
GATE = ('C-FLY', 'C-OBS', 'C-SUMMON-AI', 'C-CTRL', 'C-DRIVE', 'C-SPECIAL-MOVE', 'C-SPACE')

OTHER_BULLETS = {
    'Action_CreatePhyAccBullet', 'Action_CreatePhyAccBulletBySourcePos', 'Action_CreateTrackBullet',
    'Action_CreateAccStraightBullet', 'Action_CreateSecondaryBezierBullet', 'Action_CreateBullet',
    'Action_CreateTanTanBullet', 'Action_CreateCirclePathBullet', 'Action_NotifyBatchCreateBullets'}
SUMMON_AI = {'Action_StartAI', 'Action_StartFollowAI', 'Action_InitFollowAIData', 'Action_WayPointMove'}
CTRL = {'Action_SwitchCtrlUnit', 'Action_BindUnit'}
DRIVE = {'Action_DriveMove'}
SPECIAL_MOVE = {'Action_CircleMove', 'Action_FollowMove'}


def contracts(row, actions):
    f = {k for k in row if k.startswith('F') and row[k] == '1'}
    out = set()
    if 'F01' in f:
        out.add('C-SHAPE')
    if 'F02' in f:
        out.add('C-GUIDED')
    if 'Action_CreateCrashUnitBullet' in actions:
        out.add('C-CRASH')
    if OTHER_BULLETS & actions:
        out.add('C-BULLET')
    if 'F04' in f:
        out.add('C-FORCEMOVE')
    if 'F05' in f:
        out.add('C-KNOCK')
    if 'F06' in f:
        out.add('C-TELEPORT')
    if 'F15' in f:
        out.add('C-TRIGGER')
    if 'F18' in f:
        out.add('C-SIGHT')
    space = any('DifferentSpace' in a for a in actions)
    if space:
        out.add('C-SPACE')
    if 'F20' in f and not space:
        out.add('C-FLY')
    if 'F17' in f:
        out.add('C-OBS')
    if SUMMON_AI & actions:
        out.add('C-SUMMON-AI')
    if CTRL & actions:
        out.add('C-CTRL')
    if DRIVE & actions:
        out.add('C-DRIVE')
    if SPECIAL_MOVE & actions:
        out.add('C-SPECIAL-MOVE')
    return out


def build():
    rows = list(csv.DictReader(open(SRC / 'hero_kit_matrix.csv', encoding='utf-8', newline='')))
    fam = json.load(open(SRC / 'hero_families.json', encoding='utf-8'))['heroes']
    batches = json.load(open(SRC / 'proposed_batches.json', encoding='utf-8'))['batches']
    batch_of = {'1001': 'foundation-1001'}
    for b in batches:
        for h in b['heroes']:
            batch_of[h['hero']] = '%s-%d' % (b['group'], b['index'])
    plan = []
    for r in rows:
        acts = set(fam[r['hero']]['authoritative_actions'])
        c = contracts(r, acts)
        gates = [g for g in GATE if g in c]
        plan.append({
            'hero': r['hero'], 'en': r['en'], 'pve_pool': r['benefit_ai'], 'pay': r['pay'],
            'investigation_batch': batch_of[r['hero']], 'script_lines': r['script_lines'],
            'residual_below_10': r['residual_below_10'],
            'core_contracts': ' '.join(x for x in CORE if x in c),
            'gate_contracts': ' '.join(gates),
            'class': 'gated' if gates else 'core-only'})
    plan.sort(key=lambda p: int(p['hero']))
    summary = {'heroes': len(plan), 'pve_pool': sum(p['pve_pool'] == '1' for p in plan),
               'core_only': sum(p['class'] == 'core-only' for p in plan),
               'core_only_pve_pool': sum(p['class'] == 'core-only' and p['pve_pool'] == '1' for p in plan),
               'any_projectile_dash_or_knock': sum(bool({'C-CRASH', 'C-BULLET', 'C-FORCEMOVE', 'C-KNOCK'}
                                                        & set(p['core_contracts'].split())) for p in plan),
               'contracts': {}}
    for k in CORE + GATE:
        hs = [p for p in plan if k in (p['core_contracts'] + ' ' + p['gate_contracts']).split()]
        summary['contracts'][k] = {
            'kind': 'core' if k in CORE else 'gate', 'heroes': len(hs),
            'pve_pool': sum(p['pve_pool'] == '1' for p in hs),
            'hero_ids': [p['hero'] for p in hs] if k in GATE else None}
    summary['inputs_sha256'] = {n: hashlib.sha256((SRC / n).read_bytes()).hexdigest() for n in INPUTS}
    buf = io.StringIO(newline='')
    w = csv.DictWriter(buf, fieldnames=list(plan[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(plan)
    return buf.getvalue().encode('utf-8'), (json.dumps(summary, indent=1, ensure_ascii=False) + '\n').encode('utf-8')


def main():
    csv_bytes, json_bytes = build()
    targets = {OUT / 'hero_contract_plan.csv': csv_bytes, OUT / 'contract_summary.json': json_bytes}
    if '--check' in sys.argv:
        bad = [str(p) for p, b in targets.items() if not p.exists() or p.read_bytes() != b]
        print('CHECK', 'FAIL' if bad else 'OK', *bad)
        return 1 if bad else 0
    OUT.mkdir(exist_ok=True)
    for p, b in targets.items():
        p.write_bytes(b)
        print(p.name, hashlib.sha256(b).hexdigest())
    return 0


if __name__ == '__main__':
    sys.exit(main())
