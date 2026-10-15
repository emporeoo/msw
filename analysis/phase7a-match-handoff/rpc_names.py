"""Index server RPC names called by recovered client sources (static text scan only)."""
import json
from pathlib import Path
import re
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.activities import rpc_index

PATTERNS = [re.compile(p) for p in (
    r"CallServerMethod\(\s*'(\w+)'", r"call_server_method\(\s*'(\w+)'",
    r"CallCombatServiceMethod\(\s*'(\w+)'", r"\.Call\w*Method\(\s*'(\w+)'")]

if __name__ == '__main__':
    names = set()
    for path in (ROOT / 'recovered-client/original/py').glob('*.py'):
        text = path.read_text(encoding='utf8', errors='replace')
        if 'Method(' not in text and 'method(' not in text:
            continue
        for pattern in PATTERNS:
            names.update(pattern.findall(text))
    index = {str(rpc_index(n)): n for n in sorted(names)}
    (OUT / 'private/rpc_names.json').write_text(json.dumps(index, indent=1) + '\n')
    print(len(index), 'names indexed')
