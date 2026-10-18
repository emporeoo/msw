"""Find the ARM64 Aggregate binding using the exact image's relocations."""
import json
import struct
from baseline import ROOT, PHASE, load, sha

EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
path = ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so'
if sha(path) != EXPECTED:
    raise ValueError('wrong ARM64 image')
data = path.read_bytes()
reader = load('arm64_elf_reader', ROOT / 'analysis/phase7d2-removal-lifecycle/scan_native_refs.py')
segs, dyn = reader.parse(data)
relocs = {offset: add for offset, kind, _, add in reader.relas(data, segs, dyn) if kind == 1027}
strings, cursor = [], 0
while (cursor := data.find(b'Aggregate\0', cursor)) >= 0:
    strings.append(reader.o2v(segs, cursor))
    cursor += 10
rows = []
for slot, value in relocs.items():
    if value in strings:
        rows.append(dict(string=hex(value), slot=hex(slot),
                         function=hex(relocs.get(slot + 8, 0))))
out = dict(library_sha256=EXPECTED, rows=rows)
with (PHASE / 'native_binding.json').open('x', encoding='utf-8') as stream:
    json.dump(out, stream, indent=2)
    stream.write('\n')
print(json.dumps(out, indent=2))
