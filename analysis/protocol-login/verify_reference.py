"""Verify preserved inputs and generated reference data without executing game code."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

failures = []
counts = {'source_blobs': 0, 'py': 0, 'pyc': 0, 'inspected_ranges': 0, 'packages': 0}
manifest_hashes = {}
baseline_manifests = json.loads((ROOT / 'analysis/revival-diff/input_fingerprints.json').read_text(encoding='utf-8'))
for archive in ['original', 'revival']:
    path = ROOT / ('recovered-client/' + archive + '_manifest.json')
    manifest_hashes[archive] = sha(path)
    if manifest_hashes[archive] != baseline_manifests[archive + '_manifest.json']:
        failures.append({'path': str(path), 'issue': 'manifest differs from Phase 3 fingerprint'})
    manifest = json.loads(path.read_text(encoding='utf-8'))
    for name, item in manifest['inputs'].items():
        path = Path(item['source_path'])
        if sha(path) != item['source_sha256']:
            failures.append({'path': str(path), 'issue': 'source blob hash mismatch'})
        counts['source_blobs'] += 1
        for kind in ['py', 'pyc']:
            if not item.get(kind):
                continue
            path = ROOT / 'recovered-client' / item[kind]
            if sha(path) != item['sha256'][kind]:
                failures.append({'path': str(path), 'issue': kind + ' hash mismatch'})
            counts[kind] += 1

evidence = json.loads((OUT / 'source_evidence.json').read_text(encoding='utf-8'))
for item in evidence.values():
    path = Path(item['path'])
    if sha(path) != item['sha256']:
        failures.append({'path': str(path), 'issue': 'inspected source changed'})
    lines = path.read_text(encoding='utf-8').splitlines()
    for span in item['ranges']:
        if '\n'.join(lines[span['start'] - 1:span['end']]) != span['text']:
            failures.append({'path': str(path), 'issue': 'source excerpt mismatch', 'start': span['start']})
        counts['inspected_ranges'] += 1

for item in json.loads((OUT / 'asset_evidence.json').read_text(encoding='utf-8')):
    if sha(Path(item['path'])) != item['sha256']:
        failures.append({'path': item['path'], 'issue': 'package changed'})
    counts['packages'] += 1
binary = ROOT / 'extracted-apk/lib/armeabi-v7a/libclient.so'
binary_hash = sha(binary)
if binary_hash != '08cbbe407ac2bb579d2993157ecefe748e03a1311a55da99e81064fd67a2c5e9':
    failures.append({'path': str(binary), 'issue': 'native binary mismatch'})

for item in json.loads((OUT / 'packet_examples.json').read_text(encoding='utf-8')):
    data = bytes.fromhex(item['hex'])
    if len(data) != item['length']:
        failures.append({'example': item['name'], 'issue': 'length mismatch'})
    if item['kind'] == 'clear RPC frame' and int.from_bytes(data[:4], 'little') != len(data) - 4:
        failures.append({'example': item['name'], 'issue': 'frame prefix mismatch'})

native = json.loads((OUT / 'native_descriptors.json').read_text(encoding='utf-8'))
for descriptor in native['descriptors']:
    path = OUT / ('native/' + descriptor['name'] + '.descriptor.bin')
    if sha(path) != descriptor['sha256'] or path.stat().st_size != descriptor['size']:
        failures.append({'path': str(path), 'issue': 'native descriptor mismatch'})

artifact_json = []
for path in OUT.rglob('*.json'):
    if path.name == 'validation.json':
        continue
    json.loads(path.read_text(encoding='utf-8'))
    artifact_json.append(str(path.relative_to(OUT)))

result = {'date': '2026-10-14', 'method': 'hash comparison to existing recovery manifests, static excerpts/descriptors/frame consistency', 'counts': counts, 'manifest_sha256': manifest_hashes, 'binary_sha256': binary_hash, 'artifact_json_count': len(artifact_json), 'failures': failures, 'passed': not failures, 'runtime_tested': False, 'recovered_game_code_executed': False}
(OUT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
raise SystemExit(1 if failures else 0)
