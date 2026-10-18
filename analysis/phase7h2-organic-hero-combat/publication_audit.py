"""Audit every proposed path without staging, committing, or printing sensitive text."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
from baseline import ROOT, PHASE, sha
from pin_implementation import verify_history

SUFFIXES = {'.py', '.java', '.md', '.json'}
SCOPED = {'HANDOFF.md', 'ROADMAP.md', 'server/combat_gateway/README.md',
    'server/combat_gateway/attack_input.py', 'server/combat_gateway/basic_attack.py',
    'server/combat_gateway/combat_damage.py', 'server/combat_gateway/gameplay_start.py',
    'server/combat_gateway/match_runtime.py', 'server/combat_gateway/hero_combat_data.json',
    'server/combat_gateway/tests/test_phase7h2_hero_combat.py'}
PATTERNS = {
    'email_literal': re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}'),
    'credential_literal': re.compile(r'''(?i)(password|guest_secret|access_token|secret_key)\s*[=:]\s*["'][^"']{8,}'''),
    'private_key': re.compile(r'BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY'),
    'external_token': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b'),
}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('label')
    args = cli.parse_args()
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('invalid label')
    out = PHASE / ('publication_audit-' + args.label + '.json')
    if out.exists():
        raise ValueError('fresh label required')
    baseline = verify_history()
    modified = git('diff', '--name-only', '-z').split('\0')
    untracked = git('ls-files', '--others', '--exclude-standard', '-z').split('\0')
    names = sorted({name for name in modified + untracked if name})
    findings = []
    secrets = [(PHASE / 'private/client0/Documents/project-guest-v1').read_bytes().strip()]
    events = PHASE / 'private/live/attempt-4/events.jsonl'

    def identifiers(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if str(key).strip("b'\"") in ('udid', 'android_id', 'imei', 'device_id'):
                    if isinstance(child, dict) and 'bytes_hex' in child:
                        secrets.append(bytes.fromhex(child['bytes_hex']))
                identifiers(child)
        elif isinstance(value, list):
            for child in value:
                identifiers(child)

    for line in events.read_text().splitlines():
        identifiers(json.loads(line))
    secrets = {value for value in secrets if len(value) >= 8}
    checks = {}
    for name in names:
        path = ROOT / name
        parts = Path(name).parts
        if ('private' in parts or not path.is_file() or path.suffix not in SUFFIXES
                or not (name.startswith('analysis/phase7h2-organic-hero-combat/') or name in SCOPED)):
            findings.append(dict(path=name, rule='outside_scope_or_private_binary'))
            continue
        raw = path.read_bytes()
        checks[name] = sha(path)
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            findings.append(dict(path=name, rule='non_utf8'))
            continue
        for value in secrets:
            if value in raw or value.hex().encode() in raw:
                findings.append(dict(path=name, rule='retained_credential_or_device_identifier'))
                break
        if path == Path(__file__).resolve():
            continue
        for index, line in enumerate(text.splitlines(), 1):
            for rule, pattern in PATTERNS.items():
                if pattern.search(line):
                    findings.append(dict(path=name, line=index, rule=rule))
    staged = bool(git('diff', '--cached', '--name-only'))
    head_unchanged = git('rev-parse', 'HEAD') == baseline['head']
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=args.label,
        proposed_paths=names, count=len(names), sha256=checks, findings=findings,
        historical_paths_verified=len(baseline['protected']), staged=staged,
        head_unchanged=head_unchanged, clean=not findings and not staged and head_unchanged,
        private_evidence_ignored=not bool(git('ls-files', '--others', '--exclude-standard',
            '--', 'analysis/phase7h2-organic-hero-combat/private')),
        note='Pattern audit plus exact retained-credential/device-ID checks; no sensitive excerpts emitted.')
    with out.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print(json.dumps({key: record[key] for key in ('count', 'clean', 'findings',
        'historical_paths_verified', 'staged', 'head_unchanged', 'private_evidence_ignored')}, indent=2))
    return 0 if record['clean'] and record['private_evidence_ignored'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
