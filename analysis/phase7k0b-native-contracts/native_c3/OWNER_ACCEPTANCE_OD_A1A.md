# Owner authorization: OD-A1a option A

2026-10-24. The owner was presented the concrete A/B/C choices in
OD_A1A_PROPOSAL_C3.md, with its existing numeric bounds and exclusions stated,
and replied: **"do what you recommend"**. The implementer recommended option A
and announced that this authorization would be recorded for that scoped schedule.
This records the owner's authorization to follow that recommendation, not an
implementer's independent approval of their own contract.

Approved scope: add only the proposal's integer 15 Hz Update schedule to the
existing OD-A1 crash-free 100121 trajectory/own TRANS domain. Native FPS stays 30;
elapsed=floor((frame+1)*1000/15), with a fresh expression accumulator. Emit every
due 33 ms substep in order; the duration-reaching substep emits update3 then end6;
the first Update begins with2. Keep xz and own TRANS positions <=0.000031,
y <=0.000002, all other fields and event frames exact.

Every original DOMAIN_PROPOSAL_v11.md / OWNER_ACCEPTANCE_v11.md precondition and
exclusion remains, including root map/original42 buildings, model radius5.5,
ground units, 400ms/speed_rate0.5/offset150x0.1 and no selectable crash-corridor unit.
The independent REVIEW_TOOLING_C3.md and REVIEW_CAPTURE_C3.md preceded this choice.
Spatial generalization beyond the 40 measured fixtures remains INFERRED; it is
permitted within this existing domain, not presented as universally proven.

Not approved: the uncaptured spl2 crash path, other cadence/FPS/duration/radius/
hero or geometry domains, new tolerances, GM primitives, coverage reduction,
live allowlist activation, original-client proof or milestone acceptance.
The actual source/integration/client criteria and crash-path gate remain binding.
