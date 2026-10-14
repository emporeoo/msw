"""Compare recovered sources as text, without importing or executing them."""

from collections import Counter, defaultdict
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
RECOVERED = ROOT / 'recovered-client'
OUT = Path(__file__).resolve().parent
HEADERS = ('# uncompyle6 version ', '# Python bytecode version ',
           '# Decompiled from: ', '# Embedded file name: ')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=True) + '\n', encoding='utf8')


def virtual_name(entry):
    name = entry['virtual_filename'].replace('\\', '/')
    # Build roots differ; the last script directory is the archive namespace.
    return name.rsplit('/script/', 1)[-1]


def source(entry):
    if not entry.get('py'):
        return None
    path = RECOVERED / entry['py']
    data = path.read_bytes()
    if sha(data) != entry['sha256']['py']:
        raise ValueError('source hash mismatch: ' + str(path))
    lines = data.decode('utf8').splitlines(keepends=True)
    if len(lines) < 4 or not all(lines[i].startswith(prefix) for i, prefix in enumerate(HEADERS)):
        raise ValueError('unexpected decompiler header: ' + str(path))
    return lines[4:]


def classify(name):
    reviewed = {
        'both/opcode.py': ('networking/transport', 'high', 'Notification identifiers, not a changed gate transport implementation.'),
        'both/device_info.py': ('session/account', 'high', 'Adds OAID to device metadata packing; no authentication bypass.'),
        'game_hall/device_util.py': ('session/account', 'high', 'Reads OAID from SDK or uses an empty fallback.'),
        'gcore/check_func_call.py': ('debugging/development', 'high', 'Avoids installing the same time hook twice.'),
        'game_ui/gui.py': ('lobby', 'high', 'Initializes new_hero_display_list during hall UI construction.'),
        'both/data/data_components/versions_ctrl_comp.py': ('data/configuration', 'high', 'Restores nonzero package update thresholds; does not remove checks.'),
        'both/utils/tianmu_util.py': ('battle/match setup', 'high', 'Collects cosmetic IDs and preloads resources; excludes tutorial and certain modes.'),
        'game_ui/dialog/prepare/personal_custom/tianmu.py': ('player/profile data', 'high', 'Cosmetic ownership and activation UI; uses player data and server methods.'),
        'game_ui/dialog/prepare/personal_custom/prepare_tianmu_head.py': ('UI-only', 'high', 'Hero card for cosmetic preview.'),
        'game_ui/dialog/prepare/personal_custom/prepare_fake_loading.py': ('UI-only', 'medium', 'Cosmetic preview with dummy cards; guide flag can be saved to server.'),
        'game_ui/dialog/vs/tianmu_ctrl.py': ('battle/match setup', 'high', 'Controls loading-screen cosmetics, cooldown and notifications.'),
        'game_ui/components/tianmu_ui.py': ('battle/match setup', 'high', 'Launches cosmetic notifications and handles display callbacks.'),
    }
    if name in reviewed:
        return reviewed[name]
    if name in ('both/consts.py', 'both/consts2.py', 'both/consts3.py', 'both/music_consts.py', 'both/item_info.py'):
        return 'data/configuration', 'high', 'Enums, IDs, metadata or configuration; some affect network payloads.'
    if name.startswith(('game_data/', 'game_data_res/', 'game_data_langs/', 'both/langs/')):
        return 'data/configuration', 'high', 'Data or localization namespace; purpose of individual changes unreviewed.'
    if name in ('redirect.py', 'launcher_define.py', 'build_info.py', 'switches.py'):
        return 'boot/startup', 'medium', 'Module role inferred from name; switches also affect gameplay.'
    if '/login/' in name:
        return 'login/authentication', 'high', 'Login UI; authentication effect needs diff inspection.'
    if name == 'game_hall/connect_combat.py':
        return 'battle/match setup', 'high', 'Combat connection orchestration.'
    if name.startswith('mb/components/'):
        category = {'player_friend_logic.py': 'friends/social', 'player_prepare_logic.py': 'battle/match setup',
                    'player_bag_logic.py': 'player/profile data'}.get(name.split('/')[-1], 'session/account')
        return category, 'medium', 'Player component namespace; changed functions may span categories.'
    if name == 'both/data/data_components/match_comp.py':
        return 'matchmaking', 'high', 'Match data component.'
    if name.startswith(('gcore/', 'gvisual/')):
        return 'gameplay', 'medium', 'Simulation or visual namespace; some changes affect loading or battle setup.'
    if '/hall/' in name:
        return 'lobby', 'medium', 'Hall UI namespace.'
    if '/team/' in name or 'chat' in name:
        return 'friends/social', 'medium', 'Team or chat UI.'
    if '/prepare/' in name or '/vs/' in name or '/hero_select/' in name or name.endswith('combat_prepare.py'):
        return 'battle/match setup', 'medium', 'Preparation or versus UI; not proof of offline functionality.'
    if name.startswith('game_ui/') or name == 'game_share/quality_setting.py':
        return 'UI-only', 'low', 'Provisional UI role; server side effects have not been excluded.'
    return 'unknown/other', 'low', 'Needs inspection; no confident single category.'


