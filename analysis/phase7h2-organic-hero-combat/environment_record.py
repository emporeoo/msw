"""Read-only retained database inventory and comparison, with private row details."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import re
from baseline import ROOT, PHASE, load

cli = argparse.ArgumentParser()
cli.add_argument('label')
args = cli.parse_args()
if not re.fullmatch('[a-z0-9-]+', args.label):
    raise ValueError('invalid label')
old = load('db_readonly', ROOT / 'analysis/phase7h1-hero-death-respawn/review/db_review.py')
snapshot = old.guest_snapshot()
private = PHASE / 'private'
private.mkdir(exist_ok=True)
prior_path = ROOT / 'analysis/phase7h1-hero-death-respawn/private/review/db-snapshot-post-closure.json'
prior = json.loads(prior_path.read_text())
stable = old.stable(snapshot)
unchanged = stable == old.stable(prior)
with (private / ('db-' + args.label + '.json')).open('x', encoding='utf-8') as stream:
    json.dump(snapshot, stream, indent=2)
record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=args.label,
    account_count=snapshot['account_count'], player_count=snapshot['player_count'],
    retained_rows_equal_accepted_closure=unchanged,
    stable_snapshot_sha256=hashlib.sha256(json.dumps(stable, sort_keys=True).encode()).hexdigest(),
    schemas=[row['schema'] for row in old.schemas()],
    migrations=[dict(version=row['version'], sha256=row['sha256']) for row in snapshot['migrations']],
    reset=False, rows_written=False)
with (PHASE / ('database-' + args.label + '.json')).open('x', encoding='utf-8') as stream:
    json.dump(record, stream, indent=2)
    stream.write('\n')
print(json.dumps(record, indent=2))
if not unchanged:
    raise SystemExit(1)
