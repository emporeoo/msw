"""Record baseline bytes without changing accepted evidence or recovered inputs."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    if (OUT / 'prerequisites.json').exists():
        raise SystemExit('preflight record already exists')
    accepted = '9ee3b3430dca3b349f6b2b2e48a699117e3c89b4'
    subprocess.run(['git', 'merge-base', '--is-ancestor', accepted, 'HEAD'], cwd=ROOT, check=True)
    status = git('status', '--porcelain').decode().splitlines()
    if any(line[3:].startswith('server/') for line in status):
        raise SystemExit('unexplained production changes')
    baseline = {}
    for name in git('ls-files', 'analysis/phase7f2-organic-basic-attack').decode().splitlines():
        raw = (ROOT / name).read_bytes()
        # Git stores LF; the checkout may use CRLF.
        committed = git('show', accepted + ':' + name)
        if raw.replace(b'\r\n', b'\n') != committed.replace(b'\r\n', b'\n'):
            raise SystemExit('accepted evidence differs: ' + name)
        baseline[name] = digest(ROOT / name)
    write('baseline_evidence_hashes.json', baseline)
    inherited = {name: digest(ROOT / name) for name in git('ls-files', 'server').decode().splitlines()
                 if '/tests/' in name and name.endswith('.py')}
    write('inherited_test_hashes.json', inherited)
    planning = {str(p.relative_to(ROOT)).replace('\\', '/'): digest(p)
                for p in (ROOT / 'analysis/phase7-master-scope').glob('*') if p.is_file()}
    write('planning_hashes.json', planning)
    verified = {}
    for filename in ('source_hashes.json', 'data_hashes.json', 'tool_hashes.json',
                     'implementation_hashes.json', 'inherited_test_hashes.json',
                     'baseline_evidence_hashes.json'):
        path = ROOT / 'analysis/phase7f2-organic-basic-attack' / filename
        rows = json.loads(path.read_text())
        for name, row in rows.items():
            expected = row['sha256'] if isinstance(row, dict) else row
            if digest(ROOT / name) != expected:
                raise SystemExit('inherited manifest differs: ' + name)
        verified[filename] = len(rows)
    write('prerequisites.json', dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
        head=git('rev-parse', 'HEAD').decode().strip(), branch=git('branch', '--show-current').decode().strip(),
        origin_main=git('rev-parse', 'origin/main').decode().strip(), accepted_7f2_in_history=True,
        initial_status=status, preexisting_handoff_sha256=digest(ROOT / 'HANDOFF.md'),
        accepted_evidence_files=len(baseline), inherited_tests=len(inherited), verified_manifests=verified,
        production_changes_at_preflight=False, staged_files=git('diff', '--cached', '--name-only').decode().splitlines(),
        database_touched=False, device_touched=False, recovered_python_executed=False))
    print(json.dumps(dict(accepted_evidence=len(baseline), inherited_tests=len(inherited), verified=verified)))
