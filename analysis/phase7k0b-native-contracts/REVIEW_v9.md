**Verdict: SOUND WITH CORRECTIONS.** The models reproduce every capture and the static reading is mostly
right. Freezing is honest and was re-derived. OD-A1 must not go to the owner as written: its domain leaves
out native filters and preconditions that the captures held fixed, and it does not say how thin the
discriminating evidence is for the Update-rehash order and the spl2 crash path.

# REVIEW_v9: independent review of selection v8, domain sweeps v9/v10 and OD-A1

2026-10-22. Independent reviewer, not the author. Read-only except for this file. I ran no device, adb or
phase runner. Scratch scripts are in the session scratchpad only. ARM64 evidence only: the private
decompile hashes match their export JSONs, and the constants were read from the hash-gated
`extracted-apk/lib/arm64-v8a/libclient.so` (63a1f6e4…4e9f).

## Reruns (Q3), exact outcomes

| Command | Outcome |
|---|---|
| `selection_predictions_v8.py check` | exit 0, comparison byte-identical |
| `domain_sweep_v9.py check` | exit 0. force 40/40 landing, 40/40 branch, 33/40 expression, 40/40 within v7; selection 12/12 frozen, 24/24 conditional, 351 queries |
| `domain_sweep_v10.py check` | exit 0. 702 queries, 12/12 frozen, 24/24 conditional |
| `selection_consistency_v8.py` | exit 0: `v3_sequences 6, v2_projections 18, passed` |
| `test_selection_v8.py` / `test_domain_v9.py` | 5/5 OK / 5/5 OK |

Not rerun: phase runners, native probes, live client.

## Static claims (Q1)

CONFIRMED from the decompile and disassembly:
- a2e92c inserts by `fcvtms` floor. The decompile's `(int)` is misleading, but the asm shows fcvtms. It
  walks z-major then x-minor, prepends to the bucket chain, and a full pool skips the entry.
- a2e7e0 unlinks the first matching entry for each covered cell.
- a2e05c snapshots into a map keyed by `*(int*)(unit+8)` (the same id that Aggregate outputs), runs
  a60b54, then rehashes when `|old-new| > (|old|+1)*1e-6`. When `|old|+1 == +inf` the tolerance is 1e-6;
  the model omits that case, which does not matter in practice.
- a31a18/a31d08 run the callback, de-duplicate, then cap. The cap counts only new members (0x100/0x80).
- a31eac pushes units, then buildings, into one heap. The push and pop arithmetic matches `distance_heap`.
- Broad radii: rectangle `sqrt(a²+b²)`, fan `a+10` (0x20), circle `a`. Faction 0x200/0x100/else.
- Fan wrap constants (1dc8b70 = 2π as a double; ±31.4159, ±π, ±2π as f32).

Over-reading or omission:
- **(a)** The rehash block runs only when `*(*(map+0x60)+0xc)==1` and `map+0xc9!=0`. Otherwise a60b54 runs
  with no rehash (rehash.txt l.54, 86, 296). FINDINGS calls +0xc9 "the owner rehash flag" but does not
  name the first gate.
- **(b)** Units with `unit+0x18 == map+0x50` are skipped from the snapshot and the rehash (l.94, 173).
  Nothing explains this (UNKNOWN).
- **(c)** The key of the iterated unit map (map+8) is not visible. "Unit-map key order = id order" is
  INFERRED statically and rests on v8 empirically.
- **(d)** "Immediate rehash on direct setters": the exported a65ee8… callers are fragments. That
  SimpleTransport rehashes is CONFIRMED only empirically. Other setters are UNKNOWN.
- **(e)** The callbacks also filter on `unit+0xd0 <= flags&0xF`. For buildings the threshold is the
  global at 28d00b8. They also reject on `unit+0x59` bit 1, and a31eac returns empty when
  `a5a4fc(map, center)` fails. None of this is modelled.
- **(f)** The fan range check has a lower bound of -10π (1dc8b5c = -31.4159, read from the image). The
  model and docstring only clamp the upper bound.
