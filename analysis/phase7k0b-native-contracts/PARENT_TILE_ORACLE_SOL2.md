# Parent-tile held-out native evidence

2026-10-23, Sol2. **GX CANDIDATE for the eight named fixtures only.** Pending
independent scrutiny; no new consumer contract or owner approval is asserted.

CONFIRMED: parent_tile_comparison_sol2_v1.json passes the frozen forecast for8 fresh
RUN_ENV_SERVER mappers,4 inputs x2 repetitions, identical repeats and zero exceptions.
Inputs cover factions1/2 at(-290,-350) and(0,-10), unit radius2/model_radius5.5, root0
and explicitly created unblocked subtile2. No movement trajectory or spatial bound was
proposed. parent_tile_frozen_sol2.json existed before overlay build/staging/capture.

All native Create/AddUnit/CreateSubTile/RemoveUnit and changed-tile assignments returned
True. Every parent ID matched exactly: missing0, registered root0, subtile2, restored0,
removed0. Registered roots also had nonempty native position records. Each same-root,
same-subtile and removed-unit assignment returned False, exactly as forecast. Static
0xa30214 requires an existing unit and a differing destination tile ID; these False
results are meaningful no-change/failure branches and are not ignored or redefined.

This confirms that root0 and absent0 cannot be distinguished by GetParentTileId alone
in these cases. A consumer must establish membership separately. It does not prove that
all source/visual tile fields mirror the native descriptor, or cover arbitrary parenting,
flying, different-space, actor types, positions or teleport consumers.

The wrapper/implementation exports and ELF bindings are in PARENT_TILE_STATIC_SOL2.md.
They use only exact ARM64 image
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f, read-only/noanalysis
arm64-final. The installed package/native/OBB hashes were separately gated on the device.
No ARMv7 or original dedicated-server evidence is implied.

Session16 used the established reversible overlay helper. Device integrity record
live/device_integrity-parent-tile-sol2-v1.json verifies113 document hashes, config,
APK/OBB/native/NPK bytes, retained guest unchanged, client stopped and generated overlay
removed. Raw capture/backup remains private/session16. PostgreSQL and gateways were
stopped during the native experiment; no client login/combat or damaging-skill proof
was attempted. The probe was project-authored Python executed in the original client,
never recovered Python executed as host server code.

Development: the initial new builder missed dev-overrides on its module path and failed
before staging. Adding the import path fixed that builder; frozen probe/prediction bytes
were unchanged. No acceptance tolerance or historical evidence was edited.

Two additive integrity tests regenerate static/capture provenance and reject truncated
capture or changed boolean return, without modifying evidence files. They are included
in the latest assignment runner; its full state is in Assignment1 TEST_STATUS.md.

Next: independent scrutiny of this evidence and a proposed registered-root metadata
contract, including the AddUnit initialization chain if claiming a broader domain.
Only after the relevant contract is accepted should common_lv_up's normal inborn
FastCastSpell route consume it. Its damage subscription and passive lifecycle still
need implementation. No geometry contract, GM inference, live allowlist or ability
was self-approved. A/C/D/E and Assignment1 remain incomplete.
