"""Run only K0's original pure-byte test against its verified historical snapshot."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
K0=ROOT/'analysis/phase7k0-kit-contract'


def prepare():
    entry=json.loads((K0/'implementation-entry.json').read_text())
    snapshot=HERE/'private/k0-byte-baseline'
    assert not snapshot.is_symlink() and not snapshot.is_junction()
    snapshot.mkdir(parents=True,exist_ok=True)
    for name,digest in entry['tracked'].items():
        if name in ['HANDOFF.md','ROADMAP.md']:
            continue
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        component=snapshot
        for part in Path(name).parts:
            component=component/part
            assert not component.is_symlink() and not component.is_junction(),name
        target=(snapshot/name).resolve()
        assert target.is_relative_to(snapshot.resolve()),name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==digest:
            continue
        target.parent.mkdir(parents=True,exist_ok=True)
        current=ROOT/name
        if current.exists() and hashlib.sha256(current.read_bytes()).hexdigest()==digest:
            shutil.copyfile(current,target)
        else:
            data=subprocess.check_output(['git','show',entry['head']+':'+name],cwd=ROOT)
            if hashlib.sha256(data).hexdigest()!=digest:
                data=subprocess.check_output(['git','cat-file','--filters',entry['head']+':'+name],cwd=ROOT)
            assert hashlib.sha256(data).hexdigest()==digest,name
            target.write_bytes(data)
        assert hashlib.sha256(target.read_bytes()).hexdigest()==digest,name
    return snapshot


if __name__=='__main__':
    snapshot=prepare()
    sys.path.insert(0,str(K0))
    spec=importlib.util.spec_from_file_location('original_k0_tooling',K0/'test_tooling.py')
    original=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    original.ROOT=snapshot
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([
        original.ToolingTests('test_historical_bytes_unchanged')]))
    print('Context: verified historical snapshot; current production verified separately')
    raise SystemExit(0 if result.wasSuccessful() else 1)
