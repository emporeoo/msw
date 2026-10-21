# 7K / EQ-2 master investigation

Research and scoping package, 2026-10-21. No production code, test, golden, pin, accepted evidence,
top-level doc or master scope was changed. There was no device, gateway, runner, database or Git
write. The baseline is committed 7J-1 `2133472` ([research-entry.json](research-entry.json)).

## Deliverables

| File | Content |
|---|---|
| [HERO_TRAINING_REUSE_AUDIT.md](HERO_TRAINING_REUSE_AUDIT.md) | How Hero Training executes kits, what is shared with online play, what is reusable (rule source, notification schema, trace oracle) and its limits |
| [HERO_KITS_SOURCE_AUDIT.md](HERO_KITS_SOURCE_AUDIT.md) | 91-hero roster, data model, 24 mechanic families, shared-primitive coverage curve, native dependencies, unique and gated cases |
| [EQUIPMENT_SOURCE_AUDIT.md](EQUIPMENT_SOURCE_AUDIT.md) | 100-item catalogue, attribute vocabulary, 67 effect scripts by dependency, special rules, Phase 7/8 boundary |
| [PHASE7K_EQ2_PROPOSED_ROADMAP.md](PHASE7K_EQ2_PROPOSED_ROADMAP.md) | Architecture, milestone order and difficulty, validation tiers, deferrals, device follow-ups, owner decisions, 7K-0 handoff notes |
| [source_hashes.json](source_hashes.json) | Every cited recovered or active source, pinned (path, tier, SHA-256) |

## Data (regenerable, project-owned summaries)

| File | Content |
|---|---|
| `data/hero_kit_matrix.csv` | One row per selectable hero: script lines, spell/buff rows, families F01-F24, residual primitives, gates |
| `data/equipment_matrix.csv` | One row per item: class, attribute fields, effect scripts, hooks, summoner switch, `gtx` |
| `data/proposed_batches.json` | Deterministic batch proposal |
| `data/hero_roster.json` | Hero → spell-id closure → scripts and buffs |
| `data/hero_families.json` | Per-hero primitive sets, frequencies, greedy coverage order |
| `data/spell_scripts.json` | Every scanned spell script: tier, SHA-256, lines, primitives, events |
| `data/action_primitives.json` | 592 `Action_*` primitives: module, size, native calls |
| `data/equipment_catalogue.json` | Full active catalogue with effect dependencies |
| `data/notify_schema.json` / `data/notify_inventory.json` | 629 notification signatures, opcodes and custom pack hooks; engine call sites and routing kinds |
| `data/active_overlay_selection.json` | The 201 decoded updater entries |
| `data/summary.json`, `data/outputs.sha256.json` | Headline numbers; reproducibility record |

## Reproduce

```
.venv\Scripts\python.exe -I analysis/phase7k-eq2-master-investigation/tools/select_overlays.py --decode
.venv\Scripts\python.exe -I analysis/phase7k-eq2-master-investigation/tools/build_index.py
.venv\Scripts\python.exe -I analysis/phase7k-eq2-master-investigation/tools/run_all.py --check
```

The first two commands populate the ignored `private/` folder:

- `select_overlays.py --decode` decodes the active overlays as data with the project decoder;
- `build_index.py` builds the virtual-path index.

`run_all.py --check` regenerates every table and verifies the recorded hashes. Recovered code is
read as text and parsed with `ast`/regex only; it is never imported or executed. The only module
imported is the project-owned literal reader from 7I-1.

## Privacy

Decoded proprietary sources and the full file index stay in `private/`, which `.gitignore` covers
(`analysis/**/private/`). The tracked files contain only ids, names, counts, signatures and hashes,
the same class of derived data that earlier phases published. The secret scan is recorded in
`secret_audit.json`.