- **(g)** The docstring says atan2f, but the code uses `f32(math.atan2)` in double. Equivalence to bionic
  atan2f is UNKNOWN.

## Findings

**R9-1 (major): the random sweep barely tests the Update-rehash lifecycle.** I ran wrong-variant replays
through the real `replay` paths, with native positions where needed. They are in the scratchpad
`variants*.py`.

Variants the evidence rejects:
- insertion radius 2.0: v9 12/24, v10 9/24, v8 moveto fails
- rebuild hash every Update: 9/24, 2/24
- buildings-first: 16/24, 9/24
- fan without the 0..2π normalisation and wrap: 14/24, 13/24
- no entry pad: 0/24
- unit pad 2.0: 2/24
- rectangle broad radius = a: 19/24
- unit cap 255 or 257, and cap off: fail v8 unit-cap-260

So the conditional replays are **not circular**. CONFIRMED.

Variants the evidence does not reject:
- **No rehash on Update**: v9 **24/24**, v10 23/24. Only v8 moveto frames 0–3 reject it.
- **Registration order**: v9 24/24, v10 24/24. Only the single v8 moveto case rejects it (frames 4–39,
  two movers).
- Deferred transport: rejected only by v8 and one case in each sweep.

So key-order rehash is CONFIRMED by one discriminating case, not by the 24/24 headline.

*Correction:* in FINDINGS and OD-A1, give the discriminating evidence for each mechanism, with these
counts. Label the map key INFERRED, as in (c). The owner should be told explicitly that key order rests
on one 2-mover case. A held-out multi-mover, cell-crossing capture is recommended before relying on it
for 3+ simultaneous movers.

**R9-2 (major): OD-A1's domain omits preconditions the captures held fixed.** Every capture used:
RUN_ENV_SERVER, `EnableSightMap(True,True)`, flags low nibble 15, `priority=0`, `radius=2`,
`model_radius=5.5`, SetNoObstacle, the 0x59 flag clear, centres on clear root cells, and headings in
(-π, π). Static items (a), (b), (e) and (f) show that native output depends on these. As written, the
"fail closed outside the domain" assertions could not detect a consumer that passes another low nibble,
an untargetable unit, another model radius, or a server mapper configured without the rehash gate.

*Correction:* add these to the OD-A1 domain as asserted preconditions:
- the mapper configuration and rehash gate;
- flag low nibble = 15, with unit +0xd0 below it;
- the +0x59 flag clear;
- model radius in {5.5}, or an argued generalisation, since no other radius was captured;
- |fan heading| ≤ 10π, or model the lower bound;
- query centre accepted by a5a4fc, which is UNKNOWN off clear cells.

**R9-3 (major): the spl2 crash and post-crash snap are composed but never captured.**
`force_probe_v9.py` adds only the caster (l.25–55). No v1/v7/v9 force case has a unit in the swept path.
SCOPING §3.4 requires event identity (crashes) for GX and GB. OD-A1 says the crash check "uses item 1"
and the snap uses the 7K-0 API: that is an INFERRED composition of source and native, not a measured
contract.

*Correction:* do one of these:
- limit items 2–3 to casts whose swept rectangle has no selectable unit, and fail closed otherwise; or
- capture crash cases before approval.

Either way, list the crash path as open work.

**R9-4 (minor): the GB extension at |coord| ≥ 512.** One f32 ulp there is 6.1e-5, above 0.000031. The
v9 force data has 35 coordinate samples at |c| ≥ 512, all with zero residual. All 96 nonzero residual
samples are below 512. Extending the bound as written silently demands bit-exactness beyond ±512, and
those coordinates have little evidence.

*Correction:* state this in OD-A1, or bound the domain. Do not loosen the criterion.

**R9-5 (minor): the 7 `orientation` mismatches and the failed MoveTo forecast.**

Orientation: CONFIRMED that 7 cases (02, 06, 24, 31, 35, 38, 39) differ by exactly ±1 double ulp and
round to the same f32. Every other expression field, the TRANS records and the frames are exact.

