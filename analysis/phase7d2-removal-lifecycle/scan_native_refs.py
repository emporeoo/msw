"""Raw ARM64 reference scan for Phase 7D-2 remove-path targets.

Independent of Ghidra auto-analysis: decodes every aligned 32-bit word in the
executable PT_LOAD segment for BL/B/ADR/ADRP+ADD/ADRP+LDR references, and every
R_AARCH64_RELATIVE / ABS64 addend plus raw 8-byte data words for absolute
pointers (vtables, binding tables). ARM64 only; refuses any other ELF.

Usage: python -I scan_native_refs.py <libclient.so> <out.json> addr [addr...]
"""
import hashlib
import json
import struct
import sys

EXPECTED = "63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f"


def parse(data):
    if data[:4] != b"\x7fELF" or data[4] != 2:
        raise SystemExit("not ELF64")
    e_machine = struct.unpack_from("<H", data, 18)[0]
    if e_machine != 183:
        raise SystemExit("not AArch64")
    phoff, = struct.unpack_from("<Q", data, 32)
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    segs = []
    dyn = None
    for i in range(phnum):
        p_type, p_flags, off, vaddr, paddr, filesz, memsz, align = struct.unpack_from(
            "<IIQQQQQQ", data, phoff + i * phentsize)
        if p_type == 1:
            segs.append((p_flags, off, vaddr, filesz, memsz))
        elif p_type == 2:
            dyn = (off, filesz)
    return segs, dyn


def v2o(segs, va):
    for _, off, vaddr, filesz, _ in segs:
        if vaddr <= va < vaddr + filesz:
            return off + va - vaddr
    return None


def o2v(segs, fo):
    for _, off, vaddr, filesz, _ in segs:
        if off <= fo < off + filesz:
            return vaddr + fo - off
    return None


def relas(data, segs, dyn):
    tags = {}
    off, size = dyn
    for i in range(0, size, 16):
        tag, val = struct.unpack_from("<qQ", data, off + i)
        if tag == 0:
            break
        tags.setdefault(tag, val)
    out = []
    for addr_tag, size_tag in ((7, 8), (23, 2)):  # DT_RELA/RELASZ, DT_JMPREL/PLTRELSZ
        if addr_tag in tags:
            base = v2o(segs, tags[addr_tag])
            for i in range(0, tags[size_tag], 24):
                r_off, r_info, r_add = struct.unpack_from("<QQq", data, base + i)
                out.append((r_off, r_info & 0xffffffff, r_info >> 32, r_add))
    return out


def sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def main():
    lib, out_path = sys.argv[1], sys.argv[2]
    targets = {int(a, 16): a for a in sys.argv[3:]}
    data = open(lib, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    if sha != EXPECTED:
        raise SystemExit("wrong library " + sha)
    segs, dyn = parse(data)
    hits = {a: {"bl": [], "b": [], "adr": [], "adrp_pair": [], "reloc": [], "raw_ptr": []}
            for a in targets.values()}
    exe = [s for s in segs if s[0] & 1]
    for _, off, vaddr, filesz, _ in exe:
        words = struct.unpack_from("<%dI" % (filesz // 4), data, off)
        n = len(words)
        for i, w in enumerate(words):
            pc = vaddr + i * 4
            top = w & 0xfc000000
            if top in (0x94000000, 0x14000000):
                t = pc + sx(w & 0x3ffffff, 26) * 4
                if t in targets:
                    hits[targets[t]]["bl" if top == 0x94000000 else "b"].append(hex(pc))
            elif (w & 0x9f000000) == 0x10000000:  # ADR
                imm = ((w >> 29) & 3) | (((w >> 5) & 0x7ffff) << 2)
                t = pc + sx(imm, 21)
                if t in targets:
                    hits[targets[t]]["adr"].append(hex(pc))
            elif (w & 0x9f000000) == 0x90000000:  # ADRP
                rd = w & 31
                imm = ((w >> 29) & 3) | (((w >> 5) & 0x7ffff) << 2)
                page = (pc & ~0xfff) + (sx(imm, 21) << 12)
                for j in range(i + 1, min(i + 8, n)):
                    w2 = words[j]
                    if (w2 & 0xffc00000) == 0x91000000 and ((w2 >> 5) & 31) == rd:  # ADD imm
                        t = page + ((w2 >> 10) & 0xfff)
                        if t in targets:
                            hits[targets[t]]["adrp_pair"].append(hex(pc))
                        break
                    if (w2 & 0xffc00000) == 0xf9400000 and ((w2 >> 5) & 31) == rd:  # LDR x, [rd,#]
                        t = page + ((w2 >> 10) & 0xfff) * 8
                        if t in targets:
                            hits[targets[t]]["adrp_pair"].append(hex(pc) + "(ldr-slot)")
                        break
    for r_off, r_type, r_sym, r_add in relas(data, segs, dyn):
        if r_add in targets:
            hits[targets[r_add]]["reloc"].append({"slot": hex(r_off), "type": r_type})
    for _, off, vaddr, filesz, _ in segs:
        if _ & 1:
            continue
        for i in range(0, filesz - 7, 8):
            v, = struct.unpack_from("<Q", data, off + i)
            if v in targets:
                hits[targets[v]]["raw_ptr"].append(hex(vaddr + i))
    json.dump({"library_sha256": sha, "abi": "arm64-v8a",
               "segments": [[hex(s[2]), s[3], s[0]] for s in segs],
               "method": "raw word decode of exec PT_LOAD + RELA addends + raw data words",
               "hits": hits}, open(out_path, "w"), indent=1)
    for a, h in hits.items():
        print(a, {k: len(v) for k, v in h.items()}, h)


if __name__ == "__main__":
    main()
