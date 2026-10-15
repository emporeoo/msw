"""Select installed archive bytes without executing recovered game modules."""
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('hall_audit', OUT.parent / 'phase6a-hall-bootstrap/audit_sources.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
audit.OUT = OUT

if __name__ == '__main__':
    manifest = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']
    targets = sys.argv[1:]
    stems = [key.removesuffix('.bin') for key, row in manifest.items()
             if any(row['virtual_filename'].replace('\\', '/').endswith('/' + name) for name in targets)]
    assert len(stems) >= len(targets), ('missing source target', targets)
    sys.argv = [sys.argv[0], *stems]
    audit.main()
