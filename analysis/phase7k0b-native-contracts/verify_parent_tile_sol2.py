"""Verify static parent-tile research provenance, never promote it to a runtime contract."""
import hashlib
import json
from pathlib import Path
import sys

from parent_tile_bindings_sol2 import derive

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'parent_tile_static_sol2.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    bindings = derive()
    assert bindings == json.loads((HERE / 'parent_tile_bindings_sol2.json').read_text())
    exports = {}
    bodies = {}
    for label in ('parent-tile-sol2-v1', 'parent-tile-sol2-v2'):
        meta_path = HERE / ('sight-export-' + label + '.json')
        meta = json.loads(meta_path.read_text())
        assert meta['native_sha256'] == bindings['native_sha256']
        assert meta['program'] == 'arm64-final:/arm64-mapped.bin'
        assert meta['readonly'] and meta['noanalysis'] and not meta['armv7_used']
        for name, digest in meta['files'].items():
            assert sha(ROOT / name) == digest
            if name.endswith('-ghidra.log'):
                assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in (ROOT / name).read_text()
            if name.endswith(label + '.txt'):
                bodies[label] = (ROOT / name).read_text()
                assert bodies[label].startswith(meta['mapped_sha256'])
        exports[label] = sha(meta_path)
    wrapper = bodies['parent-tile-sol2-v1'].split('FUNCTION 00a1e2f8\n', 1)[1].split('\nFUNCTION ', 1)[0]
    getter = bodies['parent-tile-sol2-v2'].split('FUNCTION 00a3046c\n', 1)[1].split('\nFUNCTION ', 1)[0]
    for instruction in ('ldr x8,[x8, #0x618]', 'ldr x8,[x8, #0x4d8]'):
        assert instruction in wrapper
    for instruction in ('ldr x9,[x0, #0x10]!', 'ldr w10,[x9, #0x20]',
                        'ldr x8,[x8, #0x28]', 'ldr x8,[x8, #0x18]', 'ldr w0,[x8, #0xa8]'):
        assert instruction in getter
    assert getter.count('mov w0,wzr') == 4
    return dict(classification='CONFIRMED static ARM64 getter structure; runtime/domain UNKNOWN',
                passed=True, native_sha256=bindings['native_sha256'],
                bindings_sha256=sha(HERE / 'parent_tile_bindings_sol2.json'), exports=exports,
                wrapper_dispatch_slot='0x4d8', getter='0xa3046c',
                static_findings=['Integer unit lookup; tile descriptor ID field +0xa8',
                                 'Missing unit/null unit record returns0 as well as possible root0'],
                gx_gb_gm_contract_approved=False, native_oracle_run=False, device_touched=False,
                consumer_implemented=False,
                verifier_sha256=sha(Path(__file__)))


if __name__ == '__main__':
    value = (json.dumps(verify(), indent=2, sort_keys=True) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == value
    else:
        with TARGET.open('xb') as stream:
            stream.write(value)
    print('Parent-tile static export/image/provenance guards pass; no runtime contract approved')
