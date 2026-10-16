"""Select active archive modules without executing recovered game code."""
import importlib.util
from pathlib import Path

OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('phase7a_audit', OUT.parent / 'phase7a-match-handoff/audit_sources.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
previous.audit.OUT = OUT

if __name__ == '__main__':
    import json
    import sys
    manifest = json.loads((previous.ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']
    targets = sys.argv[1:]
    stems = [key.removesuffix('.bin') for key, row in manifest.items()
             if any(row['virtual_filename'].replace('\\', '/').endswith('/' + name) for name in targets)]
    assert len(stems) == len(targets), ('missing/ambiguous target', targets)
    sys.argv = [sys.argv[0], *stems]
    previous.audit.main()
