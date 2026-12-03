# Prospective held-out stop/snap diagnostic

2026-10-24. Native prerequisite for original 7K-1A. No production consumer,
accepted crash contract or owner-approved position bound.

Seed 97162 is fixed before capture, disjoint starts from the diagnostic seed.
The prepared 28 cases cover four each early, late, final-update, lateral miss,
friendly, multiple-target and blocked-stop cases. All four blocked nearest
outcomes move toward negative x; positive-x snaps are unmeasured. Root tile,
42 buildings, radius 2/model radius 5.5, 30 FPS and integer 15 Hz updates stay
fixed. Ground heights vary. Source selection width 20 and extension 15 stay fixed.
Transport orientation is fixed at 0 and make_tp_msg=False. Source Action_Teleport
can derive orientation; full teleport-action fidelity is not established here.

Observe Update and its complete movement pool, clear that old pool, then execute
the source crash callback. Keep cached ground position separate from native
position. Read all three faction pools immediately after StopMove, then reread
without cleanup to detect destructive observation. Record the optional nearest
query and Transport, their returns and the pool immediately after Transport.
Keep the new pool for the next Update and record all remaining updates. No
pool cleanup occurs between StopMove, Transport and the following Update.

The checker binds all model/probe/build/session/checker dependencies, frozen
inputs, installed ARM64 hash, rendered probe, built and actually staged overlay.
It validates complete schemas, finite values, two identical repetitions,
ordered raw and filtered identities, collision frames, full prefix positions
and own TRANS records. It compares cached, post-stop, post-Transport and final
positions, per-call own-source records and every subsequent position/record.
Native False/None returns are retained and compared, never silently discarded.
The prior query-input residual remains separately reported diagnostic evidence.

Proposed new position/record bounds are 0.000031 xz and 0.000002 y. These are
unaccepted GB hypotheses, even if every observation passes. The checker emits
failed hypotheses without changing predictions or acceptance criteria.

Order: independent pre-capture tooling review; prospective exclusive freeze;
record initial service states; fresh device backup and installed hash gate;
build, stage and capture; byte-identical cleanup and initial service restoration;
comparison; separate independent post-capture review. The unchanged restoration
helper owns backup/staging/cleanup, with a new private session and allowlisted
`phase7k0-` result name. Guest, packages and original assets stay intact.

All original crash_k1a tooling, failed build/freeze evidence and captures remain
unchanged. A failed hypothesis requires a preserved failure and a fresh reviewed
experiment before any new measurement, never editing this frozen evidence.
