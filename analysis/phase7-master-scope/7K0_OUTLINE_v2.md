# 7K-0 outline v2: kit contract and oracle spike (ACCEPTED)

2026-10-21. **Accepted with [master scope v2](SCOPING_v2.md).** The owner authorized 7K-0's
reversible native device probes, the read-only Hero Training trace pilot and passive original-client
input capture, under the established preservation rules (v2 §0.5). Sol scopes and executes 7K-0 from
this outline and v2 §18; no separate handoff is required. The proposal version is kept unchanged at
`analysis/phase7-master-scope-revision-v1/PHASE7K0_IMPLEMENTATION_HANDOFF_OUTLINE.md`.

The GB bounds this milestone proposes become acceptance criteria only after owner approval. Any GM
classification needs explicit owner approval per primitive (v2 §0.3).

Sources:

- [Hero Training reuse audit](../phase7k-eq2-master-investigation/HERO_TRAINING_REUSE_AUDIT.md);
- [hero kits audit](../phase7k-eq2-master-investigation/HERO_KITS_SOURCE_AUDIT.md);
- [7K/EQ-2 roadmap §7 and §9](../phase7k-eq2-master-investigation/PHASE7K_EQ2_PROPOSED_ROADMAP.md);
- the 7J-0 native harness and decision pattern ([final review](../phase7j0-native-movement/FINAL_REVIEW.md)).

## 1. Goal

Before any kit production code exists, establish four things:

1. the reproducible data and port-checklist pipeline;
2. the wire facts of kit input;
3. a per-primitive **native geometry contract** measured on the installed ARM64 client in
   `RUN_ENV_SERVER`, with a proposed GX/GB/GM classification and proposed GB bounds;
4. a verdict on whether Hero Training can serve as a non-geometric sequence oracle.

7K-0 changes **no production code**, accepted test, golden or pin. Its outputs make 7K-1A's
acceptance criteria fixed before implementation.

## 2. Entry

- HEAD contains committed 7J-2 (`94ae3ce` or a later owner commit). Index empty.
- Record the entry state in `implementation-entry.json`: HEAD, porcelain, protected path set
  inherited from 7J-2, and goldens.
- Baseline suite: start the retained PostgreSQL (`python -m server.persistence.dev_db start`),
  run the **latest runner** with a fresh label:
  `.venv\Scripts\python.exe analysis/phase7j2-continuous-waves/run_tests.py k0-entry`.
  Expect 983 run / 982 successful / N1. Stop the database afterwards if it was stopped at entry.
- If 7K-0 adds phase-local tool tests, it gets its own `analysis/phase7k0-kit-contract/run_tests.py`
  that pins the earlier test-source hashes, as earlier phases did. Never run an older runner without
  a label.
