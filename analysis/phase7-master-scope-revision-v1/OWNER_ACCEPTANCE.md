# Owner acceptance of Phase 7 master scope revision v1

2026-10-21. The owner accepted
[PHASE7_MASTER_SCOPE_REVISION_v1_PROPOSED.md](PHASE7_MASTER_SCOPE_REVISION_v1_PROPOSED.md) in the
chat message headed "MARVEL SUPER WAR — PHASE 7 SCOPE ACCEPTANCE", with the clarifications below.
The proposal files in this folder are kept unchanged as the proposal record.

The accepted, authoritative successor is
[analysis/phase7-master-scope/SCOPING_v2.md](../phase7-master-scope/SCOPING_v2.md) (with
[7K0_OUTLINE_v2.md](../phase7-master-scope/7K0_OUTLINE_v2.md),
[dependency_map_v2.json](../phase7-master-scope/dependency_map_v2.json) and
[risk_register_v2.json](../phase7-master-scope/risk_register_v2.json)). The frozen v1
[SCOPING.md](../phase7-master-scope/SCOPING.md) is preserved unchanged.

## Clarifications (as accepted)

1. **Full coverage.** All 91 selectable hero kits and all 100 buyable in-match equipment items remain
   Phase 7 completion requirements. A documented exception does not automatically count as completed
   functionality. Any proposed reduction of coverage requires the owner's explicit approval.
2. **PvE Clash.** Production matchmaking requires exactly five real humans against five AI opponents.
   No AI fills missing human slots before a match starts. Reduced-human matches are development
   fixtures only. Five genuine original-client instances are mandatory for final acceptance.
3. **Native geometry.** GX/GB/GM is adopted. 7K-0 researches and measures the contracts and proposes
   numeric GB bounds from evidence; the owner approves them before they become implementation
   acceptance criteria. GM requires explicit approval per primitive.
4. **Method.** Source-guided hand ports, generated checklists and reusable shared systems. No
   wholesale recovered-code transpilation or execution.
5. **7K-0 authorization.** Reversible native device probes, the read-only Hero Training trace pilot
   and passive original-client input capture are approved, under the established preservation rules.
6. **Five-client provisioning.** Planning for five separate device instances and five independent
   guest identities is approved. Do not clone credentials or modify the retained guest. Do not alter
   existing instances without coordinating the work.
7. **Disconnect policy.** The final decision stays open until 7N. Investigate original takeover AI
   against idle behaviour before recommending a final solution. Do not silently assume that the
   no-AI-matchmaking rule prohibits mid-match takeover.
8. **Other decisions.** D-5, D-7, D-8, D-9 and D-10 are accepted as recommended: development-only
   pay-hero testing; UDP/KCP and reconnect outside P7-COMPLETE; 7J-3 may run beside 7K-0 only; the
   early P7-PLAYABLE checkpoint; source-guided skill-using Easy AI.

## Where each clarification changed the proposal

| # | Proposal wording | Accepted wording (v2) |
|---|---|---|
| 1 | M4: register "empty, or every entry carries an owner decision" | v2 §0.1, §3.3 M4, §3.4, §13.2: the register must be empty; an entry is open work; a reduction is a scope change |
| 2 | Five clients required | v2 §0.2, §13.5: five *genuine original-client instances* explicitly mandatory |
| 3 | Owner "fixes" bounds when accepting 7K-0 | v2 §0.3, §3.4, 7K-0 outline §8: 7K-0 proposes; owner approval precedes use; GM per primitive |
| 6 | "Approve now" provisioning | v2 §0.6: planning approved; execution coordinated; existing instances untouched without coordination |
| 7 | Recommended idle disconnect for P7 | v2 §0.7, §9.4: open; 7N investigates takeover AI against idle and recommends |

## Execution model

Sol independently scopes and executes each milestone from SCOPING_v2.md (§18), without a separate
implementation handoff by default. Each milestone is independently reviewed and owner-accepted before
the next begins.
