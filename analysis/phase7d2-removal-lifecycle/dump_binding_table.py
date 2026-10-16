"""Decode the ARM64 `mapper` PyMethodDef table and each binding's virtual slots.

Table 0x28fd5c0..0x28feec0 (from 7D-1 arm64_dynamic_obstacle_target.json) holds
32-byte {ml_name, ml_meth, ml_flags, ml_doc} entries whose pointers are
R_AARCH64_RELATIVE relocations. For each binding we list `ldr xN,[xM,#imm]`
followed by `blr xN` within the binding body (up to the first RET) as candidate
virtual-slot dispatches on the mapper interface (vtable 0x276bd10).
Also resolves the mapper vtable slot -> implementation.
Usage: python -I dump_binding_table.py <libclient.so> <out.json>
"""
import json
import struct
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from scan_native_refs import EXPECTED, parse, relas, v2o  # noqa: E402
import hashlib  # noqa: E402

TABLE = (0x28fd5c0, 0x28feec0)
VTABLE = 0x276bd10


def cstr(data, segs, va):
    o = v2o(segs, va)
    return data[o:data.index(b"\0", o)].decode("latin1") if o is not None else None


def main():
    data = open(sys.argv[1], "rb").read()
    assert hashlib.sha256(data).hexdigest() == EXPECTED
    segs, dyn = parse(data)
    rel = {r[0]: r[3] for r in relas(data, segs, dyn) if r[1] == 1027}
    entries = []
    for slot in range(TABLE[0], TABLE[1], 32):
        name_p, meth_p = rel.get(slot), rel.get(slot + 8)
        if not name_p:
            continue
        name = cstr(data, segs, name_p)
        slots = []
        pc = meth_p
        regs = {}
        for _ in range(400):
            w, = struct.unpack_from("<I", data, pc)
            if w == 0xd65f03c0:
                break
            if (w & 0xffc00000) == 0xf9400000:  # LDR Xt,[Xn,#imm]
                regs[w & 31] = ((w >> 10) & 0xfff) * 8
            elif (w & 0xfffffc1f) == 0xd63f0000:  # BLR Xn
                r = (w >> 5) & 31
                if r in regs:
                    slots.append(hex(regs[r]))
            pc += 4
        entries.append({"name": name, "binding": hex(meth_p), "blr_slots": slots})
    vt = {}
    for off in range(0, 0x400, 8):
        if VTABLE + off in rel:
            vt[hex(off)] = hex(rel[VTABLE + off])
    json.dump({"library_sha256": EXPECTED, "table": [hex(t) for t in TABLE],
               "mapper_vtable": hex(VTABLE), "vtable_slots": vt, "bindings": entries},
              open(sys.argv[2], "w"), indent=1)
    want = {"0x58", "0x60", "0x80", "0x40", "0x30", "0x50", "0x48", "0x68", "0x70", "0x78"}
    for e in entries:
        if want & set(e["blr_slots"]) or "Remove" in e["name"] or "Add" in e["name"]:
            print(e["name"], e["binding"], e["blr_slots"][:6])
    print({k: vt.get(k) for k in sorted(want)})


if __name__ == "__main__":
    main()
