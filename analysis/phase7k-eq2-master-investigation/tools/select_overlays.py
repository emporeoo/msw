"""Select gameplay-relevant entries of the installed 3.23.1327 updater and decode them as data.

The entry list comes from the accepted runtime-alignment diff. Decoding uses the project
decoder (``tools/msw_script_decoder.py``), which never imports or executes recovered code.
Decoded sources go only to the ignored ``private/active-source`` directory.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PHASE = Path(__file__).resolve().parents[1]
ROOT = PHASE.parents[1]
PREFIXES = ('gcore/', 'both/', 'game_data/', 'game_data_langs/en/', 'gvisual/')


def select():
    diff = json.loads((ROOT / 'analysis/runtime-alignment/updated_script_diff.json').read_text(encoding='utf-8'))
    out = []
    for x in diff['entries']:
        vf = (x.get('virtual_filename') or '').replace('\\', '/')
        m = re.search(r'/script/(?:full|patch)/script/(.*)$', vf)
        v = m.group(1) if m else vf
        if v.startswith(PREFIXES):
            out.append(dict(entry=x['entry_id'], virtual=v, status=x['status'], runtime_sha256=x['runtime_sha256']))
    return out


def main():
    rows = select()
    (PHASE / 'data').mkdir(exist_ok=True)
    (PHASE / 'data/active_overlay_selection.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    if '--decode' in sys.argv:
        blobs = [str(ROOT / 'analysis/runtime-alignment/extract-work/extracted/blobs' / (r['entry'] + '.bin'))
                 for r in rows]
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as fh:
            json.dump(blobs, fh)
        subprocess.run([sys.executable, str(ROOT / 'tools/msw_script_decoder.py'), '--manifest', fh.name,
                        '--out', str(PHASE / 'private/active-source')], check=True, cwd=ROOT)
    print(len(rows), 'overlay entries selected')


if __name__ == '__main__':
    main()
