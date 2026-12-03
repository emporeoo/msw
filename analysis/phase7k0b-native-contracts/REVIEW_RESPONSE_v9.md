# Response to REVIEW_v9 (implementer)

| Finding | Disposition |
|---|---|
| R9-1 rehash lifecycle weakly tested | New session12 v11 capture (rehash_sweep_v11.py, frozen rehash_frozen_v11.json, comparison rehash_comparison_v11.json): 10 seeded multi-mover cases, 900 queries, identical repetitions, restored byte-identically (live/device_integrity-rehash-v11.json). Primary 10/10; no-update-rehash 4/10, registration order 6/10, reverse key order 4/10 exact, so each alternative is rejected. Key = id remains INFERRED from the snapshot key and results |
| R9-2 domain omits preconditions | DOMAIN_PROPOSAL_v11.md lists them as asserted preconditions |
| R9-3 crash path uncaptured | Items 2-3 limited to crash-free casts; crash path recorded as open work; spl2 stays off live allowlists |
| R9-4 bound vs ulp beyond 512 | Stated in DOMAIN_PROPOSAL_v11.md; criterion unchanged |
| R9-5 atan2 / float32 | Accepted; 7K-1A must add a float32-only regression |
| R9-6 unscripted numbers | selection_consistency_v9.py scripts the v1 12 layouts / 48 outputs. Corrected counts: v2 18 and v3 6 scripted; the "21 v1" figure is withdrawn. The 484 caster count spans FRIENDLY and BOTH modes |
| R9-7 untested areas | Listed as preconditions or open work in DOMAIN_PROPOSAL_v11.md |
| R9-8 chronology | Accepted as stated: local timestamps plus create-only guards; no external anchor |
| R9-9 wording | Item 1 now reads "GX within the asserted domain", with moving evidence conditional |

The docstring of selection_shapes_v9.py says atan2f; the code uses double atan2 rounded to
float32. The file is pinned by the frozen v9 dependencies, so it is not edited; this note
records the discrepancy.
