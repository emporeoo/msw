"""Explicit current-tree production successors under the owner's assignment scope."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
B_PATHS=frozenset('server/combat_gateway/'+name for name in (
    'tower_combat.py','match_runtime.py','match_economy.py','combat_damage.py',
    'paired_match.py','static_world.py','server.py','README.md'))
B_ADDED=frozenset({'server/combat_gateway/tower_levels.py'})


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


C_MANIFEST=HERE/'production_successors_c.json'


def _c_manifest():
    """Checkpoint C (7K-1A onward) layer; validated against B's results in c_layer()."""
    if not C_MANIFEST.exists():
        return {},{}
    value=json.loads(C_MANIFEST.read_text())
    entry=json.loads((HERE/'entry.json').read_text())
    assert value['baseline_head']==entry['head'] and value['checkpoint']=='C'
    assert value['authorization']=='Owner Autonomous Development Assignment 1'
    return value['files'],value.get('added',{})


def current():
    untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','--','server'],
                                      cwd=ROOT,text=True).splitlines()
    c_rows,c_added=_c_manifest()
    added_production={name for name in untracked if '/tests/' not in name}-set(c_added)
    path=HERE/'production_successors.json'
    if not path.exists():
        assert not added_production,'unmanifested added production'
        return {}
    value=json.loads(path.read_text())
    entry=json.loads((HERE/'entry.json').read_text())
    assert value['baseline_head']==entry['head'] and value['checkpoint']=='B'
    assert value['authorization']=='Owner Autonomous Development Assignment 1'
    rows=value['files']
    assert set(rows)<=B_PATHS
    for name,row in rows.items():
        assert row['reason'] and row['original_sha256']==entry['tracked'][name],name
        original=subprocess.check_output(['git','show',entry['head']+':'+name],cwd=ROOT)
        blob_sha=hashlib.sha256(original).hexdigest()
        assert blob_sha==row['original_blob_sha256'],name
        if blob_sha!=row['original_sha256']:
            checkout=subprocess.check_output(['git','cat-file','--filters',entry['head']+':'+name],cwd=ROOT)
            assert hashlib.sha256(checkout).hexdigest()==row['original_sha256'],name
        if name not in c_rows:
            assert sha(ROOT/name)==row['resulting_sha256'],name
    added=value.get('added',{})
    assert set(added)<=B_ADDED
    assert set(added)==added_production,'unmanifested added production'
    for name,row in added.items():
        assert name not in entry['tracked'] and row['reason'],name
        if name not in c_rows:
            assert sha(ROOT/name)==row['resulting_sha256'],name
    b={name:row['resulting_sha256'] for name,row in {**rows,**added}.items()}
    return {**b,**c_layer(b,entry,c_rows,c_added)}


def c_layer(b,entry,rows,added):
    """Checkpoint C rows chain from B's result (or the baseline) to the current file."""
    for name,row in rows.items():
        assert name.startswith('server/') and '/tests/' not in name and row['reason'],name
        assert row['original_sha256']==b.get(name,entry['tracked'].get(name)),name
        assert sha(ROOT/name)==row['resulting_sha256'],name
    for name,row in added.items():
        assert name.startswith('server/') and '/tests/' not in name and row['reason'],name
        assert name not in entry['tracked'] and name not in b,name
        assert sha(ROOT/name)==row['resulting_sha256'],name
    return {name:row['resulting_sha256'] for name,row in {**rows,**added}.items()}


def c_paths():
    rows,added=_c_manifest()
    return frozenset(rows)|frozenset(added)


def inherited_layer(preflight):
    """Keep original pin relationships while explicitly selecting authorized successors."""
    paths=sorted(preflight.PHASE.glob('implementation_pins_v*.json'),
                 key=lambda p:int(p.stem.rsplit('v',1)[1]))
    pins=json.loads(paths[-1].read_text())
    baseline=json.loads((preflight.PHASE/'implementation-entry.json').read_text())
    overrides=current()
    values={}
    for name,row in pins.get('superseded',{}).items():
        assert name.startswith('server/') and '/tests/' not in name and row['reason']
        assert row['original_sha256']==baseline['production'][name]
        values[name]=overrides.get(name,row['resulting_sha256'])
    for name,row in pins.get('operational_documentation',{}).items():
        assert name=='server/combat_gateway/README.md' and row['reason']
        original=subprocess.check_output(['git','show',baseline['head']+':'+name],cwd=ROOT)
        assert hashlib.sha256(original).hexdigest()==row['original_sha256']
        values[name]=overrides.get(name,row['resulting_sha256'])
        assert sha(ROOT/name)==values[name]
    return {**values,**overrides}