def large_diff(before, after, name):
    paths = [OUT / '.diff_original.txt', OUT / '.diff_revival.txt']
    for path, lines in zip(paths, (before, after)):
        path.write_text(''.join(lines), encoding='utf8', newline='')
    try:
        result = subprocess.run(['git', '-c', 'core.autocrlf=false', 'diff', '--no-index',
                                 '--histogram', '--no-ext-diff', '--no-textconv', '--unified=3',
                                 '--', *map(str, paths)], capture_output=True, check=False)
        if result.returncode not in (0, 1):
            raise ValueError(result.stderr.decode('utf8', errors='replace'))
        lines = result.stdout.decode('utf8').splitlines(keepends=True)
    finally:
        for path in paths:
            path.unlink()
    chunks = ['--- original/' + name + '\n', '+++ revival/' + name + '\n']
    regions, pending = [], None
    i = k = 0
    def flush():
        nonlocal pending
        if pending is not None:
            x, z = pending
            regions.append(dict(operation='replace' if i > x and k > z else 'delete' if i > x else 'insert',
                                original_start=x + 5, original_count=i - x, revival_start=z + 5, revival_count=k - z))
            pending = None
    in_hunk = False
    for line in lines:
        match = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)', line)
        if match:
            flush()
            x, y, z, w = (int(match[1]), int(match[2] or 1), int(match[3]), int(match[4] or 1))
            i, k = max(x - 1, 0), max(z - 1, 0)
            chunks.append('@@ -%d,%d +%d,%d @@%s\n' % (x + 4, y, z + 4, w, match[5]))
            in_hunk = True
        elif in_hunk and line.startswith(' '):
            flush()
            i += 1
            k += 1
            chunks.append(line)
        elif in_hunk and line.startswith(('-', '+')):
            if pending is None:
                pending = (i, k)
            i += line.startswith('-')
            k += line.startswith('+')
            chunks.append(line)
        elif in_hunk and line.startswith('\\'):
            chunks.append(line)
    flush()
    return regions, chunks


