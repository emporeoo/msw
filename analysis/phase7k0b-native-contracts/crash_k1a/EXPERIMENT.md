# Spl2 crash composition diagnostic

2026-10-24. Native-contract research required by original 7K-1A, not a 7K-1B switch.
No device action before tooling scrutiny and prospective freeze.

The hash-gated ARM64 client RUN_ENV_SERVER is a stand-in, not the missing dedicated
server. Original source is read only; the authored diagnostic runs on the device.
No recovered client Python is executed as host game code.

Freeze28 fixtures:4 each early, late, final-update collision, lateral miss,
friendly exclusion and multiple targets;4 blocked-stop diagnostic cases. All use
the original42 buildings, root tile, radius2/model radius5.5, FPS30, source100121
400ms/speed_rate0.5/offset150*0.1 and integer15Hz Update schedule. Geometry selection
uses source width20, extension15, hostile rectangle and excludes buildings (type6).
Target identities and first collision frame are prospective exact hypotheses.
Source vector arithmetic for query inputs is a hypothesis, not accepted geometry.

Mirror source order: native Update; synchronize ground positions; get own TRANS
events; deduplicate EVENT_UPDATE once per unit; clear the old movement pool; run
GetCrashUnit selection; on collision, StopMove through NotifyStopForceMove.PreNotify,
then IsObstacle2 and optional GetNearestPoint2/Transport. Preserve newly generated
stop/teleport records in the pool for the next Update. Transport orientation is
held at0 in this diagnostic; arbitrary source spell rotation is not established.

StopMove's return, post-stop height/events and blocked-stop nearest/transport
behavior are UNKNOWN before capture. They are recorded, not silently assumed to
pass an acceptance criterion. Source prefix trajectories use the existing model
for residual measurement; post-crash native contract acceptance requires a further
prospective held-out matrix, independent scrutiny and any required owner GB/domain
approval. A diagnostic match does not close the crash gate or enable spl2.

Two identical repetitions and complete stop/snap observations are required. Record
Create, CreateSubTile, all42 AddBuilding, AddUnit/SetNoObstacle, TranslateByExpression,
StopMove and conditional nearest/Transport returns, including False/None. Established
mapper configuration setters and Terminate have no new outcome contract here; their
setup is inherited from the prior oracle. Any setup anomaly blocks native acceptance.
The checker requires raw-to-filtered identity consistency and records full raw-list
hypothesis matches separately. Diagnostic outcomes do not authorize a consumer.
Raw evidence and backups remain ignored under private/. A fresh Documents/config/
package backup precedes staging, with guest/package/native hash gates. Reuse the
unchanged reviewed cleanup helper, restore bytes identically, and restore initial
MuMu/ADB/PostgreSQL service states. Result filename uses its existing allowlist.
