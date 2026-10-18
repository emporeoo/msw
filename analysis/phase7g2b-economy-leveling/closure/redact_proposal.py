"""Owner decision F8: publish a redacted supersession_proposal.md; keep the original private.

The identifying line is located by its SHA-256, so this tool contains no identifier. The
original is first copied (exclusive create) to ignored private storage and hash-verified.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7g2b-economy-leveling'
CLOSURE = PHASE / 'closure'
NAME = 'analysis/phase7g2b-economy-leveling/supersession_proposal.md'
PRIVATE_COPY = PHASE / 'private/closure/supersession_proposal.unredacted.md'
ORIGINAL_SHA256 = 'bea648dfc658e8af6fc44b15cef22b5bb7b6995aaa2808981a94356db428dc55'
LINE_INDEX = 184
LINE_SHA256 = 'd00bab9aba8b5c69365a61a349188724371e20621101113dd080ce0673063318'
REPLACEMENT = b'A Google Play "Choose an account" dialog appeared (personal account details redacted). It\r'
NOTE = (b'> **Publication redaction (2026-10-18, owner decision F8):** one personal Google account '
        b'display name and partial email address in section 4 were removed. The unredacted original '
        b'is retained only in ignored private storage; hashes and provenance are in '
        b'`closure/redaction_record.json`. No other text changed.\r')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    source = ROOT / NAME
    original = source.read_bytes()
    if sha(original) != ORIGINAL_SHA256:
        raise ValueError('proposal is not the pinned unredacted original')
    entry = json.loads((PHASE / 'continuation/entry_hashes.json').read_text())
    if entry[NAME] != ORIGINAL_SHA256:
        raise ValueError('entry snapshot does not record this original')
    ignored = subprocess.run(['git', 'check-ignore', '-q', str(PRIVATE_COPY.relative_to(ROOT))], cwd=ROOT)
    if ignored.returncode != 0:
        raise ValueError('private destination is not git-ignored')
    PRIVATE_COPY.parent.mkdir(parents=True, exist_ok=True)
    with PRIVATE_COPY.open('xb') as stream:
        stream.write(original)
    if sha(PRIVATE_COPY.read_bytes()) != ORIGINAL_SHA256:
        raise ValueError('private copy verification failed')
    lines = original.split(b'\n')
    if sha(lines[LINE_INDEX]) != LINE_SHA256 or lines[1] != b'\r':
        raise ValueError('identifying line not at its pinned position')
    lines[LINE_INDEX] = REPLACEMENT
    lines[2:2] = [NOTE, b'\r']
    redacted = b'\n'.join(lines)
    source.write_bytes(redacted)
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), path=NAME,
        owner_decision='F8 approved: redact identifying information before publication',
        provenance='DeepSeek-authored historical proposal; bytes unchanged since the 39-file entry snapshot until this redaction',
        original_sha256=ORIGINAL_SHA256, redacted_sha256=sha(redacted),
        private_original_path=str(PRIVATE_COPY.relative_to(ROOT)).replace('\\', '/'),
        private_original_git_ignored=True, private_entry_snapshot_also_holds_original=True,
        redacted_original_line=LINE_INDEX + 1, redacted_line_sha256=LINE_SHA256,
        removed='one personal Google account display name and one partial email address',
        added='publication-redaction note after the title (two lines)',
        unchanged='all other bytes, technical content, owner decisions and chronology',
        tool_sha256=sha(Path(__file__).read_bytes()))
    destination = CLOSURE / 'redaction_record.json'
    with destination.open('x') as stream:
        stream.write(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
