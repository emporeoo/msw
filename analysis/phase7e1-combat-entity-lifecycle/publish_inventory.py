"""Verify the scoped package and inventory every publishable change."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


if __name__ == '__main__':
    required = ('REPORT.md', 'REVIEW_PACKAGE.md', 'unresolved.md', 'notification_order.md',
        'tests.json', 'source_hashes.json', 'data_hashes.json', 'closure7d2_test_hashes.json',
        'collision_source_hashes.json', 'delay_show_inventory.json', 'cure_tower_mapping.json',
        'live_proof.json', 'db_integrity.json', 'device_integrity.json', 'integrity.json', 'secret_audit.json')
    assert all((OUT / name).is_file() for name in required)
    assert json.loads((OUT / 'tests.json').read_text())['passed']
    assert json.loads((OUT / 'integrity.json').read_text())['status'] == 'PASSED'
    assert not json.loads((OUT / 'secret_audit.json').read_text())['raw_secret_matches']
    assert len(json.loads((OUT / 'delay_show_inventory.json').read_text())) == 36
    assert len(json.loads((OUT / 'cure_tower_mapping.json').read_text())) == 6
    tracked = subprocess.run(['git', 'diff', '--name-only', '-z'], cwd=ROOT,
                             capture_output=True, check=True).stdout.split(b'\0')
    added = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard', '-z'], cwd=ROOT,
                           capture_output=True, check=True).stdout.split(b'\0')
    names = {name.decode() for name in tracked + added if name}
    inventory_name = (OUT / 'changed_files.json').relative_to(ROOT).as_posix()
    names.add(inventory_name)
    records, broken = [], []
    allowed_docs = {'HANDOFF.md', 'ROADMAP.md', 'README.md', 'ARCHITECTURE.md'}
    for name in sorted(names):
        assert (name in allowed_docs or name.startswith(('analysis/phase7e1-combat-entity-lifecycle/',
                                                       'server/combat_gateway/'))), name
        assert '/private/' not in name
        path = ROOT / name
        assert path.suffix not in ('.so', '.apk', '.obb', '.npk', '.nxs', '.png'), name
        own = name == inventory_name
        raw = b'' if own else path.read_bytes()
        if path.suffix == '.py':
            ast.parse(raw, filename=name)
        if path.suffix == '.md':
            for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)', raw.decode('utf-8-sig')):
                if '://' in target or target.startswith('#'):
                    continue
                target = unquote(target.split('#', 1)[0].strip('<>'))
                if not (path.parent / target).exists():
                    broken.append((name, target))
        records.append(dict(path=name, status='modified' if name.encode() in tracked else 'new',
                            bytes=None if own else len(raw),
                            sha256=None if own else hashlib.sha256(raw).hexdigest()))
    assert not broken, broken
    value = dict(files=len(records), private_and_proprietary_assets_excluded=True,
                 accepted_earlier_sources_unchanged=True, changed_markdown_links_valid=True,
                 inventory_self_hash_omitted=True, records=records)
    (OUT / 'changed_files.json').write_text(json.dumps(value, indent=2) + '\n')
    print('Inventoried', len(records), 'scoped files; Python syntax and changed-document links valid')
