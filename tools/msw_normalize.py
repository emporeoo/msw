"""Normalize NeoX Python 2.7 bytecode without creating executable host code objects."""

from dataclasses import dataclass
import json
from pathlib import Path
import struct

from xdis.opcodes import opcode_27 as op27

MAP_DATA = json.loads(Path(__file__).with_name('msw_opcode_map.json').read_text())
OPCODE_MAP = {int(k): v for k, v in MAP_DATA['mapping'].items()}
SUPER = {int(k): v for k, v in MAP_DATA['superinstructions'].items()}


@dataclass
class Instruction:
    start: int
    end: int
    opcode: int
    arg: int | None
    prefixes: int = 0


def instructions(data):
    cursor = 0
    while cursor < len(data):
        start = cursor
        prefix = 0
        count = 0
        while True:
            opcode = data[cursor]
            width = 3 if opcode >= 90 else 1
            if cursor + width > len(data): raise ValueError('truncated instruction at %d' % cursor)
            arg = int.from_bytes(data[cursor + 1:cursor + 3], 'little') if width == 3 else None
            cursor += width
            if opcode == 145:
                prefix = (prefix | arg) << 16
                count += 1
                if cursor == len(data): raise ValueError('dangling EXTENDED_ARG')
                continue
            if count and arg is None: raise ValueError('EXTENDED_ARG before argumentless opcode')
            if arg is not None: arg |= prefix
            yield Instruction(start, cursor, opcode, arg, count)
            break


def encode(opcode, arg, min_prefixes=0):
    if opcode < 90:
        if arg is not None: raise ValueError('argument on short opcode')
        return bytes([opcode])
    if arg is None or arg < 0: raise ValueError('invalid opcode argument')
    chunks = [arg & 65535]
    arg >>= 16
    while arg or len(chunks) <= min_prefixes:
        chunks.append(arg & 65535)
        arg >>= 16
    result = bytearray()
    for chunk in reversed(chunks[1:]): result.extend(bytes([145]) + struct.pack('<H', chunk))
    return bytes(result) + bytes([opcode]) + struct.pack('<H', chunks[0])


def relocate_lnotab(table, offsets):
    if len(table) % 2: raise ValueError('odd lnotab length')
    old_address = new_address = 0
    code_length = max(offsets)
    result = bytearray()
    for i in range(0, len(table), 2):
        old_address += table[i]
        if old_address > code_length: raise ValueError('lnotab exceeds bytecode length')
        line_delta = table[i + 1]
        # CPython splits long address deltas with (255, 0) inside instructions.
        if not line_delta: continue
        if old_address not in offsets:
            raise ValueError('lnotab line change is not an instruction boundary')
        delta = offsets[old_address] - new_address
        while delta > 255:
            result.extend((255, 0))
            delta -= 255
        result.extend((delta, line_delta))
        new_address = offsets[old_address]
    if all(old == new for old, new in offsets.items()): return table
    return bytes(result)


def normalize_code(record):
    old = list(instructions(record.co_code))
    expanded = []
    histogram = {}
    for item in old:
        histogram[item.opcode] = histogram.get(item.opcode, 0) + 1
        if item.opcode in SUPER:
            if record.co_nlocals < 1: raise ValueError('LOAD_FAST_0_CONST requires local 0')
            expanded.append([(124, 0, 0), (100, item.arg, item.prefixes)])
        elif item.opcode in OPCODE_MAP:
            opcode = OPCODE_MAP[item.opcode]
            if (opcode >= 90) != (item.opcode >= 90):
                raise ValueError('unhandled instruction width change')
            expanded.append([(opcode, item.arg, item.prefixes)])
        else:
            raise ValueError('unmapped NeoX opcode 0x%02x at %d in %r' %
                             (item.opcode, item.start, record.co_name))
    lengths = [sum(len(encode(*part)) for part in group) for group in expanded]
    # Expansion can push a jump past 65535, requiring another relocation pass.
    for _ in range(20):
        offsets = {}
        cursor = 0
        for item, length in zip(old, lengths):
            offsets[item.start] = cursor
            for prefix in range(1, item.prefixes + 1):
                offsets[item.start + 3 * prefix] = cursor + 3 * prefix
            cursor += length
        offsets[len(record.co_code)] = cursor
        chunks = []
        for item, group in zip(old, expanded):
            parts = []
            for opcode, arg, prefixes in group:
                if opcode in op27.hasjabs or opcode in op27.hasjrel:
                    target = arg if opcode in op27.hasjabs else item.end + arg
                    if target not in offsets: raise ValueError('jump is not an instruction boundary')
                    arg = offsets[target]
                    if opcode in op27.hasjrel:
                        # Relative jumps are never super-instruction expansion components.
                        width = len(encode(opcode, arg, prefixes))
                        for _ in range(4):
                            value = offsets[target] - offsets[item.start] - width
                            encoded = encode(opcode, value, prefixes)
                            if len(encoded) == width: break
                            width = len(encoded)
                        parts.append(encoded)
                        continue
                parts.append(encode(opcode, arg, prefixes))
            chunks.append(b''.join(parts))
        updated = [len(chunk) for chunk in chunks]
        if updated == lengths: break
        lengths = updated
    else: raise ValueError('jump relocation did not converge')
    code = b''.join(chunks)
    lnotab = relocate_lnotab(record.co_lnotab, offsets)
    validate_code(code, record)
    return {'co_code': code, 'co_lnotab': lnotab}, histogram, offsets


def validate_code(data, record):
    items = list(instructions(data))
    starts = {item.start for item in items}
    starts.add(len(data))
    for item in items:
        opcode, arg = item.opcode, item.arg
        if op27.opname[opcode].startswith('<'): raise ValueError('undefined standard opcode')
        if opcode in op27.hasconst and not 0 <= arg < len(record.co_consts):
            raise ValueError('constant index outside tuple')
        if opcode in op27.hasname and not 0 <= arg < len(record.co_names):
            raise ValueError('name index outside tuple')
        if opcode in op27.haslocal and not 0 <= arg < record.co_nlocals:
            raise ValueError('local index outside tuple')
        if opcode in op27.hasfree and not 0 <= arg < len(record.co_freevars) + len(record.co_cellvars):
            raise ValueError('closure index outside tuple')
        if opcode == 107 and not 0 <= arg <= 10: raise ValueError('invalid compare operator')
        if opcode in op27.hasjabs or opcode in op27.hasjrel:
            target = arg if opcode in op27.hasjabs else item.end + arg
            if target not in starts: raise ValueError('normalized jump is not an instruction boundary')
    return len(items)


def normalize(reader):
    changes = []
    histogram = {}
    details = []
    for record in reader.codes:
        fields, counts, offsets = normalize_code(record)
        changes.append((record, fields))
        for opcode, count in counts.items(): histogram[opcode] = histogram.get(opcode, 0) + count
        details.append({'name': record.co_name.decode('utf8', 'replace'),
                        'before': len(record.co_code), 'after': len(fields['co_code']),
                        'offsets': offsets})
    return reader.patch(changes), histogram, details
