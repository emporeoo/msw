"""Read and fingerprint recovered source as text, without importing game modules."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
OUT = Path(__file__).resolve().parent
manifest_path = ROOT / 'recovered-client/original_manifest.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
evidence_path = OUT / 'source_evidence.json'
evidence = json.loads(evidence_path.read_text(encoding='utf-8')) if evidence_path.exists() else {}
for spec in sys.argv[1:]:
    parts = spec.split(':')
    stem = parts[0]
    path = ROOT / 'recovered-client/original/py' / (stem + '.py')
    data = path.read_bytes()
    lines = data.decode('utf-8').splitlines()
    start = int(parts[1]) if len(parts) > 1 else 1
    end = int(parts[2]) if len(parts) > 2 else len(lines)
    meta = manifest['inputs'][stem + '.bin']
    item = evidence.setdefault(stem, {'path': str(path), 'virtual_filename': meta['virtual_filename'], 'sha256': hashlib.sha256(data).hexdigest(), 'ranges': []})
    span = {'start': start, 'end': min(end, len(lines)), 'text': '\n'.join(lines[start - 1:end])}
    if span not in item['ranges']:
        item['ranges'].append(span)
    print(meta['virtual_filename'])
    for num, line in enumerate(lines[start - 1:end], start):
        print(f'{stem}:{num}: {line}')
evidence_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
