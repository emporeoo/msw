# Phase 7 scope addendum — PROPOSED

2026-10-21. **Status: PROPOSED. Not accepted.** It amends nothing until the owner accepts it.
The original master scope, `analysis/phase7-master-scope/SCOPING.md`, is unchanged and
remains authoritative until then.

Evidence: [`PVE_CLASH_SOURCE_AUDIT.md`](PVE_CLASH_SOURCE_AUDIT.md). Labels follow that
document. This addendum separates three things on purpose:

- **SOURCE** — what the original client/source supports (CONFIRMED unless marked);
- **DEV** — the current development and test configuration;
- **PROJECT** — the proposed final project requirement (a decision, never a historical claim).

It does not redesign Phase 7, does not reorder 7J-2/7K/7L, and moves no gameplay work into 7J-2.

## P1. Mode definition (master scope §3 first paragraph)

**Current text:** "The map is `pvp_5v5_match_pre_com`, match id 6, vs computer, with one or two
allied humans."

**Proposed text:**

> The mode is **PvE Clash** (UI 120), difficulty **Easy** (UI 121, match 6, enum `COM5V0`) on
> `pvp_5v5_match_pre_com`. SOURCE: PvE Clash matches up to five human players together on
> faction 1 against five computer heroes on faction 2 (`MatchIdProto` remark "5玩家匹配打人机";
> MatchProto type 3 `faction_player_count (5, 0)`; party `match_5v5` size 5). The shared core
> fills every vacant slot on either faction with an AI member (`is_ai_fill True`). Whether the
> live queue ever started with fewer than five humans is UNKNOWN.
> DEV: matches currently run one human (or two in the paired harness) with AI fill on all
> remaining slots. That is a supported configuration and a development subset, not the
> authentic five-human composition.
> PROJECT: Phase 7 targets PvE Clash Easy with **one to five** humans on faction 1 and AI fill
> for every vacant slot.

Normal (13) and Hard (15) differ in AI grade only (`AIMapProto`: 1018, 1019, UB). They stay out
of Phase 7 unless the owner adds them.

## P2. Factual relabel (master scope §2 and §27)

The line "Ten heroes, nine idle computer heroes; two humans are both faction 1" is CONFIRMED
**as a description of the current development roster**. It should not be read as the mode's
composition.

Proposed relabel: "DEV roster: one human plus nine AI members (four allied fill, five enemy).
SOURCE full composition: five humans plus five enemy AI; allied AI only fills vacancies or takes
over a lost human."

The scope paragraph "Scope finding needing an owner decision (D-1): the vs-computer match has
nine computer heroes" should read "…has five enemy computer heroes, plus AI fill for any vacant
allied slot".

## P3. 7M — computer-hero behaviour (master scope §20 row 11, §23)

- **SOURCE:** a hero is AI-controlled when its actor `is_computer`. Faction and position are
  irrelevant. In authentic PvE Clash that means the five faction-2 heroes always, any faction-1
  vacancy, and, through takeover AI `1025`, a disconnected or idle human.
- **PROJECT (proposed):** keep the accepted D-1 bounded subset unchanged (lane follow, nearest
  valid target and basic attack, retreat to the well at low HP, respawn). Change only its
  acceptance target:
  - the **five enemy heroes** are the primary acceptance target and must be live-proven;
  - allied fill heroes use the same controller and are tested at integration tier, or live when
    a run has vacancies;
  - implement one controller seam (human input or AI brain → the same movement/attack intents
    in the shared engines), not a second simulation path;
  - takeover of a lost human is **not** required in 7M. Record it for 7N or later.
- AI grade: implement the Easy grade subset only (1018). Normal/Hard grades are out of scope.

## P4. 7N — integration and hardening (master scope §20 row 12, §19, §23)

M9 currently asks for "one two-client allied live run through a full match end". Two clients
cannot establish five-client behaviour. The proposal splits 7N:

