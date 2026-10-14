"""Verify input integrity and reconstruct every changed source from its text diff."""

from collections import Counter
import json
from pathlib import Path
import re

from build_diff import OUT, RECOVERED, sha


def main():
    fingerprints = json.loads((OUT / 'input_fingerprints.json').read_text())
    verified = Counter()
    for archive in ('original', 'revival'):
        name = archive + '_manifest.json'
        data = (RECOVERED / name).read_bytes()
        assert sha(data) == fingerprints[name], name
        for entry in json.loads(data)['inputs'].values():
            assert sha(Path(entry['source_path']).read_bytes()) == entry['source_sha256']
            verified[archive + '_input_blobs'] += 1
            for kind in ('py', 'pyc'):
                if entry[kind]:
                    assert sha((RECOVERED / entry[kind]).read_bytes()) == entry['sha256'][kind]
                    verified[archive + '_' + kind] += 1
    mapping = json.loads((OUT / 'file_mapping.json').read_text())['files']
    summary = json.loads((OUT / 'diff_summary.json').read_text())
    assert len(mapping) == len(summary['files']) == 988
    assert len({r['revival_blob'] for r in mapping}) == 988
    statuses = Counter()
    for row, diff in zip(mapping, summary['files']):
        assert all(diff[k] == v for k, v in row.items())
        statuses[row['comparison_status']] += 1
        if row['original_virtual_filename']:
            assert row['original_virtual_filename'].replace('\\', '/').rsplit('/script/', 1)[-1] == row['virtual_filename']
        a = Path(row['original_source_path']).read_text(encoding='utf8').splitlines(keepends=True)[4:] if row['original_source_path'] else []
        b = Path(row['revival_source_path']).read_text(encoding='utf8').splitlines(keepends=True)[4:]
        assert len(b) - len(a) == diff['added_lines'] - diff['removed_lines']
        if row['comparison_status'] == 'identical':
            assert a == b
            continue
        lines = (OUT / diff['diff_path']).read_text(encoding='utf8').splitlines(keepends=True)[2:]
        rebuilt, position, additions, removals = [], 0, 0, 0
        for line in lines:
            hunk = re.match(r'@@ -(\d+),\d+ \+\d+,\d+ @@', line)
            if hunk:
                start = max(int(hunk[1]) - 5, 0)
                assert start >= position
                rebuilt.extend(a[position:start])
                position = start
            elif line.startswith(' '):
                assert a[position] == line[1:]
                rebuilt.append(line[1:])
                position += 1
            elif line.startswith('-'):
                assert a[position] == line[1:]
                position += 1
                removals += 1
            elif line.startswith('+'):
                rebuilt.append(line[1:])
                additions += 1
            elif not line.startswith('\\'):
                raise ValueError('unexpected diff line')
        rebuilt.extend(a[position:])
        assert rebuilt == b, row['virtual_filename']
        assert additions == diff['added_lines'] and removals == diff['removed_lines']
        # Regions independently describe the same edit, including unchanged gaps.
        rebuilt, position = [], 0
        for region in diff['changed_regions']:
            i, k = region['original_start'] - 5, region['revival_start'] - 5
            j, l = i + region['original_count'], k + region['revival_count']
            rebuilt.extend(a[position:i])
            rebuilt.extend(b[k:l])
            position = j
        rebuilt.extend(a[position:])
        assert rebuilt == b, 'region mismatch: ' + row['virtual_filename']
        verified['diffs_reconstructed'] += 1
    assert all(summary['summary'][status] == count for status, count in statuses.items())
    result = dict(status='pass', verified=dict(verified), comparisons=dict(statuses),
                  recovered_code_executed=False,
                  validation='All input blob, published source and normalized bytecode SHA256 hashes match manifests; manifests unchanged; all unified diffs and changed-region edits reconstruct the exact revival source body.')
    (OUT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
