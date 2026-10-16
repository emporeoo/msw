# Checkpoint 5: one-human live proof passed

`dynamic-one-05` proves present -> removed -> restored for actual building27.
Native IsObstacle2 and server revisions42/43/44 agree. Original right-joystick
movement slides outside the present footprint, crosses its full width after removal
and is blocked/deflected again after restoration. The removed endpoint x=-319.234741
lies beyond the native cell footprint east edge x=-344 and on original clear terrain.
Planned reposition packets are excluded from traversal evidence.

219 genuine owned489 inputs, 95 position12 packets, 43 clock235 packets and 373 pongs.
No receiver traceback, all observed receiver entries complete, pong age p95=135 ms,
maximum138 ms. Stopped native/rendered residuals: present0.0546875341,
removed0.0347290039, restored0.0546875341 world units. No repeated snap-back was
observed in this bounded run. This is supported by native state agreement,
progress samples and stopped residuals, not a per-render-frame reset counter.

Earlier attempts are retained honestly: one03 rejected native restoration because
JSON Unicode keys were ignored by the Python2 binding; byte-string conversion and
native assertions fixed it. One04 passed restoration/residual checks but only entered
the old footprint, so remains PARTIAL. Its file-rename sharing race was fixed with
a bounded retry. One05 used a longer original gesture and passed the strict complete
footprint test. See `dynamic-one-05.json` and `attempts.json`.