- Hash-gate every native script against `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Native analysis uses only the read-only headless `arm64-final` program; the interactive Ghidra
  session is ARMv7 and is not evidence.

## 3. Part A: offline (no device)

1. **Promote the investigation tools** (`analysis/phase7k-eq2-master-investigation/tools/`) into a
   hash-locked phase extractor under `analysis/phase7k0-kit-contract/`.
   - Active overlay first, then P4-repaired base, then published base.
   - Restricted literal and AST reader only. Unknown lambda shapes fail closed.
   - Nothing recovered is imported or executed.
2. **Per-hero `kit_data`** (phase folder, not production) for 1001 and all 32 pool heroes:
   - spell, buff, missile, force-move, knock-up, shape and damage rows;
   - animation events per model;
   - charge, switch and `share_cd`;
   - `AISplParamProto`/`AIHeroParamProto` rows (for 7M).
3. **Notify schema with value types** for every notification class reachable from the 1001 kit,
   recall, Flash/Heal and the C-SIGHT/C-FLY actions. Use the existing project encoders (ExtType 43
   unit references, float32 and so on). Mark each class `IS_SYNC`-branching or not.
4. **Port checklists** for the seven 1001 scripts plus `common_town_portal`, `return_end`,
   `common_lv_up`, Flash and Heal. Each checklist lists every function, `Action_*` call site, event
   subscription, `yield` site and `spell.custom` key.
5. **Contract case matrix** (`cases.json`), generated from the data. One row per primitive variant
   actually used by the 91 kits:
   - shape types 1-4 with the parameter extremes found in data;
   - missile types (2, 8, 3, 6, 5, 4, 9, 1, 15, 7) plus guided;
   - `LEAP`, `LEAP1`, `TELR`;
   - knock-up and knock-back;
   - teleport snap (`GetNearestPoint2`, `IsObstacle(2)`);
   - trigger enter and leave;
   - stealth/true-sight visibility;
   - hero path-follow to a position and to a unit;
   - flying-layer obstacle behaviour.

   Weight the cases by kit count from
   [contract_summary.json](../phase7-master-scope-revision-v1/data/contract_summary.json).
6. **Acceptance for Part A:**
   - `--check` reproducibility;
   - the 1001 extraction agrees with accepted `basic_attack_data.json`, `hero_combat_data.json` and
     `economy_data.json` values;
   - the checklists cover 100 % of the source call sites (count assertion);
   - secret scan.

## 4. Part B: passive receipt capture (device, one session)

Normal online play with the retained guest, reversible overlay, observer pass-through only (the 7J-0
`live/client_observer.py` pattern). No server-side kit handling is required; only receipt is logged.

Record the client-sent frames for:

- 489 action 3 for each skill slot, including targeted and directional casts;
- 489 action 4 (active item, if one is buyable in EQ-1's seven; otherwise record the absence);
- actions 5, 7 and 8 where the UI emits them;
- `NotifyUpgradeSpell` (skill-point learning);
- the recall button;
- the summoner buttons;
- hero-select summoner change (`ESelectHeroInfo.SUMMONER_SPELLS`).

The server ignores or refuses these as today. Record its refusals. Acceptance: decoded shapes for
every listed input, or an explicit "not emitted" with UI evidence.

## 5. Part C: native contract oracle (device)

Use the 7J-0 harness pattern (`make_movement_probe.py`, `movement_probe.py`): one **fresh mapper per
case**, `RUN_ENV_SERVER`, the server's own `SetFPS(30)`, the obstacle table `{(0,12):0,(1,13):0}`,
the map's static collision, and a marker line. Raw evidence stays in `private/`. Device backup and
byte-identical restoration are recorded per session.

For each case, capture per frame:

- membership (shapes);
- bullet position, speed, direction, hit or crash event and frame;
- force-move and knock trajectories, end reason and wall stop;
- teleport landing point;
- trigger enter and leave frames;
- per-faction visibility of an invisible unit;
- hero path-follow WALK/STOP records;
- flying-layer passability.

Then, still with no production code, write a **phase-local reference model** per primitive and
measure it against the oracle:

- exact match → **GX**;
- event identity with a positional residual → propose **GB** with the measured bound;
- no measurable reproduction → **GM** candidate, with the reason.

**Stop rules:**

- A case that cannot be measured reproducibly: report it, do not infer.
- A model that needs recorded-output lookup: forbidden.
- Do not widen into implementation.
- Do not tune tolerances after seeing the results without writing both numbers into `CONTRACT.md`
  for the owner.

## 6. Part D: Hero Training trace pilot (device; authorized, read-only)

- Extend the accepted read-only practice observer to log `NotifyAll`/`NotifyOne`/`NotifyFaction` and
  `eventPublish` with the core tick, plus selected state (HP, shield, buffs, cooldowns) per cast.
- Pilot heroes: 1001 and one ranged pool hero chosen at preflight from 7K-3's batch (lowest
  residual, ranged `atk_type`).
- No staging and no RNG seeding unless separately authorized.
- **Verdict criteria:**
  - sequences are stable across repeated casts;
  - non-geometric arguments are extractable;
  - capture cost per hero is acceptable.
- The output is a go/no-go for tier T.
- Training geometry is never classified as contract evidence.

## 7. Outputs

| File | Content |
|---|---|
| `CONTRACT.md` | Decision table per primitive: cases, oracle, model, residual, proposed class GX/GB/GM, proposed GB bound, affected heroes (with pool count), consequence for batches |
| `native_kit_oracle.json` | Frame-exact oracle, hash-locked to raw private captures |
| `input_contract.md` | Part B decoded input shapes |
| `trace_pilot.md` | Part D verdict |
| `kit_data/`, `checklists/`, `notify_schema_typed.json`, `cases.json` | Part A, reproducible |
| `coverage_exception_register.json` | Initially empty or listing GM candidates |
| `REPORT.md`, `REVIEW_PACKAGE.md`, `unresolved.md`, `secret_audit.json`, restoration records | Standard phase package |

## 8. Exit

7K-0 ends `READY FOR INDEPENDENT REVIEW` with `CONTRACT.md` proposing evidence-based GB bounds and
listing any GM candidates. After review, the owner approves the bounds and decides each GM candidate
per primitive. Only then do those numbers become 7K-1A and 7K-1B acceptance criteria. They are not
changed afterwards without a recorded owner decision. A primitive left without an approved class puts
its heroes in the coverage exception register, which is open work, not completion (v2 §0.1).

## 9. Not in 7K-0

- Production code.
- Tests in the accepted suite.
- Goldens.
- Any kit beyond the pilot observations.
- Bots, jungle, five-human work.
- Changes to accepted contracts (7C-9 collision, 7J-0 movement).

## 10. Expected size and risks

Size M-L, mostly device sessions. Risks:

- a 7J-0-style partial reproduction for one or more primitives (report; do not force);
- observer scope creep;
- device time (batch cases per session, as 7J-0 did with 11 cases per run).
