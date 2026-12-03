# Trigger factory field-write binding (static, unreviewed)

> 2026-10-25: partly superseded by STATIC_BINDING_K1B.md. `+0x7c` (`sub_type`) **is** read
> by the membership predicate (bits 8/9 faction filters). `+0x34` is now bound to the
> candidate's `model_radius` for both grids. "No Ghidra install" was wrong
> (GHIDRA_ACCESS_K1B.md).

2026-10-24. Read from the **preserved** ARM64 export
`private/native/sight-trigger-factory-k1a-v1.txt` (hash-verified against
`static-entry-v1.json`). No new Ghidra run, no probe, no contract. This host has no
Ghidra install, so this is a re-read of frozen evidence, not new measurement.

**Classification: UNREVIEWED STATIC PREREQUISITE. Not a GX/GB/GM contract. No consumer.**

## What the preserved export shows

`FUN_00a494e4` is the gadget factory switch. `case 5` allocates `0x88` bytes, installs
vtable `0x276d598` (the `TriggerUnit` RTTI recorded in `static-entry-v1.json`), and writes:

```
*(float *)(plVar5 + 0xf)              = (float)*(int *)(param_1 + 0x14);   // offset 0x78
*(undefined4 *)((long)plVar5 + 0x7c)  = *(undefined4 *)(param_1 + 8);      // offset 0x7c
*(undefined4 *)(plVar5 + 0x10)        = *(undefined4 *)(param_1 + 0xc);    // offset 0x80
```

`plVar5 + 0xf` is byte offset `0xf * 8 = 0x78`, which the membership export already
identified as the trigger radius. `plVar5 + 0x10` is `0x80`, already identified as the
owner id.

## What this advances

The prior report left "bind the input field" open for the **radius and owner** halves.
The factory settles both from the constructor argument block:

- radius `+0x78` ← constructor argument `param_1 + 0x14`, an **int** widened to float;
- owner id `+0x80` ← constructor argument `param_1 + 0xc`;
- an additional `+0x7c` ← `param_1 + 0x8`, which the membership predicate does not read.

That is one step further than `static-entry-v1.json` recorded, and it is derived only
from frozen bytes.

## What remains open

- **`+0x34` is still unbound.** The membership predicate adds the *candidate's* radius at
  `+0x34` to the trigger radius before squaring. That candidate comes from the broadphase
  bucket record (`lVar10 + uVar3 * 0x10`), not from the factory, so the factory export
  cannot bind it. The report's original open item stands for this half.
- The constructor argument block (`param_1 + 0x8/0xc/0x14`) is not yet traced back to the
  Python `AddGadgets` call site, so "arg+0x14 is `model_radius`" remains INFERRED.
- No asymmetric-radii, boundary or owner-movement probe exists; those need runtime
  measurement, which needs the toolchain.

## Consequence

No trigger contract is proposed. `home_speed_refresh` (10018) still needs
`Action_AddTriggerUnit` plus an approved contract, and this note does not change that.
