# 7G-2B closure: verification prerequisites

Source: the in-process audit hook in [run_tests_closure.py](../run_tests_closure.py),
recorded in [tests-closure-2.json](tests-closure-2.json) (`ignored_repository_reads`). The
hook sees every file *opened* (read or written) inside the runner process. Child
processes are not covered.

## The unredacted proposal is not required

Both unredacted copies are blocked by the hook:

- `private/closure/supersession_proposal.unredacted.md`
- the entry-snapshot copy under `private/continuation/deepseek-before/`

Opening either raises an error and fails the run. Closure-1 and closure-2 both report
`unredacted_proposal_read: false`.

The entry-snapshot check verifies 38 of the 39 files. The redacted proposal is the single
pinned exemption. Its original SHA-256 is still checked against `entry_hashes.json`
through [redaction_record.json](redaction_record.json), without reading the file.

## A fresh repository checkout can verify

- Every published source, test, record and pin. This includes `closure/current_hashes_v4.json`
  (62 pins, none under an ignored path), `redaction_record.json`, and the redacted proposal
  hash.
- Historical records: the 7G-2A pins (152 preserved / 17 implementation), the two-target
  supersession, test originals under `historical/`, and the golden candidate file
  itself. All are present as committed bytes.
- Unit tests that need no private or proprietary inputs.

A fresh checkout **cannot pass the full acceptance runner**. The runner treats skips as
failures, and it needs the local-only inputs below.

## Full local verification prerequisites (ignored, never published)

| Input | Files opened in closure-2 | Needed for |
|---|---:|---|
| `.venv` with `psycopg`, `msgpack`, `python-dotenv` | (packages) | the whole suite |
| `.env` and the project PostgreSQL 18 cluster (`.local/postgres`) | 1 + cluster | 19 real-PostgreSQL integration cases |
| `analysis/phase7c9-collision-replication/private/maps` | 6 | golden replay mapper assets (no vacuous pass), collision tests |
| `analysis/phase7d1-dynamic-collision/private/maps` | 11 | dynamic-obstacle tests (these skip without the maps, and a skip fails the runner) |
| `recovered-client/original` and its manifest | 102 | extractor reproduction and 29 source-pin tests, read as data only |
| `analysis/phase7g2b-economy-leveling/private/continuation/deepseek-before` | 38 | entry-snapshot authorship verification |

Also listed, but these are outputs, not prerequisites:

- `analysis/phase5*/validation/<run>/` and `analysis/phase6a*/validation/<run>/`: 21 files
  created by gateway tests during the run.
- The runner's own private log.
- `__pycache__`.

Live, device and native evidence tools (`continuation/live_driver.py`,
`guest_proofs.py`, analyzers) additionally need the MuMu device and private run
evidence. They are not part of the acceptance runner.
