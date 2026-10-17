"""Release the established account proof using only the current observer epoch."""
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
source = (OUT.parent / 'phase6b-persistence/release_promotion.py').read_text()
device = sys.argv[3] if len(sys.argv) > 3 else '127.0.0.1:16384'
assert device in ('127.0.0.1:16384','127.0.0.1:16416')
source = source.replace('127.0.0.1:16384',device)
source = source.replace("OUT / 'private/live-runtime.txt'", "RUN / 'proof-runtime.txt'")
source = source.replace('deadline = time.monotonic() + 120', 'deadline = time.monotonic() + 600')
source = source.replace('while time.monotonic() < deadline:', '''while time.monotonic() < deadline:
    if not (RUN / 'live_response.json').exists():
        time.sleep(.4)
        continue''')
source = source.replace("    subprocess.run(['adb',", "    pull = subprocess.run(['adb',")
source = source.replace('check=True, stdout=subprocess.DEVNULL', 'check=False, stdout=subprocess.DEVNULL')
source = source.replace("    log = TARGET.read_text(errors='replace')", """    if pull.returncode:
        time.sleep(.4)
        continue
    log = TARGET.read_text(errors='replace')""")
source = source.replace("    records = []", """    if not (RUN / 'live_response.json').exists():
        time.sleep(.4)
        continue
    lines = log.splitlines()
    starts = [i for i, line in enumerate(lines)
              if 'PHASE5D_JSON ' in line and '\"event\": \"observer_installed\"' in line]
    if not starts:
        time.sleep(.4)
        continue
    builds = [i for i,line in enumerate(lines[:starts[-1]]) if 'PHASE5C_BUILD ' in line]
    if not builds:
        time.sleep(.4)
        continue
    fresh_lines = lines[builds[-1]:]
    records = []""")
source = source.replace('for line in log.splitlines()', 'for line in fresh_lines')
source = source.replace("if created and not (RUN / 'created.json').exists():",
                        "if created and (RUN / 'live_create_entity.json').exists() and not (RUN / 'created.json').exists():")
exec(compile(source, __file__, 'exec'))