def main():
    manifests = {a: json.loads((RECOVERED / (a + '_manifest.json')).read_text())
                 for a in ('original', 'revival')}
    indexes = defaultdict(list)
    original = manifests['original']['inputs']
    for blob, entry in original.items():
        indexes[virtual_name(entry)].append((blob, entry))
    if any(len(v) != 1 for v in indexes.values()):
        raise ValueError('ambiguous original virtual namespace')
    # Hash every published source before comparison, including non-overlay originals.
    originals = {blob: source(entry) for blob, entry in original.items()}
    rows, diffs = [], []
    (OUT / 'diffs').mkdir(exist_ok=True)
    for blob, entry in manifests['revival']['inputs'].items():
        name = virtual_name(entry)
        candidates = indexes.get(name, [])
        old_blob, old = candidates[0] if candidates else (None, None)
        before = originals[old_blob] if old else None
        after = source(entry)
        status = ('revival-only' if old is None else 'unable-to-compare' if before is None or after is None
                  else 'identical' if before == after else 'modified')
        row = dict(virtual_filename=name, original_virtual_filename=old['virtual_filename'] if old else None,
                   revival_virtual_filename=entry['virtual_filename'], original_blob=old_blob, revival_blob=blob,
                   original_blob_sha256=old['source_sha256'] if old else None,
                   revival_blob_sha256=entry['source_sha256'],
                   original_source_path=str((RECOVERED / old['py']).resolve()) if old and old['py'] else None,
                   revival_source_path=str((RECOVERED / entry['py']).resolve()) if entry['py'] else None,
                   original_source_sha256=old['sha256'].get('py') if old else None,
                   revival_source_sha256=entry['sha256'].get('py'),
                   original_body_sha256=sha(''.join(before).encode('utf8')) if before is not None else None,
                   revival_body_sha256=sha(''.join(after).encode('utf8')) if after is not None else None,
                   comparison_status=status, mapping_method='unique-confirmed-virtual-path' if old else 'no-original-virtual-path',
                   same_blob_stem=blob == old_blob if old else None)
        rows.append(row)
        category, confidence, uncertainty = classify(name)
        regions = []
        if status in ('modified', 'revival-only'):
            a = before or []
            autojunk = name.startswith(('game_data/', 'game_data_res/', 'game_data_langs/', 'both/langs/'))
            if max(len(a), len(after)) > 20000:
                regions, chunks = large_diff(a, after, name)
                algorithm, autojunk = 'git-histogram', None
            else:
                algorithm = 'difflib-sequence-matcher'
                matcher = difflib.SequenceMatcher(None, a, after, autojunk=autojunk)
                for tag, i, j, k, l in matcher.get_opcodes():
                    if tag != 'equal':
                        regions.append(dict(operation=tag, original_start=i + 5, original_count=j - i,
                                            revival_start=k + 5, revival_count=l - k))
                chunks = ['--- original/' + name + '\n', '+++ revival/' + name + '\n']
                for group in matcher.get_grouped_opcodes(3):
                    i, j = group[0][1], group[-1][2]
                    k, l = group[0][3], group[-1][4]
                    chunks.append('@@ -%d,%d +%d,%d @@\n' % (i + 5, j - i, k + 5, l - k))
                    for tag, x, y, z, w in group:
                        if tag == 'equal': chunks.extend(' ' + line for line in a[x:y])
                        if tag in ('delete', 'replace'): chunks.extend('-' + line for line in a[x:y])
                        if tag in ('insert', 'replace'): chunks.extend('+' + line for line in after[z:w])
            diff_path = 'diffs/' + Path(blob).stem + '.diff'
            (OUT / diff_path).write_text(''.join(chunks), encoding='utf8', newline='')
        else:
            autojunk, diff_path, algorithm = None, None, None
        diffs.append(dict(**row, category=category, category_confidence=confidence, category_uncertainty=uncertainty,
                          original_source_lines=len(before) + 4 if before is not None else None,
                          revival_source_lines=len(after) + 4 if after is not None else None,
                          original_body_lines=len(before) if before is not None else None,
                          revival_body_lines=len(after) if after is not None else None,
                          added_lines=sum(r['revival_count'] for r in regions),
                          removed_lines=sum(r['original_count'] for r in regions),
                          changed_regions=regions, diff_path=diff_path, diff_algorithm=algorithm, sequence_matcher_autojunk=autojunk))
    counts = Counter(r['comparison_status'] for r in rows)
    totals = dict(total_revival_files=len(rows), **{s: counts[s] for s in ('identical', 'modified', 'revival-only', 'unable-to-compare')},
                  added_lines=sum(d['added_lines'] for d in diffs), removed_lines=sum(d['removed_lines'] for d in diffs),
                  original_source_gaps=[virtual_name(e) for e in original.values() if not e.get('py')],
                  original_sources_hash_verified=sum(v is not None for v in originals.values()),
                  revival_sources_hash_verified=sum(r['revival_source_sha256'] is not None for r in rows),
                  raw_source_identical=sum(r['original_source_sha256'] == r['revival_source_sha256'] for r in rows),
                  matching_stems_with_confirmed_paths=sum(r['same_blob_stem'] is True for r in rows))
    totals['changed_source_lines'] = totals['added_lines'] + totals['removed_lines']
    write_json('file_mapping.json', {'method': 'Unique virtual filename after replacing backslashes and removing build root through final /script/. Blob stems are corroboration only.', 'files': rows})
    write_json('diff_summary.json', {'summary': totals, 'method': 'Text lines excluding exactly four validated decompiler header lines. Identical means body text equality, not behavioral equivalence. Changed lines = additions + removals, including new files. Git histogram for sources over 20000 body lines; otherwise SequenceMatcher with autojunk only for data/localization. Counts are algorithm-dependent, not a minimal edit distance. Source coordinates are 1-based, with insertion anchors for zero-length ranges.', 'files': diffs})
    categories = defaultdict(Counter)
    for d in diffs:
        categories[d['category']][d['comparison_status']] += 1
    write_json('category_inventory.json', {k: dict(v) for k, v in sorted(categories.items())})
    write_json('input_fingerprints.json', {a + '_manifest.json': sha((RECOVERED / (a + '_manifest.json')).read_bytes()) for a in manifests})
    print(json.dumps(totals, indent=2))
    print('Non-data changes:')
    for d in diffs:
        if d['category'] != 'data/configuration' and d['comparison_status'] != 'identical':
            print('%s %s +%d -%d (%d regions)' % (d['revival_blob'], d['virtual_filename'], d['added_lines'], d['removed_lines'], len(d['changed_regions'])))


if __name__ == '__main__':
    main()
