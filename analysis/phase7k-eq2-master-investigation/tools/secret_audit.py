"""Publication scan of this package's non-private files; writes secret_audit.json."""
import hashlib
import json
import re
from pathlib import Path

PHASE = Path(__file__).resolve().parents[1]
PATTERNS = {
    'private_key': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
    'password_assign': r'(?i)\b(pass(word)?|passwd|secret|token|api[_-]?key)\s*[=:]\s*["\'][^"\']{6,}',
    'email': r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',
    'windows_user_path': r'(?i)[A-Z]:\\\\?Users\\\\?[^\\\s"]+',
    'absolute_drive_path': r'(?i)\b[A-Z]:[\\/]+projects[\\/]',
    'guest_marker': r'MSWLOGIN|guest_secret|role_guid\s*[=:]\s*\d',
    'android_id_like': r'\b[0-9a-f]{16}\b(?=.*android)',
    'imei_like': r'\b\d{15}\b',
    'ipv4_non_loopback': r'\b(?!127\.0\.0\.1)(?:\d{1,3}\.){3}\d{1,3}\b',
}


def main():
    files = [p for p in PHASE.rglob('*') if p.is_file() and 'private' not in p.relative_to(PHASE).parts
             and '__pycache__' not in p.parts and p.name != 'secret_audit.json']
    findings = []
    for p in sorted(files):
        text = p.read_text(encoding='utf-8', errors='replace')
        for name, pat in PATTERNS.items():
            for m in re.finditer(pat, text):
                findings.append(dict(file=str(p.relative_to(PHASE)).replace('\\', '/'), pattern=name,
                                     excerpt=m.group(0)[:60]))
    res = dict(scanned=len(files), findings=findings,
               files={str(p.relative_to(PHASE)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(files)})
    (PHASE / 'secret_audit.json').write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
    print(len(files), 'files;', len(findings), 'findings')
    for f in findings[:40]:
        print(f)


if __name__ == '__main__':
    main()
