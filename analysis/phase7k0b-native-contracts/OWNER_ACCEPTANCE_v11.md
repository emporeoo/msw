# Owner acceptance OD-A1 (option A)

2026-10-22. The owner answered **"A: selection + crash-free spl2"** to the decision request
DOMAIN_PROPOSAL_v11.md, after REVIEW_v9.md (SOUND WITH CORRECTIONS) and REVIEW_RESPONSE_v9.md.
The owner was told that the session12 v11 multi-mover capture had not been independently
re-reviewed.

Approved, only inside the asserted preconditions of DOMAIN_PROPOSAL_v11.md, with fail-closed
checks outside them:

1. C-SHAPE ordered selection (selection_model_v8 + selection_shapes_v9), circle/rectangle/fan,
   HOSTILE/FRIENDLY/BOTH: GX within the asserted domain.
2. 1001 spl2 non-penetrate LEAP landing: GX for crash-free casts.
3. The v7 GB trajectory/TRANS criteria (xz and TRANS position <= 0.000031, y <= 0.000002, other
   fields/frames exact) extended to crash-free spl2 casts in that domain.

Not approved: spl2's crash path (uncaptured), any GM model, OBB/ring/sight-filter/sub-tile
behaviour, other radii or hero kits, dedicated-server parity, or coverage reduction. spl2 stays
off live allowlists until its crash path is captured and accepted; 1001 is not K1.
