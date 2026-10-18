"""Freeze review provenance after tests, owner-attended live work and restoration."""
from datetime import datetime, timezone
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PHASE = OUT.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    path = OUT / name
    assert not path.exists(), 'preserve every existing evidence record'
    path.write_text(json.dumps(value, indent=2)+'\n')


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout.rstrip('\r\n')


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('final_pins', PHASE/'run_tests_rescoped.py')
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    verified = runner.verify()
    test = json.loads((OUT/'tests-codex-live-fix-1.json').read_text())
    assert test['passed'] and test['tests_run'] == 605 and test['successful_tests'] == 604
    assert not any(test[key] for key in ('failures','errors','skipped','unexpected_successes'))
    assert len(test['expected_failures']) == 1
    assert test['runner_sha256'] == sha(PHASE/'run_tests_rescoped.py')
    assert test['golden_sha256'] == sha(OUT/'golden-candidate.json') == sha(OUT/'golden-repeat.json')
    assert json.loads((OUT/'guest_prerequisite.json').read_text())['passed']
    assert json.loads((OUT/'economy-live-verified.json').read_text())['passed']
    assert not git('diff','--cached','--name-only')
    head = git('rev-parse','HEAD')
    assert head == '3b92fbd1712c646fa88d32ab46ebeaf9e6d4040d'
    entry = json.loads((OUT/'entry_hashes.json').read_text())
    snapshot = PHASE/'private/continuation/deepseek-before'
    assert all(sha(snapshot/name) == expected for name, expected in entry.items())
    deepseek = ['server/combat_gateway/'+name for name in
        ('basic_attack.py','combat_damage.py','match_runtime.py','economy_data.json',
         'hero_attributes.py','match_economy.py','tests/test_phase7g2b_economy.py')]
    assert all(sha(ROOT/name) == entry[name] for name in deepseek)
    changed = [name for name, expected in entry.items() if sha(ROOT/name) != expected]
    diff = []
    for name in changed:
        diff.extend(difflib.unified_diff((snapshot/name).read_text().splitlines(True),
            (ROOT/name).read_text().splitlines(True), fromfile='entry/'+name, tofile='codex/'+name))
    patch = OUT/'codex-entry-diff.patch'
    assert not patch.exists()
    patch.write_text(''.join(diff), newline='\n')
    devices = {}
    for session in ('login1','login2','login3','economy1'):
        record = json.loads((OUT/('device-integrity-'+session+'.json')).read_text())
        assert record['document_count'] == 113
        assert all(record[key] for key in ('documents_identical','config_identical',
            'packages_native_npk_identical','guest_unchanged','client_stopped','generated_overlay_removed'))
        devices[session] = True
    database = json.loads((OUT/'db_integrity.json').read_text())
    assert database['unchanged'] and database['restored_initial_running_state']
    assert database['account_count'] == database['player_count'] == 2
    assert not database['initial_running'] and not database['reset']
    link_errors = []
    for path in (PHASE/'CONTINUATION.md', PHASE/'OPUS_REVIEW_PROMPT.md', ROOT/'HANDOFF.md', ROOT/'ROADMAP.md'):
        for target in re.findall(r'\]\(([^)]+)\)', path.read_text()):
            if '://' in target or target.startswith('#'):
                continue
            relative = target.split('#',1)[0]
            if relative and not (path.parent/relative).exists():
                link_errors.append(dict(path=path.relative_to(ROOT).as_posix(), target=target))
    assert not link_errors, link_errors
    write('codex_changes.json', dict(
        attribution='Relative to preserved on-disk entry, not the complete Git diff',
        deepseek_six_production_data_and_original_46_tests_unchanged=deepseek,
        changed_entry_paths=changed,
        approved_accepted_test_changes='test_supersession.json contains exact C1-C3 diffs and hashes',
        new_codex_work='Independent oracle, 28 tests, versioned runner, continuation tools, review docs/evidence and historical copies',
        preexisting_git_diff_is_not_all_codex=True,
        private_entry_files_verified=len(entry), codex_entry_diff_sha256=sha(patch)))
    write('closeout_verification.json', dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
        git_head=head, branch=git('branch','--show-current'), index_empty=True, commit_or_push=False,
        current_pins_verified=verified, historical_entry_files_verified=len(entry),
        deepseek_implementation_and_original_tests_unchanged=True,
        final_full_suite='tests-codex-live-fix-1.json', tests_run=605, pass_count=604,
        failures=0, errors=0, expected_failures=['N1'], skips=0, unexpected_successes=0,
        L0='guest_prerequisite.json', L1='economy-live-verified.json',
        device_sessions_restored=devices, retained_db_unchanged=True, db_restored_stopped=True,
        canonical_links_checked=True, independent_review='Pending Opus implementation AND architecture review',
        no_new_native_or_paired_live_or_428s_surrender_or_regen_run=True))
    subprocess.run([sys.executable, str(OUT/'closeout_audit.py'), '--label','final'],
                   cwd=ROOT, check=True)
    listed = git('status','--porcelain=v1','--untracked-files=all').splitlines()
    files = sorted({line[3:] for line in listed if (ROOT/line[3:]).is_file() and
                    '/private/' not in line[3:]})
    excluded = 'analysis/phase7g2b-economy-leveling/supersession_proposal.md'
    write('review_manifest.json', dict(
        purpose='Final proposed review files; historical manifests remain immutable',
        excludes=[excluded, 'review_manifest.json self-reference'],
        files={name:sha(ROOT/name) for name in files if name != excluded},
        raw_private_live_evidence={session:{path.name:sha(path) for path in
            (PHASE/'private/continuation'/session).iterdir() if path.is_file()}
            for session in ('guest1','guest2','guest3','economy1')}))
    print('Final review provenance, authorship diff, integrity and proposed-file audit frozen')
