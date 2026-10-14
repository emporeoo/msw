"""Wrap project-owned source in the existing NeoX NXS format, without executing it."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'tools'))
from msw_marshal27 import Marshal27
from msw_rotor import Rotor
from msw_script_decoder import decode_payload, rotor_key


def value(item):
    if item is None:
        return b'N'
    if isinstance(item, bytes):
        return b's' + struct.pack('<i', len(item)) + item
    if isinstance(item, tuple):
        return b'(' + struct.pack('<i', len(item)) + b''.join(value(v) for v in item)
    raise TypeError(type(item))


def build(source, filename):
    mapping = json.loads((ROOT.parent / 'tools/msw_opcode_map.json').read_text())['mapping']
    inverse = {v: int(k) for k, v in mapping.items()}
    instructions = [(101, 0), (100, 0), (100, 1), (100, 2), (131, 3),
                    (100, 3), (100, 3), (85, None), (100, 3), (83, None)]
    code = b''.join(bytes([inverse[op]]) + (struct.pack('<H', arg) if arg is not None else b'')
                    for op, arg in instructions)
    payload = b'c' + struct.pack('<4i', 0, 0, 4, 0)
    for item in (code, (source, filename.encode(), b'exec', None), (b'compile',),
                 (), (), (), filename.encode(), b'<module>'):
        payload += value(item)
    payload += struct.pack('<i', 1) + value(b'')
    parser = Marshal27(payload)
    parser.read()
    assert parser.offset == len(payload)
    reversed_data = payload[::-1]
    masked = bytes(v ^ 0x9a for v in reversed_data[:128]) + reversed_data[128:]
    result = Rotor(rotor_key()).encrypt(zlib.compress(masked, 9))
    assert decode_payload(result, stage='nxs') == payload
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    output = args.output.resolve()
    if not source.is_relative_to(ROOT / 'src') or not output.is_relative_to(ROOT / 'generated'):
        parser.error('source must be under dev-overrides/src; output under dev-overrides/generated')
    result = build(source.read_bytes(), 'DEVELOPMENT_ONLY/' + source.name)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(result)
    print(json.dumps({'source': str(source), 'output': str(output), 'bytes': len(result),
                      'sha256': hashlib.sha256(result).hexdigest()}))


if __name__ == '__main__':
    main()
