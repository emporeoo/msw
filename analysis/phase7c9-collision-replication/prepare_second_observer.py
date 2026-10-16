"""Compile the established guard for the second client's distinct local endpoint."""
import importlib.util
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
generated = ROOT/'dev-overrides/generated'
names = ('build.json','neox.xml','server_list','script/game_hall/__init__.nxs')
before = {name:(generated/name).read_bytes() for name in names}
spec = importlib.util.spec_from_file_location('prepare_second',ROOT/'dev-overrides/prepare.py')
sys.path.insert(0,str(ROOT/'dev-overrides'))
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
build = prepare.build


def scoped_build(source, filename):
    assert source.count(b'22104') >= 4
    return build(source.replace(b'22104',b'22114'),filename)


try:
    prepare.build = scoped_build
    sys.argv = ['prepare.py','combat-observe']
    prepare.main()
    (OUT/'second-client/private/observer-secondary.nxs').write_bytes(
        (generated/'script/game_hall/__init__.nxs').read_bytes())
finally:
    for name,data in before.items():
        (generated/name).write_bytes(data)