The device-versus-host libm `atan2` cause is INFERRED: plausible, but not shown by a direct libm
comparison. It is safe as a non-geometry difference only if the server guarantees that orientation
reaches native only through `f32()`. A ±1 ulp double can, rarely (about 2⁻²⁹), straddle an f32 rounding
boundary, and the double must not feed any other compared output.

*Correction:* say this in FINDINGS, and require an f32-only regression in 7K-1A.

The failed frozen MoveTo forecast is CONFIRMED to be preserved and honestly reported:
- every hypothesis `matches=false`, and `test_discriminating_outcomes` asserts it;
- native stops at -314.400146, 0.599854 short of the target, frame 11;
- FINDINGS l.39 and OD-A1 say so.

**R9-6 (minor): some numbers are not backed by rerunnable scripts.**
- FINDINGS l.48 claims "21 v1 + 20 v2 + 6 v3". `selection_consistency_v8.py` checks 18 v2 and 6 v3, and
  no v1.
- "48 v1 fan/rect outputs" has no committed check. I reproduced 48/48 with `selection_shapes_v9` and
  the map buildings, but they are 12 distinct layouts × sorted/unsorted × 2 repetitions.
- "Native FRIENDLY includes the caster (484 of 616)" counts the FRIENDLY and BOTH modes together.

*Correction:* fix the wording, and add a v1 check in a new, hash-locked script.

**R9-7 (minor): sweep breadth (Q5).**

Broad in space:
- centres in all 9 map thirds-cells: x -469..485, z -468..487;
- units -486..498;
- force starts -517..496;
- 84/351 v9 queries contain an exact unit distance tie;
- 53 queries contain buildings, 16 distinct;
- the 3 kinds are evenly mixed (117 each).

Not exercised:
- unit cap: only at one v8 location (max 21 members and 31 units in the sweeps);
- building cap and pool overflow: never; entries stay far below 1024;
- radii other than 5.5;
- units overlapping buildings: only 4 placements inside a building's model radius;
- fan angular boundaries: the double-atan2 variant is not discriminated, and v1 only probed ±1e-4 rad;
- fan broad radius r+10 against r: observationally equivalent while the insertion radius is at least the
  pad, so it is CONFIRMED statically only;
- rectangle broad radius sqrt against max(a,b): one discriminating query;
- MoveTo: only 17 actions, over 3–7 frames;
- coordinates beyond about ±500 (grid ±548);
- headings outside (-π, π);
- spring sub-tile, IS_SIGHT, rings, OBB, region clip.

The force branches are 34 ray ≥70%, 3 both-blocked, 3 side-steps.

*Correction:* list these gaps in OD-A1 as open work, not as covered domain.

**R9-8 (minor): chronology (Q2).**

Re-derivation is CONFIRMED: every compare re-runs `predict()`, asserts equality with the frozen JSON and
its dependency hashes, and asserts `row['input'] == spec`. The build records embed predictions_sha256,
and these equal the current files (86a7…, 40f8…, 07eb…).

The order "frozen, then built, then captured" rests only on local timestamps:
- v8: freeze 12:25:41, build 12:25:57, capture 12:26:18
- v9: freeze 12:34:39, build 12:34:58, capture 12:35:20
- v10: freeze 12:37:18, build 12:37:35, capture 12:37:53

It also rests on the `open('x')` and `not CAPTURE.exists()` guards. There is no external anchor.

*Correction:* say so in the report. An owner-visible commit of the frozen JSON would anchor it.

**R9-9 (minor): classification and the OD-A1 wording (Q7).**
- No GM approval is implied, there is no coverage reduction, and OD-A1 l.47 says so. CONFIRMED.
- Asking anew to extend the finite-fixture GB, rather than generalising it silently, is consistent with
  OWNER_ACCEPTANCE_v7 and §3.4. CONFIRMED.
- "GX" for selection should read: GX within the asserted domain, with MoveTo evidence conditional on
  native positions, and live parity depending on the accepted movement contracts.

Smallest defensible request: item 1 with the R9-1/R9-2 corrections. Items 2–3 should be limited to
crash-free casts (R9-3), with the |c| ≥ 512 caveat (R9-4). Everything excluded stays in the exception
register.
