# Source damage hit accounting

2026-10-24. Original 7K-1A full damage pipeline, source/integration tier only.
Independently SOUND WITHIN REVIEWED SOURCE DOMAIN:793 focused cases+8 probes,
REVIEW_HIT_STATISTICS_K1A.md. Fresh full hit-statistics-v1 PASS1882/1881/N1,
zero other regressions;47 production hashes match. Retained DB rows match and
PostgreSQL restored stopped. No original-client proof or milestone acceptance.

CONFIRMED recovered source: DealDamage records a hero caster's hit after the
early veto and type-immunity checks, before damage calculation and callbacks.
The global spell record counts a cast GUID once, consuming its pending-use set.
Each hero victim has a separate hit/damage record retaining the latest five
distinct cast GUIDs. An evicted GUID can count again. Actual removed HP, after
health ratios, updates damage totals; a health veto retains earlier hit accounting
but suppresses damage. Direct Action_DealDamage bypasses calculated-hit accounting.
Self damage can count as a calculated hit but does not enter make-damage totals.

The incoming implementation counted casts and removed HP but never correlated
hits, and omitted per-hero spell damage records. Those source stages now run in
KitCore/KitDamage. HeroState stores the per-hero records. No geometry, module,
allowlist or wire behavior changes. Original dedicated-server parity is UNKNOWN.

Thirteen additive cases cover repeated hits, pending/missing cast GUIDs, separate
victims/spells, five-GUID eviction, immunity/early veto/health veto ordering,
direct damage, actual removed HP, target exclusion and real wave soldiers.
The initial harness also discovered 27 imported cases; they passed. Its 13 new
cases exposed six failures/six errors before the change. The first after-run
exposed an incorrect veto-fixture expectation: a zero-damage bookkeeping record
can exist without a hit. Source confirms that distinction; the fixture was fixed.
No accepted test or evidence was changed. Corrected 13/13 and incoming focused
780/780 pass. Failed logs remain private.

Source fingerprint/data tool: hit_statistics_source_k1a.py. Original source is
read as AST/data only. Full producer FX/selection bookkeeping, other source
branches, actual C content modules and original-client proof remain open. This
batch does not close the full damage pipeline or 7K-1A.
