"""Read ARM64 method-table relocations and wrapper format strings without execution."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('bindings_base', ROOT/'analysis/phase7j0-native-movement/native_bindings.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def derive():
    data = (ROOT/'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    assert hashlib.sha256(data).hexdigest()==base.EXPECTED
    segments, dynamic = base.elf.parse(data)
    relative = {o:a for o,k,_,a in base.elf.relas(data,segments,dynamic) if k==1027}

    def cstr(address):
        offset = base.elf.v2o(segments,address)
        return data[offset:data.index(b'\0',offset)].decode('ascii')

    wanted = {'TranslateByExpression','IsSameRegion','AddBuilding'}
    methods = {}
    for slot in range(*base.MAPPER_TABLE,32):
        if slot not in relative:
            break
        name = cstr(relative[slot])
        if name in wanted:
            methods[name] = hex(relative[slot+8])
    assert set(methods)==wanted
    return dict(native_sha256=base.EXPECTED,methods=methods,
                vtable={hex(slot):hex(relative[base.MAPPER_VTABLE+slot]) for slot in [0x40,0x250,0x518]},
                formats={hex(address):cstr(address) for address in [0x1dc7bab,0x1fb1afa]},
                tier='CONFIRMED ARM64 tables/bytes; no native execution or dedicated-server claim')


if __name__=='__main__':
    value = json.dumps(derive(),indent=2,sort_keys=True)+'\n'
    target = HERE/'bindings_v6.json'
    if '--write' in sys.argv:
        with target.open('x',encoding='utf8') as stream:
            stream.write(value)
    else:
        assert target.read_text()==value
    print(value)
