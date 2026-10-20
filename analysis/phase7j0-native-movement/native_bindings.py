"""Phase 7J-0 research: hash-gated ARM64 record of the AI-movement native surface.

Reads bytes and relocations of the exact installed ARM64 image only (no execution, no
ARMv7). Resolves the Python method tables, the mapper constant table, the parse/build
format strings and the mapper vtable slots used by the movement path, then verifies the
private read-only Ghidra exports (hash plus the "Discarding changes" read-only marker).

Usage: .venv/Scripts/python.exe -I analysis/phase7j0-native-movement/native_bindings.py <out.json>
"""
import hashlib
import importlib.util
import json
import struct
import sys
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
MAPPED = 'cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c'
MAPPER_TABLE = (0x28fd5c0, 0x28feec0)
CLOGIC_TABLE = (0x28d3480, 0x28d3a00)
CONSTANT_TABLE = (0x276bbb8, 0x276bc78)
MAPPER_VTABLE = 0x276bd10
MAPPER_METHODS = ('MovePathPoints', 'GetAllMovementInfo', 'CleanupMovementInfoPool',
                  'GenerateMovementInfo', 'GetCurrentPositionInfo', 'StopMove', 'SetTarget',
                  'MoveTo', 'Update', 'AddUnit', 'RemoveUnit', 'SetSpeed', 'EnableMapAOI',
                  'EnableSightMap', 'SetSendClientMessage', 'SetForceSyncMovementInfo',
                  'InitMovementGuid', 'SetMessageMode', 'IsInSightOfByFaction')
CLOGIC_METHODS = ('handle_movement_info', 'update_all_movement', 'clear_movement_info',
                  'clear_movement_info_by_guid', 'set_speed')
VTABLE_SLOTS = {'0x1b0': 'MovePathPoints impl', '0x2b8': 'StopMove impl',
                '0x300': 'Update impl', '0x430': 'CleanupMovementInfoPool impl',
                '0x440': 'GetAllMovementInfo impl', '0x448': 'GenerateMovementInfo impl'}
STRINGS = {'0x1db366c': 'MovePathPoints args', '0x1e873e4': 'GetAllMovementInfo args',
           '0x1dc7f79': 'GetAllMovementInfo record', '0x1f9b1c4': 'path key 1',
           '0x1f5a63f': 'path key 2', '0x1da6ae7': 'handle_movement_info args',
           '0x1f57d88': 'update_all_movement args', '0x1dc9cab': 'pool append log'}
FLOATS = {'0x1db8168': 'pool WALK speed scale', '0x1da4f6c': 'client WALK speed scale',
          '0x1da69b0': 'client ms-to-s scale'}
EXPORTS = (('native-bindings-1.txt', 'ghidra-bindings-1.log'),
           ('native-impl-2.txt', 'ghidra-impl-2.log'),
           ('native-client-3.txt', 'ghidra-client-3.log'),
           ('native-producer-4.txt', 'ghidra-producer-4.log'),
           ('native-pool-5.txt', 'ghidra-pool-5.log'))

spec = importlib.util.spec_from_file_location(
    'elf', ROOT / 'analysis/phase7d2-removal-lifecycle/scan_native_refs.py')
elf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(elf)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    data = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise SystemExit('wrong ARM64 image')
    segs, dyn = elf.parse(data)
    relative = {o: a for o, k, _, a in elf.relas(data, segs, dyn) if k == 1027}

    def cstr(va):
        off = elf.v2o(segs, va)
        end = data.find(b'\0', off, off + 120)
        return data[off:end].decode('ascii')

    def table(bounds, wanted):
        rows, names = {}, []
        for slot in range(bounds[0], bounds[1], 32):
            if slot not in relative:
                break
            name = cstr(relative[slot])
            names.append(name)
            if name in wanted:
                rows[name] = dict(slot=hex(slot), binding=hex(relative[slot + 8]))
        missing = set(wanted) - set(rows)
        if missing:
            raise SystemExit('unresolved bindings: ' + ', '.join(sorted(missing)))
        return rows, len(names)

    mapper, mapper_count = table(MAPPER_TABLE, MAPPER_METHODS)
    clogic, clogic_count = table(CLOGIC_TABLE, CLOGIC_METHODS)
    constants = {}
    for slot in range(*CONSTANT_TABLE, 16):
        off = elf.v2o(segs, slot)
        constants[cstr(relative[slot])] = struct.unpack_from('<q', data, off + 8)[0]
    vtable = {}
    for offset, role in VTABLE_SLOTS.items():
        target = relative[MAPPER_VTABLE + int(offset, 16)]
        vtable[offset] = dict(role=role, function=hex(target))
    strings = {a: dict(role=r, value=cstr(int(a, 16))) for a, r in STRINGS.items()}
    floats = {a: dict(role=r, value=struct.unpack_from('<f', data, elf.v2o(segs, int(a, 16)))[0])
              for a, r in FLOATS.items()}
    exports = {}
    for export, log in EXPORTS:
        export_path, log_path = PHASE / 'private' / export, PHASE / 'private' / log
        if not export_path.read_text(encoding='utf-8').startswith(MAPPED):
            raise SystemExit('export not from arm64-final mapped image: ' + export)
        if 'Discarding changes to the following read-only file: /arm64-mapped.bin' not in \
                log_path.read_text(encoding='utf-8', errors='replace'):
            raise SystemExit('export not proven read-only: ' + log)
        exports[export] = dict(sha256=sha(export_path), log_sha256=sha(log_path))
    out = dict(tier='CONFIRMED ARM64 static (relocations, tables, read-only decompilation); '
                    'no runtime differential; client native is not dedicated-server parity',
               library_sha256=EXPECTED, mapped_sha256=MAPPED,
               program='arm64-final:/arm64-mapped.bin', readonly=True, noanalysis=True,
               armv7_used=False, export_script_sha256=sha(PHASE / 'ExportMovement.java'),
               mapper_methods=mapper, mapper_method_count=mapper_count,
               clogic_methods=clogic, clogic_method_count=clogic_count,
               constants=constants, mapper_vtable=hex(MAPPER_VTABLE), vtable_slots=vtable,
               format_strings=strings, float_constants=floats, private_exports=exports)
    Path(sys.argv[1]).write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(mapper=len(mapper), clogic=len(clogic), constants=len(constants),
                          exports=len(exports))))


if __name__ == '__main__':
    main()
