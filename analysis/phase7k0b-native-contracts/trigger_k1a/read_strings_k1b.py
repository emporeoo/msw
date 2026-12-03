"""Read NUL-terminated strings at ARM64 virtual addresses from the installed libclient.so.

Read-only and hash-gated to the exact installed image. VAs are mapped through the ELF
PT_LOAD program headers, so no Ghidra program or ARMv7 data is involved.
Usage: read_strings_k1b.py 0x<va> [...]
"""
import hashlib
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
ELF = ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so'
EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def segments(data):
    assert data[:4] == b'\x7fELF' and data[4] == 2 and data[5] == 1, 'ELF64 little-endian expected'
    phoff, = struct.unpack_from('<Q', data, 0x20)
    phentsize, phnum = struct.unpack_from('<HH', data, 0x36)
    rows = []
    for index in range(phnum):
        kind, _, offset, vaddr, _, filesz, _, _ = struct.unpack_from('<IIQQQQQQ', data, phoff + index * phentsize)
        if kind == 1:
            rows.append((vaddr, offset, filesz))
    return rows


def read(data, rows, va):
    for vaddr, offset, filesz in rows:
        if vaddr <= va < vaddr + filesz:
            start = offset + va - vaddr
            end = data.index(b'\0', start)
            return data[start:end].decode('utf-8', 'replace')
    raise ValueError('address %#x is not file-backed' % va)


def main():
    data = ELF.read_bytes()
    assert hashlib.sha256(data).hexdigest() == EXPECTED
    rows = segments(data)
    for text in sys.argv[1:]:
        print(text, repr(read(data, rows, int(text, 16))))


if __name__ == '__main__':
    main()
