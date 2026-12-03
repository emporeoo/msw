# Unit-trigger prerequisite investigation

2026-10-24. Original7K-1A home_speed_refresh dependency research only. No1B
production switch, device run, accepted trigger contract or consumer.

CONFIRMED source row10018 on this map: radius0, delay7200000ms, buff100024.
The delay does not waive the eventual trigger requirement. Current inborn
activation still refuses before mutation because this module is unported.

Four hash-gated read-only/noanalysis ARM64 exports are preserved, with metadata
hashes in static-entry-v1.json. Author static findings, NOT INDEPENDENTLY REVIEWED:
AddGadgets slot0x48 resolves to0xa26374; factory0xa494e4 case5 has RTTI TriggerUnit
at vtable0x276d598. ELF constant entry0x276b7e8 binds GADGET_TRIGGER_UNIT=5.
UpdateTrigger slot0x5e8 resolves to0xa3062c. Event difference0xa4c648 calls
membership0xa4d7e0 through slot0x48, with interval gating and sorted sets.
Membership instructions exclude the owner ID and compare strict squared distance
against trigger radius+candidate field0x34, using separate float32 multiplies
and add. The broadphase adds64. Radius is trigger+0x78; owner ID is+0x80.

UNKNOWN pending binding/review/runtime proof: full semantic mapping of candidate
field0x34 back to Python input, asymmetric radius boundaries, building/fallback
behavior, lifecycle and any broad native contract. Initial old3 trigger cases
had equal model radii and never established whose radius applies. No GX/GB/GM
contract is adopted from these static findings. Next bind the input field, obtain
independent scrutiny, then design a prospective matrix. Original artifacts intact.

## Static field-write re-read, 2026-10-24 (unreviewed, no new measurement)

This host has no Ghidra install, so no new export was produced. The preserved
`private/native/sight-trigger-factory-k1a-v1.txt` was re-read and hash-verified, which
advances one open item: factory `case 5` writes the `TriggerUnit` radius at `+0x78` from
constructor argument `param_1 + 0x14` (int widened to float), the owner id at `+0x80`
from `param_1 + 0xc`, and an unread `+0x7c` from `param_1 + 0x8`. The candidate radius
`+0x34` comes from the broadphase bucket record, not the factory, so it stays unbound.

Details and limits: FACTORY_BINDING_NOTE.md. Still no contract, no consumer, no approval;
the constructor argument block is not yet traced back to the Python `AddGadgets` call.
