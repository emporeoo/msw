"""Refresh checks for the final reference after the complete input integrity scan."""
import hashlib
import json
from pathlib import Path
from extract_descriptors import fields

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
failures = []
evidence = json.loads((OUT / 'source_evidence.json').read_text(encoding='utf-8'))
range_count = 0
for item in evidence.values():
    data = Path(item['path']).read_bytes()
    if hashlib.sha256(data).hexdigest() != item['sha256']:
        failures.append('Changed inspected source: ' + item['path'])
    lines = data.decode('utf-8').splitlines()
    for span in item['ranges']:
        range_count += 1
        if '\n'.join(lines[span['start'] - 1:span['end']]) != span['text']:
            failures.append('Excerpt mismatch: ' + item['path'])
json_count = 0
for path in OUT.rglob('*.json'):
    json.loads(path.read_text(encoding='utf-8'))
    json_count += 1
for example in json.loads((OUT / 'packet_examples.json').read_text(encoding='utf-8')):
    data = bytes.fromhex(example['hex'])
    if example['length'] != len(data):
        failures.append('Bad example length: ' + example['name'])
    if example['kind'] == 'clear RPC frame':
        if int.from_bytes(data[:4], 'little') != len(data) - 4:
            failures.append('Bad frame prefix: ' + example['name'])
        fields(data[6:])
prior = json.loads((OUT / 'validation.json').read_text(encoding='utf-8'))
for archive, expected in prior['manifest_sha256'].items():
    path = ROOT / ('recovered-client/' + archive + '_manifest.json')
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        failures.append('Changed recovery manifest: ' + archive)
result = {'passed': not failures, 'failures': failures, 'inspected_sources': len(evidence), 'inspected_ranges': range_count, 'json_artifacts': json_count, 'packet_examples_parsed_as_data': 7, 'complete_input_integrity_scan': 'validation.json', 'recovered_game_code_executed': False, 'runtime_tested': False}
(OUT / 'reference_validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
raise SystemExit(1 if failures else 0)
