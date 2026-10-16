"""Find native code that could reach mapper slot +0x80 (RemoveBuilding) virtually.

1. Every ADRP+LDR that loads the mapper singleton global 0x2e57500 (the only
   source of the mapper object used by the Python binding) anywhere in the exec
   segment, grouped by containing function (heuristic start).
2. Every `ldr Xt,[Xn,#0x80]` followed within 6 instructions by `blr Xt` in the
   mapper code range, plus every such dispatch in functions found in (1).
3. Also enumerates loads of the global outside the binding range and lists the
   distinct virtual slots each such function dispatches on the loaded object.
Usage: python -I scan_virtual_dispatch.py <libclient.so> <out.json>
"""
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from scan_native_refs import EXPECTED, parse, sx  # noqa: E402

GLOBAL = 0x2e57500
MAPPER_RANGE = (0xa00000, 0xa80000)
BINDING_RANGE = (0xa0f000, 0xa25000)  # PyMethodDef targets 0xa0f854..0xa2476c


def func_start(words, base, idx):
    i = idx - 1
    while i > 0:
        w = words[i]
        if w == 0xd65f03c0 or (w & 0xfc000000) == 0x14000000 or (w & 0xfffffc1f) == 0xd61f0000:
            j = i + 1
            while words[j] in (0, 0xd503201f):
                j += 1
            if j <= idx:
                return base + j * 4
        i -= 1
    return base


def main():
    data = open(sys.argv[1], "rb").read()
    assert hashlib.sha256(data).hexdigest() == EXPECTED
    segs, _ = parse(data)
    _, off, vaddr, filesz, _ = [s for s in segs if s[0] & 1][0]
    words = struct.unpack_from("<%dI" % (filesz // 4), data, off)
    n = len(words)
    loads = []
    for i, w in enumerate(words):
        if (w & 0x9f000000) != 0x90000000:
            continue
        pc = vaddr + i * 4
        rd = w & 31
        imm = ((w >> 29) & 3) | (((w >> 5) & 0x7ffff) << 2)
        page = (pc & ~0xfff) + (sx(imm, 21) << 12)
        if page != GLOBAL & ~0xfff:
            continue
        for j in range(i + 1, min(i + 24, n)):
            w2 = words[j]
            if (w2 & 0xffc00000) == 0xf9400000 and ((w2 >> 5) & 31) == rd and page + ((w2 >> 10) & 0xfff) * 8 == GLOBAL:
                loads.append((pc, func_start(words, vaddr, i)))
                break
            if (w2 & 0x1f) == rd and (w2 & 0xffc00000) != 0xf9000000:
                break
    funcs = {}
    for pc, fs in loads:
        funcs.setdefault(fs, []).append(hex(pc))

    def dispatches(start, limit=4000):
        out = []
        regs = {}
        for k in range((start - vaddr) // 4, min((start - vaddr) // 4 + limit, n)):
            w = words[k]
            if w == 0xd65f03c0 and k > (start - vaddr) // 4 + 2:
                break
            if (w & 0xffc00000) == 0xf9400000:
                regs[w & 31] = (((w >> 10) & 0xfff) * 8, k)
            elif (w & 0xfffffc1f) == 0xd63f0000:
                r = (w >> 5) & 31
                if r in regs and k - regs[r][1] <= 6:
                    out.append((hex(vaddr + k * 4), hex(regs[r][0])))
        return out

    report = {"library_sha256": EXPECTED, "global": hex(GLOBAL), "functions_loading_global": []}
    for fs in sorted(funcs):
        d = dispatches(fs)
        report["functions_loading_global"].append({
            "start": hex(fs), "in_binding_range": BINDING_RANGE[0] <= fs < BINDING_RANGE[1],
            "loads": funcs[fs], "slot_0x80_dispatch": [x for x in d if x[1] == "0x80"],
            "slots": sorted({x[1] for x in d})})
    s80 = []
    for k in range((MAPPER_RANGE[0] - vaddr) // 4, (MAPPER_RANGE[1] - vaddr) // 4):
        w = words[k]
        if (w & 0xffc00000) == 0xf9400000 and ((w >> 10) & 0xfff) * 8 == 0x80:
            rt = w & 31
            for j in range(k + 1, k + 7):
                w2 = words[j]
                if (w2 & 0xfffffc1f) == 0xd63f0000 and ((w2 >> 5) & 31) == rt:
                    s80.append({"site": hex(vaddr + j * 4), "func": hex(func_start(words, vaddr, k))})
                    break
                if (w2 & 31) == rt:
                    break
    report["mapper_range_slot_0x80_blr"] = s80
    json.dump(report, open(sys.argv[2], "w"), indent=1)
    print("functions loading global:", len(funcs),
          "outside binding range:", sum(1 for f in funcs if not BINDING_RANGE[0] <= f < BINDING_RANGE[1]))
    for f in report["functions_loading_global"]:
        if not f["in_binding_range"] or f["slot_0x80_dispatch"]:
            print(f["start"], f["in_binding_range"], f["loads"][:3], f["slot_0x80_dispatch"], f["slots"][:12])
    print("mapper-range +0x80 blr sites:", len(s80))
    for s in s80:
        print(s)


if __name__ == "__main__":
    main()