- **7N-1 N-human generalization** (precondition for the five-human gate):
  - replace the pair-shaped `PairedMatch`/`paired_server` container with an N-member match
    (1–5 humans on faction 1) that reuses the existing runtime, journal, combat and match-end;
  - widen roster/bootstrap validation to 1–5 faction-1 humans with source AI fill;
  - route peer human movement through the match journal instead of the pair-only relay;
  - make **F4** (simultaneous duplicate hero pick, `can_du_1_faction False`) a required gate;
  - bound journal retention and per-recipient backlog (F2 local part);
  - integration tests with five sessions; live proof with the clients available (at least two).
- **7N-2 five-human PvE Clash acceptance**: five original, unmodified clients, each with its own
  independently provisioned guest identity, play one PvE Clash Easy match to a full match end;
  all five see results, return to the hall and re-queue.

**Owner prerequisite (decision D-7N).** The project has two established MuMu instances
(`16384`, `16416`) and forbids cloning a guest credential. 7N-2 needs five device instances and
five independent guest identities. If the owner cannot provision five, the proposal is: 7N-2 runs
with the maximum provisioned (at least three), P7-COMPLETE records the shortfall explicitly, and
the claim stays "N-client proven, five-client not yet live-proven". Simulated protocol clients
may supplement integration testing but never substitute for original-client evidence.

Also in 7N, as today: ALL_FLEE, N1, two-match isolation. Takeover AI for a lost human
(`tuoguan_ai_id 1025`) is proposed as optional 7N scope, replacing DEATH-4 development policy
where reached.

## P5. P7-COMPLETE gate (master scope §3 must-have table)

Proposed changes only; M1–M7 are unchanged.

| # | Current | Proposed |
|---|---|---|
| Heading | "functionally complete for one map and mode" | "…for PvE Clash Easy (match 6) on `pvp_5v5_match_pre_com`" |
| M8 | "Computer heroes present, killable and respawning, with a bounded behaviour subset per D-1" | "All computer-controlled heroes (the five enemy heroes, plus allied fill) use the D-1 bounded behaviour through one controller seam; enemy behaviour live-proven" |
| M9 | "One two-client allied live run through a full match end" | "M9a: N-human generalization with 1–5 humans (7N-1). M9b: a five-human original-client live run through a full match end, or the owner-recorded maximum provisioned with the shortfall stated (7N-2)" |
| Non-gating list | — | Add: Normal/Hard difficulty grades; takeover AI unless 7N reaches it |

The one-human and two-human configurations remain valid **development tiers** for every
milestone before 7N. Their evidence is not invalidated.

## P6. Phase 8 — preserve for Classic 5v5 PvP

Record in the Phase 8 boundary (master scope §24):

- Classic PvP **Match Game** (UI 110, match 1) runs on map **`5v5_small`**, not
  `pvp_5v5_match_pre_com`; ranked variants use `pvp_5v5_match_pre` and the fog map
  `pvp_5v5_match`. PvP needs new map data (static collision, waypoints, towers, spawn events)
  and, for fog maps, real sight/AOI. It is not just a ten-human roster.
- Preserve: controller-by-actor; faction-generic engines; one match-owned runtime; per-recipient
  journal cursors; per-connection send isolation.
- Extend: humans on faction 2; party/queue across both factions; matchmaking; hero-select
  ban/pick modes; settlement and rank.

## P7. What does not change

- 7J-2 continues exactly as scoped (repeating waves, scaling, `soldier_enhance`, super minions,
  cleanup). Waves are faction-symmetric and independent of the number of humans. See
  `analysis/phase7j2-continuous-waves/PHASE7J2_DEEPSEEK_IMPLEMENTATION_HANDOFF.md`.
- 7K, 7L order and content.
- The D-1 behaviour subset itself.
- No accepted evidence is relabelled as invalid; only the mode-composition wording changes.

## Decisions requested from the owner

1. Accept P1/P2 (mode definition and relabel).
2. Accept P3 (7M acceptance target = enemy heroes, controller seam).
3. Accept the 7N split (P4) and decide **D-7N** (provision five devices and five independent guest
   identities, or a recorded maximum).
4. Accept P5 (P7-COMPLETE wording) and P6 (Phase 8 notes).
