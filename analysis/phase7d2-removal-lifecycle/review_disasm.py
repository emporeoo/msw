"""Reviewer helper: disassemble ranges / dump vtables of the hash-locked ARM64 lib."""
import hashlib, struct, sys
import capstone

data = open(sys.argv[1], 'rb').read()
assert hashlib.sha256(data).hexdigest() == '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
phoff, = struct.unpack_from('<Q', data, 32)
segs, dyn = [], None
for i in range(struct.unpack_from('<H', data, 56)[0]):
    t, f, o, va, pa, fs, ms, al = struct.unpack_from('<IIQQQQQQ', data, phoff + i * 56)
    if t == 1: segs.append((o, va, fs))
    if t == 2: dyn = (o, fs)
def v2o(a):
    for o, v, fs in segs:
        if v <= a < v + fs: return o + a - v
tags = {}
for i in range(0, dyn[1], 16):
    tag, val = struct.unpack_from('<qQ', data, dyn[0] + i)
    if tag == 0: break
    tags.setdefault(tag, val)
REL = {}
for i in range(0, tags[8], 24):
    off, info, add = struct.unpack_from('<QQq', data, v2o(tags[7]) + i)
    if (info & 0xffffffff) == 1027: REL[off] = add
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
mode = sys.argv[2]
if mode == 'dis':
    start, n = int(sys.argv[3], 16), int(sys.argv[4])
    o = v2o(start)
    for ins in md.disasm(data[o:o + 4 * n], start):
        print('%x: %s %s' % (ins.address, ins.mnemonic, ins.op_str))
elif mode == 'vt':
    start, n = int(sys.argv[3], 16), int(sys.argv[4])
    for k in range(n):
        a = start + 8 * k
        print('%x +%#x: %s' % (a, a - start, hex(REL.get(a, 0))))
elif mode == 'str':
    a = int(sys.argv[3], 16); o = v2o(a)
    print(data[o:o + 120].split(b'\0')[0])
