"""Summarize hash-gated read-only native exports without publishing proprietary code."""
import json
from baseline import PHASE, sha

names = ('binding', 'core', 'selection', 'predicates', 'addunit', 'addcore', 'constructor')
files = ('native-aggregate-binding.txt', 'native-aggregate-core.txt',
         'native-aggregate-selection.txt', 'native-aggregate-predicates.txt',
         'native-add-unit.txt', 'native-add-unit-core.txt', 'native-unit-constructor.txt')
rows = {}
for name, filename in zip(names, files):
    log = PHASE / 'private' / ('ghidra-' + name + '.log')
    export = PHASE / 'private' / filename
    assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in log.read_text()
    assert export.read_text().startswith('cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c')
    rows[name] = dict(log_sha256=sha(log), export_sha256=sha(export))
record = dict(tier='CONFIRMED ARM64 static instructions; no runtime boundary differential',
    library_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f',
    program='arm64-final:/arm64-mapped.bin', readonly=True, noanalysis=True,
    exports=rows, armv7_used=False, dedicated_server_parity='UNKNOWN')
with (PHASE / 'native_verified.json').open('x', encoding='utf-8') as stream:
    json.dump(record, stream, indent=2)
    stream.write('\n')
print('Seven hash-gated read-only ARM64 exports verified')
