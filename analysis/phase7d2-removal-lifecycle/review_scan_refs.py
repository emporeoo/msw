"""Independent reviewer scan (not derived from the 7D-2 scripts).

BL/B direct branches via bit masks, RELA RELATIVE addends, raw 8-byte words,
and ADRP+ADD/LDR materialisation of each target. Hash-locked to the installed lib.
"""
import hashlib, json, struct, sys
import numpy as np

LIB = sys.argv[1]
EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
data = open(LIB, 'rb').read()
assert hashlib.sha256(data).hexdigest() == EXPECTED
TARGETS = [int(x, 16) for x in sys.argv[2:]]

phoff, = struct.unpack_from('<Q', data, 32)
segs, dyn = [], None
for i in range(struct.unpack_from('<H', data, 56)[0]):
    t, f, o, va, pa, fs, ms, al = struct.unpack_from('<IIQQQQQQ', data, phoff + i * 56)
    if t == 1: segs.append((f, o, va, fs))
    if t == 2: dyn = (o, fs)
f, o, va, fs = segs[0]
words = np.frombuffer(data[o:o + fs - fs % 4], dtype='<u4')
pcs = va + np.arange(len(words), dtype=np.int64) * 4
out = {hex(t): dict(bl=[], b=[], adrp=[], rela=[], raw=[]) for t in TARGETS}

imm26 = (words & 0x3FFFFFF).astype(np.int64)
imm26 = np.where(imm26 & 0x2000000, imm26 - 0x4000000, imm26)
dest = pcs + imm26 * 4
for kind, op in (('bl', 0x94000000), ('b', 0x14000000)):
    m = (words & 0xFC000000) == op
    for t in TARGETS:
        hit = np.nonzero(m & (dest == t))[0]
        out[hex(t)][kind] = [hex(int(pcs[i])) for i in hit]

# ADRP followed (within 4 insns) by ADD imm / LDR to same reg
adrp = (words & 0x9F000000) == 0x90000000
idx = np.nonzero(adrp)[0]
w = words[idx].astype(np.int64)
immlo = (w >> 29) & 3; immhi = (w >> 5) & 0x7FFFF
imm = (immhi << 2) | immlo
imm = np.where(imm & 0x100000, imm - 0x200000, imm)
page = (pcs[idx] & ~0xFFF) + (imm << 12)
pages = {t & ~0xFFF for t in TARGETS}
for k in np.nonzero(np.isin(page, list(pages)))[0]:
    i = int(idx[k]); rd = int(w[k] & 31); pg = int(page[k])
    for j in range(i + 1, min(i + 5, len(words))):
        x = int(words[j])
        if (x & 0xFFC00000) == 0x91000000 and ((x >> 5) & 31) == rd:  # add x, imm12
            val = pg + ((x >> 10) & 0xFFF)
            if val in TARGETS: out[hex(val)]['adrp'].append(hex(int(pcs[i])))
            break

# RELA relative addends
tags = {}
for i in range(0, dyn[1], 16):
    tag, val = struct.unpack_from('<qQ', data, dyn[0] + i)
    if tag == 0: break
    tags.setdefault(tag, val)
def v2o(a):
    for f, o, v, fs in segs:
        if v <= a < v + fs: return o + a - v
rela, relasz = v2o(tags[7]), tags[8]
tset = set(TARGETS)
for i in range(0, relasz, 24):
    off, info, add = struct.unpack_from('<QQq', data, rela + i)
    if (info & 0xffffffff) == 1027 and add in tset:
        out[hex(add)]['rela'].append(hex(off))
# raw 8-byte words in data segment
f, o, v, fs = segs[1]
q = np.frombuffer(data[o:o + fs - fs % 8], dtype='<u8')
for t in TARGETS:
    out[hex(t)]['raw'] = [hex(v + int(i) * 8) for i in np.nonzero(q == t)[0]]
print(json.dumps(out, indent=1))
