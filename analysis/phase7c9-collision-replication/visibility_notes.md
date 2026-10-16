# Visibility and AOI limits

CONFIRMED source distinction: mapper_system7d81771c maintains per-faction sight IDs, sets native in-sight faction, and emits NotifyFaction('NotifyUnitSight',...) when adding/removing a faction sight reference. Removing the last reference clears it. Terrain water/jungle/grass tests and sight-spot creation are separate mapper services. Source and normalized methods are retained in this phase audit.

The existing245 constructor passes [True,True], so current startup remains all visible. Original client automatic804 sight reports are captured without a fabricated acknowledgement. A report's arrival does not mean the replacement calculated authoritative sight or filtered recipients. The replacement has no authoritative enemy fog, brush reveal, stealth, sight-radius, occlusion or AOI interest management.

paired-08 places both humans in faction1. Both original clients instantiate and render both allied human models at the replicated positions. This validates the own-unit assignment and bidirectional movement fanout required here. It cannot validate enemy visibility transitions, fog correctness or competitive information hiding. The per-pair queue is match membership fanout, not spatial AOI.

No visibility module was added because implementing guessed fog would hide replication defects and exceed the needed evidence. Before opposing humans, competitive combat or fog claims, trace native sight queries and authoritative faction recipient rules, reconstruct sight-state notification lifetime and test enter/leave/occlusion on two clients. Dynamic terrain/building destruction also requires the static collision model to change.
