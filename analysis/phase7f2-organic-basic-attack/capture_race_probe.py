"""Reproduce the private evidence replacement failure with an ordinary open reader."""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.capture import EvidenceWriter


if __name__ == '__main__':
    folder = OUT / 'private/capture-race-probe'
    folder.mkdir()
    writer = EvidenceWriter(folder)
    writer.save('sample.json', dict(value=1))
    writer.pending.join()
    with (folder / 'sample.json').open('rb'):
        writer.save('sample.json', dict(value=2))
        writer.pending.join()
        error = writer.error
    try:
        writer.close()
    except RuntimeError:
        pass
    assert isinstance(error, PermissionError) and error.winerror == 5
    result = dict(open_reader_blocks_atomic_replace=True, winerror=5,
        writer_failure_reproduced=True, original_failure_cause='INFERRED reader/replace race',
        source_sha256=hashlib.sha256((ROOT / 'server/dev_gateway/capture.py').read_bytes()).hexdigest(),
        production_capture_code_changed=False,
        future_phase_observers='Read immutable attack-state files instead of polling gameplay.json.')
    (OUT / 'capture_fault.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
