"""Find virtual slot+8 (deleting-dtor) dispatch sites: ldr xV,[xO]; ldr xF,[xV,#8]; blr xF in a range."""
import hashlib, struct, sys, capstone
data = open(sys.argv[1], 'rb').read()
assert hashlib.sha256(data).hexdigest().startswith('63a1f6e4')
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
ins = [None] * ((hi - lo) // 4)
for k in range(len(ins)):
    w = data[lo + 4 * k: lo + 4 * k + 4]
    r = list(md.disasm(w, lo + 4 * k))
    ins[k] = (r[0].mnemonic, r[0].op_str) if r else ('?', '')
hits = []
for k, (m, op) in enumerate(ins):
    if m != 'blr': continue
    reg = op.strip()
    for j in range(k - 1, max(k - 6, -1), -1):
        mj, oj = ins[j]
        if mj == 'ldr' and oj.startswith(reg + ',') and oj.endswith(', #8]'):
            hits.append(hex(lo + 4 * k)); break
        if oj.startswith(reg + ','): break
print(len(hits)); print(' '.join(hits))
