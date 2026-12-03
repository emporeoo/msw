# Source roster birth and world integration

2026-10-23, Sol1-authored, pending independent review. Zero accepted K0.

CONFIRMED: extract_birth_packets.py pins PackBaseData, PackModData, PackParms, unit
birth and AI packing sources plus an explicit promoted consts3 hash. It reads source
as AST/literals only. All91 templates describe root-tile, neutral, pre-passive state,
including protected initial resources, unscaled max_res and recommended summoner
metadata. No talent, passive, AI or custom initial-state behavior is invented.

roster_birth.frame only packs a registered hero at tick0 with unchanged level1
attributes, health/resources/gold/identity and no active cast or buff. It emits no
journal event or GUID allocation. Invalid state refuses. The five legacy hero packets
match byte-identically, including map-key order and integer zero resource encoding.

StaticWorld.create_heroes has an internal roster_shells keyword. It uses these packet
templates and carries that choice into the same world's CombatDamage construction.
Default gateway behavior and actor/selection validation remain intact. Shared-match
mode refuses this option; no multi-member container or CLI/allowlist change follows.

The new CaptainWorld scenario starts with actual confirmed actors/selection, verifies
245/246 and birth state, creates buildings/grasses and authoritative runtime, then
executes source growth to18,124 learning,496/497 buy/sell,489 ordinary attack, health
regeneration, real tower-owned death and scheduled well respawn in that same world.
It verifies clean session teardown and unchanged player/allocation. Position staging
and EXP grants are explicit offline fixtures, not original-client gameplay proof.
This closes the prior candidate's direct-constructor-only spawn seam at I tier.

All91 packet checks are partial roster evidence, not91 K0 scenarios. Captain's
stronger complete scenario still needs another reviewer before acceptance. No K1/K2,
new native contract, live hero exposure or original dedicated-server parity is claimed.

Development failures are preserved under private/birth-packets-development-v1.txt.
The initial expected consts3 hash was for the base source; the promoted active source
has a different file hash with the same PACK_MOD tuple, now explicitly gated. Initial
JSON key normalization/map order and float-zero packet mismatches were corrected in
new unaccepted tooling. v1/v2 extraction records remain preserved; v3 adds AI source
fingerprinting. No historical template, test assertion or golden was changed.
