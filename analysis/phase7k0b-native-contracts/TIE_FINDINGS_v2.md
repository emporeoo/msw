# Ordered selection continuation v2

2026-10-22. New research after the initial independent review. Original v1
captures, comparisons, provenance manifest and reviewer verdict remain intact.

CONFIRMED ARM64 static chain:

- Create binding a22574 -> factory a3480c -> owner constructor a255b4 -> map
  initialization a251ec. Owner +0x58 is the dynamic-unit spatial hash.
- Initialization calls a25790(capacity 1024, buckets 256, cell size 50). It stores
  reciprocal cell size as float32, rounds bucket count to a power of two and
  initializes bucket heads to 0xffff.
- Unit construction a65b44 calls insertion a2e92c with model_radius. Insertion
  visits all covered cells in z-major/x-minor order, prepends entries into
  buckets and uses floor conversion, including negative coordinates.
- Hash key is `(cell_x * 0x466f45d XOR cell_z * 0x127409f) & 255`.
- Building owner a372fc initializes its separate spatial hash with capacity
  512, buckets 256, cell size 100. Its insertion extent still needs complete
  static tracing; model_radius currently reproduces the measured circle buildings.
- Query visits hashed cells in the same order, deduplicates pointers, processes
  units before buildings, then uses the distance-squared min-heap in a31eac.
  Strict upward and non-strict downward comparisons plus left-child tie
  preference determine equal-distance order.

INFERRED predictive candidate: tie_order_v2.py hand ports that arithmetic and
ordering. It has no recorded-output table. It reproduces all 8 old controlled
tie cases, all 12 old rotated query orders and the old duplicate-building query.
These comparisons informed the model, so they alone are not held-out validation.

CONFIRMED held-out observations: tie_predictions_v2.json contains the frozen
expected sequences. The local timestamp/launch timeline supports **INFERRED
pre-capture chronology**, as qualified in TIE_REVIEW_v2.md. It pins the candidate/probe/arithmetic dependencies and
predicts six new ID/registration permutations, each initial/removed/reinserted,
plus a radius-900 static query and reverse building-registration query.
All **20 ordered projections match exactly** across 8 new cases, two identical
fresh-mapper repetitions, zero exceptions and all captured return values True.
The author recorded predictions before launching this session; local timestamps
and hashes alone do not provide immutable independent proof. Compare with
tie_predictions_v2.py --check.

Session3 restored all 113 documents/config/packages byte-identically, retained
guest unchanged and generated overlays removed (live/device_integrity-ties-v2.json).
Raw capture/backups remain private; native_ties_v2.json is numeric evidence only.

This materially narrows the tie blocker without a GM substitution. Full general
ordered selection remains open pending scrutiny and wider dynamic lifecycle
cases: actual movement/bucket updates, cross-region queries, capacity/rehash
behavior and source consumers. The 256-unit/128-building query caps in a31eac
are not yet part of the candidate. No whole-primitive or dedicated-server parity
claim is made. Height/region and force-contract gates remain open.

## Follow-up review corrections

TIE_REVIEW_v2.md found a real query-input error: the v2 circle call sites add 10
to their broad-phase radius, which is appropriate only for fan/ring. Both the
wrong and corrected radii happen to produce the same 20 measured outputs.
These observations therefore do not validate that input arithmetic. Preserve
v2 unchanged; tie_radius_predictions_v3.json has six new, unexecuted predictions,
including radius 810 where the correct and erroneous models give different
orders. Capture v3 before any acceptance claim.

The review also identified incomplete deep v2 provenance verification. New
verify_ties_v3.py and tie_provenance_v3.json verify the nested spatial exports,
public/raw seal, runtime environment and session3 build/restoration relationships.
Three new positive/negative tooling tests pass. These corrections have not been
independently reviewed; they do not close the circle-input or other geometry gates.

Current continuation: v3/v4 captures and independent REVIEW_v4.md now exist.
See REPORT.md current revision: 116 cases/232 observations, six restored sessions;
circle radius resolved on discriminating fixtures and root-height API exact.
Full force/regions/ordering breadth and owner GB/GM approvals remain open.
