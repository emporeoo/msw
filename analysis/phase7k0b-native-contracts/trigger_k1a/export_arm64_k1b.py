"""Hash-gated, read-only/noanalysis ARM64 exports for 7K-1B; raw output stays private.

Same command and gates as phase7j0 export_native_sight.py, with outputs routed to this
phase so no older phase folder gains files. The interactive Ghidra MCP session (ARMv7)
is never used. Usage: export_arm64_k1b.py <label> 0x<addr> [...]
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PHASE = HERE.parent
ROOT = PHASE.parents[1]
PRIVATE = PHASE / 'private' / 'native'
SCRIPTS = PHASE.parent / 'phase7j0-native-movement'
GHIDRA = ROOT / 'tools/ghidra_12.1.4_PUBLIC'
JAVA = 'C:/Program Files/Java/jdk-26.0.2.1/bin/java.exe'
EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
MAPPED = 'cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c'
EXPORTER = 'ffb16ef1781802c41bcb8817b2d012ea792e6166bfade06f560f19add265d273'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    label, *addresses = sys.argv[1:]
    assert re.fullmatch('[a-z0-9-]+', label)
    assert addresses and all(re.fullmatch('0x[0-9a-f]+', a) for a in addresses)
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == EXPECTED
    assert sha(SCRIPTS / 'ExportMovement.java') == EXPORTER
    stem = PRIVATE / ('k1b-' + label)
    export, log = stem.with_suffix('.txt'), PRIVATE / ('k1b-' + label + '-ghidra.log')
    console = PRIVATE / ('k1b-' + label + '-console.txt')
    meta = HERE / ('k1b-export-' + label + '.json')
    assert not any(p.exists() for p in (export, log, console, meta)), 'fresh label required'
    PRIVATE.mkdir(parents=True, exist_ok=True)
    command = [
        JAVA, '-Djava.system.class.loader=ghidra.GhidraClassLoader', '-Dfile.encoding=UTF8',
        '-Dapplication.settingsdir=' + str(PRIVATE / 'sol-ghidra-settings'),
        '-Dapplication.cachedir=' + str(PRIVATE / 'sol-ghidra-cache'), '-Xmx2G',
        '-cp', str(GHIDRA / 'Ghidra/Framework/Utility/lib/Utility.jar'),
        'ghidra.Ghidra', 'ghidra.app.util.headless.AnalyzeHeadless',
        str(ROOT / 'analysis/phase5b-connect-reply/native/project'), 'arm64-final',
        '-process', 'arm64-mapped.bin', '-readOnly', '-noanalysis',
        '-scriptPath', str(SCRIPTS), '-postScript', 'ExportMovement.java', str(export),
        *addresses, '-log', str(log), '-scriptlog', str(PRIVATE / ('k1b-' + label + '-script.log'))]
    with console.open('wb') as output:
        result = subprocess.run(command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, timeout=400)
    assert result.returncode == 0 and export.is_file(), 'headless export failed; inspect private console'
    assert export.read_text(encoding='utf-8').startswith(MAPPED)
    assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in log.read_text(encoding='utf-8')
    record = dict(native_sha256=EXPECTED, mapped_sha256=MAPPED, program='arm64-final:/arm64-mapped.bin',
                  readonly=True, noanalysis=True, armv7_used=False, addresses=addresses,
                  ghidra=GHIDRA.name, java=JAVA,
                  files={p.relative_to(ROOT).as_posix(): sha(p) for p in (export, log, console)},
                  exporter_sha256=sha(Path(__file__)), export_script_sha256=EXPORTER)
    meta.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(label=label, functions=len(addresses), verified=True, export_sha256=sha(export))))


if __name__ == '__main__':
    main()
