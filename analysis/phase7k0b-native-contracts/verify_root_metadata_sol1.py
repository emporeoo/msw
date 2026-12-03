"""Check the ARM64 root-parent initialization chain without approving a consumer."""
import hashlib
import json
from pathlib import Path
import sys

from verify_parent_tile_sol2 import verify as prior_static
from evaluate_parent_tile_sol2 import evaluate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'root_metadata_candidate_sol1_v2.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def derive():
    static = prior_static()
    # Evaluation validates the frozen forecasts and the retained device restoration.
    native = evaluate()
    assert native['forecast_passed'] and native['device_restored']
    records = {}
    bodies = {}
    for label in ('spatial-create', 'spatial-config', 'spatial-init',
                  'parent-root-entry-sol1-v1', 'parent-root-register-sol1-v1',
                  'parent-root-base-sol1-v1', 'parent-root-owner-sol1-v1',
                  'parent-root-create-sol1-v1', 'parent-root-descriptor-sol1-v1'):
        meta_path = HERE / ('sight-export-' + label + '.json')
        meta = json.loads(meta_path.read_text())
        assert meta['native_sha256'] == static['native_sha256']
        assert meta['program'] == 'arm64-final:/arm64-mapped.bin'
        assert meta['readonly'] and meta['noanalysis'] and not meta['armv7_used']
        for name, digest in meta['files'].items():
            path = ROOT / name
            assert sha(path) == digest, name
            if name.endswith('-ghidra.log'):
                assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in path.read_text()
            if name.endswith('sight-' + label + '.txt'):
                bodies[label] = path.read_text()
                assert bodies[label].startswith(meta['mapped_sha256'])
        records[meta_path.name] = sha(meta_path)
    checks = {
        'parent-root-entry-sol1-v1': ('FUNCTION 00a0f854', 'ldr x8,[x8, #0x10]'),
        'parent-root-register-sol1-v1': ('FUNCTION 00a25bf8', 'bl 0x00a65b44', 'str x22,[x23, #0x28]'),
        'spatial-create': ('FUNCTION 00a65b44', 'bl 0x00a6f6a0', 'ldp w2,w3,[x20, #0x30]'),
        'parent-root-base-sol1-v1': ('FUNCTION 00a6f6a0', 'mov w2,w3', 'bl 0x00a6f2e4'),
        'parent-root-owner-sol1-v1': ('FUNCTION 00a6f2e4', 'cbz w20,0x00a6f3a8',
                                    'ldr x8,[x8, #0x50]', 'str x8,[x19, #0x18]'),
        'spatial-config': ('FUNCTION 00a251ec', 'bl 0x00a52bb4'),
        'parent-root-descriptor-sol1-v1': ('FUNCTION 00a52bb4', 'param_1[0x15] = 0;',
                                         'stp q0,q0,[x19, #0xa0]'),
    }
    for label, needles in checks.items():
        for needle in needles:
            assert needle in bodies[label], (label, needle)
    import importlib.util
    spec = importlib.util.spec_from_file_location('root_binding_base',
        ROOT / 'analysis/phase7j0-native-movement/native_bindings.py')
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    image = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    assert hashlib.sha256(image).hexdigest() == static['native_sha256']
    segments, dynamic = base.elf.parse(image)
    relative = {offset: value for offset, kind, _, value in base.elf.relas(image, segments, dynamic)
                if kind == 1027}
    assert relative[base.MAPPER_VTABLE + 0x10] == 0xa25bf8
    offset = base.elf.v2o(segments, 0x1dc64b9)
    assert image[offset:image.index(b'\0', offset)] == b'tile_id'
    return dict(classification='GX CANDIDATE: registered root-parent metadata only; independent review required',
                native_sha256=static['native_sha256'], exports=records,
                frozen_oracle='parent_tile_frozen_sol2.json', oracle_cases=native['cases'],
                binding=dict(add_unit_slot='0x10', implementation='0xa25bf8',
                             tile_id_key='0x1dc64b9', input_offset='0x34'),
                scope='Successful AddUnit with tile_id0, registered unit identity, existing root descriptor; no tile mutation',
                chain=['AddUnit wrapper0xa0f854 -> mapper slot0x10 ->0xa25bf8',
                       'Registry value+0x28 stores unit constructed by0xa65b44',
                       '0xa65b44 ->0xa6f6a0 ->0xa6f2e4 selects mapper root+0x50 for tile_id0',
                       'Root constructor0xa52bb4 initializes root descriptor ID+0xa8 to0',
                       'GetParentTileId0xa3046c reads registered unit+0x18 -> descriptor+0xa8'],
                missing_root_ambiguity='Missing and registered-root getters both return0; membership must be checked separately',
                excluded=['arbitrary parenting', 'flying', 'different space', 'movement', 'teleport', 'positions or collision parity'],
                consumer_approved=False, production_changed=False, new_device_run=False,
                verifier_sha256=sha(Path(__file__)))


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Root metadata initialization chain checked; candidate only, no consumer approval')
