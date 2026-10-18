"""Copy the accepted login/restore tools into a new evidence namespace."""
import json
from baseline import ROOT, PHASE, sha

source = ROOT / 'analysis/phase7h1-hero-death-respawn/live'
target = PHASE / 'live'
target.mkdir(exist_ok=True)
rows = {}
for name in ('device_session.py', 'ui.py', 'guest_proofs.py', 'client_observer.py'):
    original = (source / name).read_text(encoding='utf-8')
    revised = original.replace('phase7h1', 'phase7h2').replace('PHASE7H1', 'PHASE7H2').replace('7H-1', '7H-2')
    if name == 'client_observer.py':
        revised = revised.replace('tracked_ops = (252, 253, 258, 262, 461, 248, 251, 249, 247)',
            'tracked_ops = (85, 183, 84, 58, 252, 253, 258, 262, 461, 248, 251, 249, 247)')
    with (target / name).open('x', encoding='utf-8') as stream:
        stream.write(revised)
    rows[name] = dict(source=str((source / name).relative_to(ROOT)).replace('\\', '/'),
        original_sha256=sha(source / name), current_sha256=sha(target / name),
        change='phase namespace; receiver also tracks original cast and hit FX opcodes')
with (target / 'tooling_origin.json').open('x', encoding='utf-8') as stream:
    json.dump(rows, stream, indent=2)
    stream.write('\n')
print('Prepared accepted guest watcher, device backup/restore, UI and read-only receiver observer')
