"""Three bounded matched socket-fixture trials against preserved 7G-2A and current code."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
BASELINE = '3b92fbd1712c646fa88d32ab46ebeaf9e6d4040d'
CLASSES = ['server.combat_gateway.tests.test_pregame.PregameSocketTests',
           'server.combat_gateway.tests.test_selection_accept.AcceptanceSocketTests',
           'server.combat_gateway.tests.test_startup.StartupSocketTests']


if __name__ == '__main__':
    scratch = ROOT / '.local/phase7g2b-baseline'
    assert not scratch.exists(), 'preserve prior trials; do not overwrite scratch'
    scratch.mkdir()
    archive = subprocess.check_output(['git', 'archive', '--format=zip', BASELINE, 'server'], cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(archive)) as source:
        for name in source.namelist():
            assert (scratch / name).resolve().is_relative_to(scratch.resolve())
        source.extractall(scratch)
    private = OUT.parent / 'private/continuation'
    private.mkdir(exist_ok=True)
    results = []
    for trial in range(1, 4):
        for label, directory in [('baseline', scratch), ('current', ROOT)]:
            command = [str(ROOT / '.venv/Scripts/python.exe'), '-m', 'unittest', *CLASSES, '-v']
            env = dict(os.environ, PYTHONPATH=str(directory))
            run = subprocess.run(command, cwd=directory, env=env, capture_output=True, text=True, timeout=60)
            log = private / ('fixtures-%s-%s.txt' % (label, trial))
            log.write_text(run.stdout + run.stderr)
            pins = {name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in (
                'server/combat_gateway/tests/test_pregame.py',
                'server/combat_gateway/tests/test_selection_accept.py',
                'server/combat_gateway/tests/test_startup.py')}
            results.append(dict(trial=trial, tree=label, baseline_commit=BASELINE if label == 'baseline' else None,
                exit_code=run.returncode, command=command, interpreter=sys.version,
                source_hashes=pins, log=log.relative_to(ROOT).as_posix(),
                stderr_summary=run.stderr.splitlines()[-5:]))
            print(label, trial, 'exit', run.returncode, flush=True)
    (OUT / 'fixture_repro.json').write_text(json.dumps(dict(trials=results,
        all_passed=all(row['exit_code'] == 0 for row in results),
        historical_socket_cause='UNKNOWN; matched bounded trials do not establish a past cause'), indent=2)+'\n')
    raise SystemExit(0 if all(row['exit_code'] == 0 for row in results) else 1)
