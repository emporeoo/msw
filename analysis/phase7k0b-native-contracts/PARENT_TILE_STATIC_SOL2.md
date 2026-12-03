# Parent-tile dependency investigation

2026-10-23, Sol2. **STATIC RESEARCH ONLY, pending independent scrutiny.**

The source common_lv_up passive's inborn activation goes through
CastPassiveSpellInborn -> FastCastSpell -> CheckSpellCaster -> spellIsForbid.
Its cannot_forbid flag exempts the spell only when mapper.GetParentTileId(guid)==0,
after the global-None forbid check. FastCastPassiveSpell is a different source route,
not a substitute for the inborn call. FastCastSpell also publishes ON_SPELL_END and
records statisticCastSpell after SpellStart. These consumers are not implemented here.

CONFIRMED ARM64 static findings on the exact installed image
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f:

- Public GetParentTileId wrapper0xa1e2f8 parses one integer and dispatches mapper+0x4d8,
  after its runtime/environment checks through+0x618. The recorded mapper vtable slot
  resolves to0xa3046c; getter traverses the unit registry and returns the tile descriptor's
  ID field at+0xa8 through the registered unit's+0x18 pointer.
- The getter also returns0 for missing lookup or null unit records. Therefore zero alone
  cannot distinguish a registered root unit from an absent unit. Registry membership
  must be independently established in any proposed consumer contract.
- SetParentTile wrapper0xa1dedc parses iifff and dispatches mapper+0x4b0 ->0xa30214.
  Its static implementation requires a destination tile and an existing unit, and only
  changes a differing tile ID. A same-tile false return is a candidate expected branch,
  not a newly measured runtime result. No SetParentTile call was executed.

Provenance: parent_tile_bindings_sol2.py/json regenerates exact ELF relocation/string
bindings. sight-export-parent-tile-sol2-v1/v2.json records read-only/noanalysis exports
from arm64-final:/arm64-mapped.bin, hashes all private outputs and verifies discarded
in-memory changes. verify_parent_tile_sol2.py and parent_tile_static_sol2.json validate
those records, exact relevant instructions and installed image again. Interactive ARMv7
Ghidra was never used. Raw disassembly/decompilation remains under private/native/.

INFERRED next useful native matrix: assert registered-unit membership separately; query
before add/after root add/after removal; exercise same-root assignment and a supported
nonroot tile assignment; then query/restore root. Freeze predictions before capture,
explain every False and restore device bytes. Do not infer that unit layer or visual
birth tile fields equal this native descriptor without an explicit reviewed contract.

UNKNOWN: runtime observations, whole-domain root ownership, tile mutation consumers,
dedicated-server parity. This is not a new geometry contract, GX acceptance or GM model.
At this static checkpoint no native oracle/device experiment, production consumer, live
allowlist or owner decision was added. The later separate held-out experiment is recorded
in PARENT_TILE_ORACLE_SOL2.md. Any future native contract still needs independent scrutiny and applicable
owner approval. Existing OD-A1/OD-A1a and other native gates remain unchanged.
