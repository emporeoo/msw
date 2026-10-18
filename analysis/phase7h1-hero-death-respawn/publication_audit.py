"""Prospective publication audit for the Phase 7H-1 change set.

Read-only. It never stages, commits or deletes. It reports:

* the exact proposed commit path list (every modified or untracked non-ignored path),
* any path that looks private, proprietary or binary,
* any high-signal secret or personal identifier in the proposed text files.

Run: .venv\\Scripts\\python.exe analysis/phase7h1-hero-death-respawn/publication_audit.py
"""
import json
import re
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PHASE_PREFIX = 'analysis/phase7h1-hero-death-respawn/'
FORBIDDEN_SUFFIXES = ('.apk', '.obb', '.npk', '.so', '.nxs', '.png', '.marshal', '.pyc', '.gbf')
SECRET_PATTERNS = {
    'private_path': re.compile(r'(^|/)private/'),
    'proprietary_tree': re.compile(r'^(recovered-client|extracted-|unpacked|dump|obb|apk|revival)/'),
    'credential_literal': re.compile(r'(?i)(password|secret|token|guest_secret)\s*[=:]\s*["\'][^"\']{8,}'),
    'device_serial': re.compile(r'\b(127\.0\.0\.1:16(384|416)|emulator-\d{4})\b'),
    'google_identity': re.compile(r'(?i)(gmail\.com|google-services|@google\.com)'),
    'long_hex_blob': re.compile(r'\b[0-9a-f]{64,}\b'),
}
ALLOWED_LONG_HEX = re.compile(r'(sha256|hash|digest|sha|_sha|pins)', re.I)
# Files whose whole purpose is to record digests.
HASH_FILE = re.compile(r'(hashes|pins|supersession|scoping_frozen|tests-|golden_candidate|'
                       r'publication_audit|hero_death_data)', re.I)


def git(*args):
    return subprocess.run(['git'] + list(args), cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout


def main():
    status = [line for line in git('status', '--porcelain=v1', '--untracked-files=all').splitlines()
              if line.strip()]
    paths = []
    for line in status:
        name = line[3:].strip()
        if ' -> ' in name:
            name = name.split(' -> ')[-1]
        paths.append(name)
    ignored = set(git('check-ignore', '--stdin').split()) if False else set()
    result = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
                            input='\0'.join(paths).encode(), capture_output=True)
    ignored = {name for name in result.stdout.decode().split('\0') if name}
    proposed = sorted(name for name in paths if name not in ignored)
    findings = []
    for name in proposed:
        if name.endswith(FORBIDDEN_SUFFIXES):
            findings.append(dict(path=name, rule='forbidden_suffix'))
        if not name.startswith(PHASE_PREFIX) and name not in (
                'server/combat_gateway/combat_damage.py',
                'server/combat_gateway/match_runtime.py',
                'server/combat_gateway/hero_death_data.json',
                'server/combat_gateway/hero_lifecycle.py',
                'server/combat_gateway/tests/test_phase7h1_hero_death.py',
                'HANDOFF.md', 'ROADMAP.md'):
            findings.append(dict(path=name, rule='outside_declared_scope'))
        path = ROOT / name
        if not path.is_file() or path.suffix not in ('.py', '.md', '.json', '.txt'):
            continue
        if path.name in ('publication_audit.json', 'publication_audit.py'):
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            findings.append(dict(path=name, rule='non_utf8_text'))
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            for rule, pattern in SECRET_PATTERNS.items():
                match = pattern.search(line)
                if not match:
                    continue
                if rule == 'long_hex_blob' and (ALLOWED_LONG_HEX.search(line)
                                                or HASH_FILE.search(path.name)
                                                or (path.suffix == '.md'
                                                    and (name.startswith(PHASE_PREFIX)
                                                         or name in ('HANDOFF.md', 'ROADMAP.md')))):
                    # Phase prose records digests and seals verbatim; a bare 64-hex
                    # string is not a secret.
                    continue
                if rule == 'device_serial' and (
                        name.startswith(PHASE_PREFIX) or name in ('HANDOFF.md', 'ROADMAP.md')):
                    # The documented MuMu loopback endpoints are already published.
                    continue
                if rule == 'private_path' and re.match(r'tests-[a-z0-9-]+\.json$', path.name):
                    continue
                if rule == 'private_path' and (
                        'phase7h1-hero-death-respawn/private/' in line
                        or 'phase7c9-collision-replication/private/maps' in line):
                    # Documented ignored output/asset locations, never published content.
                    continue
                findings.append(dict(path=name, line=line_no, rule=rule,
                                     excerpt=line.strip()[:120]))
    record = dict(phase='7H-1', proposed_paths=proposed, count=len(proposed),
                  ignored_not_proposed=sorted(ignored), findings=findings,
                  clean=not findings,
                  note='Read-only. The owner stages and commits; the agent never does.')
    (OUT / 'publication_audit.json').write_text(json.dumps(record, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(count=len(proposed), clean=record['clean'],
                          findings=findings[:10], ignored=len(ignored)), indent=1))
    return 0 if record['clean'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
