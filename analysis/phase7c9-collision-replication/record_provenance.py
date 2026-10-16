"""Record the verified ARM64 target and private native-derived map asset hashes."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SHA = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
sys.path.insert(0, str(ROOT/'tools'))
from msw_validation_sample import murmur3


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    binary = ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so'
    data = binary.read_bytes()
    assert digest(binary) == SHA and data[:6] == b'\x7fELF\x02\x01'
    assert struct.unpack_from('<H', data, 18)[0] == 183
    mapping = json.loads((ROOT / 'analysis/phase5b-connect-reply/native/mapping.json').read_text())
    target = dict(status='CONFIRMED', package='com.netease.g104na.gb', version_name='3.23.0',
        version_code=164, abi='arm64-v8a', elf_class=64, elf_machine=183, source_sha256=SHA,
        extracted_library=binary.relative_to(ROOT).as_posix(),
        installed_hash_verification='fresh adb sha256sum; matches extracted ARM64 ELF',
        analysis_program='analysis/phase5b-connect-reply/native/project/arm64-final:/arm64-mapped.bin',
        analysis_language='AARCH64:LE:64:v8A', analysis_image_sha256=mapping['derived_image_sha256'],
        image_base='0x0', load_segments=[s for s in mapping['segments'] if s[0]==1],
        relocations=mapping['applied_relocations'], ghidra_project_opened_read_only=True,
        arm32_excluded=True, binding_table='0x28fd5c0..0x28feec0', mapper_vtable='0x276bd10',
        functions=dict(move_binding='0xa170d0', move_implementation='0xa28560',
            unit_step='0xa6bf50', steering_step='0xa6c04c', grid_classifier='0xa54cd4',
            steering_search='0xa57a80', astar='0xa82984', steering_goal='0xa62414',
            smoothing='0xa513dc', parent_tile='0xa30214', reparent='0xa6bb88',
            nearest_walkable='0xa57ec4', map_header='0xa52ad0'),
        limitations=['Client native in RUN_ENV_SERVER, not an original dedicated server binary',
                    'Raw-image decompiler guesses require ARM64 instruction verification'])
    (OUT / 'arm64_mapper_target.json').write_text(json.dumps(target, indent=2) + '\n')
    maps = OUT / 'private/maps'
    records = []
    assets = json.loads((OUT / 'map_assets.json').read_text())
    for layer,suffix in ((0,''),(3,'_inquanshui')):
        name = '5v5_marvel'+suffix+'.map'
        path = maps / name
        raw = path.read_bytes()
        original = next(a for a in assets if a['name']=='maps/'+name)
        assert len(raw)==original['entry'][3] and murmur3(raw)==original['entry'][5]
        records.append(dict(layer=layer, file=name, sha256=digest(path), size=len(raw),
                            raw_murmur3=murmur3(raw), source_archive=original['archive'],
                            packed_sha256=original['packed_sha256']))
    masks = [dict(faction=f, layer=l, file='mask-%d-%d.bin'%(f,l),
                  sha256=digest(maps/('mask-%d-%d.bin'%(f,l)))) for f in (1,2) for l in (0,3)]
    manifest = dict(map_name='pvp_5v5_match_pre_com', mapper_name='5v5_marvel',
        native_sha256=SHA, collision='native IsObstacle2 with actual static startup buildings; radius2, SetNoObstacle=True',
        static_buildings_sha256=digest(OUT/'mapper_buildings.json'), maps=records, masks=masks,
        dynamic_obstacles=False, dedicated_server_native_parity='UNKNOWN')
    (ROOT/'server/combat_gateway/mapper_data.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Recorded ARM64 provenance and six private collision asset hashes')
