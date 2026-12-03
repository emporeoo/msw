# Independent preservation architecture review

2026-10-22. Separate reviewer agent. Read-only inspection plus this file only.
Scope: how checkpoint B may change production while preserving historical
tests/evidence. No production or test implementation is reviewed or approved.

**Recommendation: proceed with an explicit scoped successor guard and a new
latest runner. No additional owner decision is required solely to record B's
authorized production-byte successors.** The proposed isolated baseline execution
of K0's pure byte check is defensible under the constraints below. It must be
reported as baseline preservation, never as proof that current production bytes
remain unchanged.

## Authority and distinction

CONFIRMED: owner Assignment 1 sections 2/6/7 authorize implementation of tower
scaling, autonomous routine implementation decisions and preserved regression/
golden compatibility. WORKFLOW_ADDENDUM.md explicitly retains those standards.
Master scope v2 section 18 says accepted tests/evidence/pins stay untouched and a
new runner pins earlier sources. Its owner gate still applies to weakening a
gate or changing a historical contract.

INFERRED interpretation: the literal research-era assertion that every production
file remains byte-identical cannot govern future owner-authorized implementation
unchanged. Recording an exact, scoped production successor is necessary plumbing
for that authorization, not permission to alter historical behavior. J1/J2 already
use original/resulting production hashes with reasons, while preserving historical
tests, source pins and goldens. J2's authorization names its implementation handoff,
not a separate owner decision on each resulting hash.

The dividing line is substantive. Do not change an accepted behavioral assertion,
golden result, historical expected failure, replacement authorization, tolerance or
coverage. An actual need to do that remains an owner decision. A new manifest
that preserves those properties while identifying B's authorized production edits
does not require another permission loop.

## Concrete minimal implementation

1. **One new phase-local successor manifest and guard.** Anchor to full owner
   baseline commit 4109ce4 and assignment entry inventory. List only concrete B
   production paths, original SHA256, resulting SHA256 and reason; list operational
   README changes separately if necessary. New production paths need an explicit
   added-path record and exact resulting hash. Reject test/evidence/golden paths,
   broad directory allowances and entries without reasons. Validate originals
   against immutable Git blobs and entry hashes. Hash real current files normally.
   Every other entry path remains identical, apart from the already-authorized
   HANDOFF/ROADMAP updates. Verify HEAD unchanged and index empty before and after.
2. **Preserve accepted pin files and runner sources.** New B/assignment tooling
   owns this successor overlay, as J2 preflight.py:38-79 already does for its own
   scoped changes. Carry the original per-phase baselines and successor chain;
   do not regenerate their entries or pin files from the modified tree. The
   original J2 runner's direct implementation-pin check also needs explicit
   successor-aware orchestration. Rebasing only HEAD is insufficient.
3. **Isolate only the K0 pure byte check.** Its original body at
   `phase7k0-kit-contract/test_tooling.py:84-87` hashes the paths in its historical
   entry manifest. Materialize those baseline blobs in a fresh ignored private
   snapshot using Git, never by copying modified current files. Verify every
   snapshot path against that manifest, with path containment and no symlinks.
   Execute the pinned, unmodified single test body in a dedicated subprocess with
   its ROOT explicitly bound to this verified snapshot. Keep PHASE pointing to
   the pinned historical evidence. Do not override sha, Path reads or assertions.
   Run every other K0 tooling test against the actual workspace.
4. **Pair the snapshot check with current-tree enforcement.** The new successor
   guard must reject any non-allowlisted current change and any current successor
   hash mismatch. The conjunction is what replaces the obsolete all-production-
   unchanged premise. A passing snapshot alone proves nothing about current
   production. Report the exact test ID, snapshot/manifest hash and baseline root
   separately from current-production behavioral tests. Do not hide a skip,
   expected failure or replacement behind the old test name/count.
5. **New latest runner owns the suite.** Reuse pinned utility functions where
   suitable, but do not invoke an older runner's main or edit accepted runner
   code. Carry J2's full discovery, already-approved test replacements, read guard,
   fixture-clock cleanup, real PostgreSQL tests and exact historical golden replay
   on current production. Run default-off legacy paths and explicit B behavior
   tests, plus a new opt-in continuous golden. Preserve all accepted golden bytes.
   Retain assignment/native tooling suites and strict N1-only expected failures;
   reject all other failures/errors/skips/unexpected successes. Write fresh labelled
   records in the new latest location, recording source hashes, effective scoped
   production successors, environment split and exact counts.
6. **Use the same current-tree guard in audit.py's successor.** Its existing
   lines 47-49 reject every authorized production edit just as run_tests.verify
   does. Reuse the new guard instead of maintaining a second broad exception list.
   Preserve secret scanning, ignore checks and index checks. A new audit result
   must identify authorized successors separately from unexpected drift.

The existing assignment runner/audit are new assignment tooling and can evolve,
or delegate to the new B runner, with their prior recorded hashes/results retained.
Accepted K0/J2 source/tests/evidence must remain byte-identical. Avoid a generic
framework: one explicit manifest, guard, isolated baseline-test subprocess and
current-tree suite orchestration are sufficient.

## Verification needed before relying on the transition

Add targeted negative checks: reject an unlisted production change, wrong successor
hash, test/evidence path in the allowlist, incorrect baseline blob and changed
snapshot byte. Ensure the baseline-only subprocess cannot change the environment
of current behavioral tests. Assert discovered/run counts and no unexplained
missing test IDs. Demonstrate current legacy goldens remain byte-identical with B
off, and that B tests exercise the actual changed implementation with B on.

An imported historical verifier that checks current production must see the
explicit successor map, not the snapshot or fictional old hashes. If inspection
reveals a behavioral test/golden cannot pass without changing its accepted
expectation, preserve that failure, prepare the concrete successor and ask the
owner then. Do not preemptively ask merely because these byte gates need a
versioned successor environment.

## Present checkpoint state

CONFIRMED from inspected files: B has source_preflight over **22 pinned template
profiles and 51 levels**, not a completed implementation or full active-map
reconciliation. Scheduler ordering, active MapUnitProto reconciliation and
levelled soldier_enhance/reward integration remain open. This review does not
establish tower behavior, native contracts, database state or gameplay evidence.

No suite, DB/device/gateway operation, production/test edit or Git mutation was
performed. No other file was changed.
