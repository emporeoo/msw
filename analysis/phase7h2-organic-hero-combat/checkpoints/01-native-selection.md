# ARM64 secondary-selection trace

CONFIRMED static evidence from the installed client image SHA-256
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
Mapped image `cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c`;
headless `arm64-final:/arm64-mapped.bin`, readOnly/noanalysis. Each export log confirms
discarded in-memory changes. No interactive ARMv7 session was used. Raw decompilation
and disassembly stay private. This is client native, not dedicated-server parity.

`native_binding.py` hashes the ELF and resolves its relocation-backed Python method
table: Aggregate slot `0x28fe4e0`, binding `0xa1c448`, mapper vtable +0x450
(`0xa32954`), aggregate implementation `0xa31eac`.

The aggregate implementation dispatches circle/fan/rectangle predicates, then sorts
by squared center distance. Fan uses `0xa324a0`: its circle predicate `0xa3266c`
first accepts squared distance <= (query radius + unit model radius)^2; then atan2f
and normalized angle difference accept abs(diff) <= the supplied half angle.
The fan does not expand the angle by model radius. Source `select_action.py`
converts 180 degrees to pi/2 for this parameter.

Rectangle predicate `0xa318d0` accepts both local-axis projections inclusively against
query half extents plus unit model radius. Source adds the rear 10-length/15-width
rectangle to sector selection by default. This source extension was missing from
the initial center-only reconstruction and is required in the final implementation.

Radius-field trace: AddUnit binding `0xa0f854` reads `model_radius` at string
`0x1dc621c` into input struct float index 5. Vtable +0x10 (`0xa25bf8`) calls unit
constructor `0xa65b44`; that constructor copies float index 5 into unit+0x34,
falling back to collision radius only if the model radius is nonpositive. Both
selection predicates read unit+0x34. All supported heroes have positive 5.5 model
radius in the literal-extracted table. Thus fan radial reach is 30.5 for those heroes.

Native float32 arithmetic and inclusive boundaries must be covered by new numeric
tests. Native boundary differential execution has not yet been performed; static
instruction verification and live central-point hits are distinct evidence tiers.
