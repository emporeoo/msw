# Phase 7 master scope revision v1 (PROPOSED)

2026-10-21. A scoping package for owner acceptance. It does not amend the frozen
[master scope](../phase7-master-scope/SCOPING.md). No production code, accepted test, golden, pin,
evidence, device, gateway, database or Git state was changed.

| File | Content |
|---|---|
| [PHASE7_MASTER_SCOPE_REVISION_v1_PROPOSED.md](PHASE7_MASTER_SCOPE_REVISION_v1_PROPOSED.md) | Objectives, gates, coverage strategy, revised 7M/7N, risks, 7P audit, execution sequence, owner decisions |
| [PHASE7K0_IMPLEMENTATION_HANDOFF_OUTLINE.md](PHASE7K0_IMPLEMENTATION_HANDOFF_OUTLINE.md) | Outline for the first milestone; not an authorization |
| [dependency_map_v1.json](dependency_map_v1.json), [risk_register_v1.json](risk_register_v1.json) | Machine-readable milestone graph and risks |
| [data/hero_contract_plan.csv](data/hero_contract_plan.csv), [data/contract_summary.json](data/contract_summary.json) | Per-hero native/server contract assignment, derived from the published 7K/EQ-2 tables |
| [tools/derive_coverage_plan.py](tools/derive_coverage_plan.py) | Regenerates `data/`; `--check` verifies |
| [source_hashes.json](source_hashes.json), [research-entry.json](research-entry.json), [secret_audit.json](secret_audit.json) | Pins, entry state, publication scan |

Reproduce:

```
.venv\Scripts\python.exe -I analysis/phase7-master-scope-revision-v1/tools/derive_coverage_plan.py --check
```

`research-entry.json` was written after this folder was created, so its porcelain lists only this
folder. The tracked tree was clean at entry (HEAD `94ae3ce`).
