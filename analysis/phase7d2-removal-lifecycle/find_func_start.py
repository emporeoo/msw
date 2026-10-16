"""Heuristic ARM64 function-start finder for call sites (exec segment vaddr == file offset).

Walks backward from each address to the nearest preceding RET / unconditional B /
BR that ends a function, skipping alignment padding, and reports the next word.
Results are candidates only: every one is confirmed by reading its Ghidra export.
Usage: python -I find_func_start.py <libclient.so> addr...
"""
import struct
import sys

RET = 0xd65f03c0


def ends(w):
    return w == RET or (w & 0xfc000000) == 0x14000000 or (w & 0xfffffc1f) == 0xd61f0000


def main():
    data = open(sys.argv[1], "rb").read()
    for a in sys.argv[2:]:
        pc = int(a, 16)
        p = pc - 4
        while p > 0:
            w, = struct.unpack_from("<I", data, p)
            if ends(w):
                s = p + 4
                while struct.unpack_from("<I", data, s)[0] in (0, 0xd503201f):
                    s += 4
                if s <= pc:
                    print(a, hex(s), "dist", pc - s)
                    break
            p -= 4


if __name__ == "__main__":
    main()
