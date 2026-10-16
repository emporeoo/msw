# Checkpoint 1: F1 passed

The owner emits its current pre-reparent authoritative coordinates. Each recipient
keeps its own-unit and eight AI notifications local and receives the other human's
packet through the existing bounded queue. AI packets are filtered out of fanout.
Single-client output remains ten local packets per transition.

Source: `240048e3.Action_SetParentTile/Action_ReleaseLayerTile`,
`ba7dd511.NotifySetParentTile.PreNotify/RunNotify`, and
`7d81771c.MapperSystem.SetParentTile`. The client applies the supplied position to
its native mapper and reads back the corrected position. Idle opcode 12 cannot
repair a stale peer tile packet while stopped, so the tile must come from its owner.

317/317 tests pass, including three new focused regressions. Every accepted 7C-9
test source is unchanged. Existing single-client collision coverage still passes.

`f1-pair-02` live passed. Human 12 first moved at +2140 ms after 228, before the
7000 ms transition. Its authoritative transition argument was (-438, -486), and
the peer received that exact packet. Each client accepted exactly 20 unique
unit/layer pairs, no AI duplicates, no receiver traceback, and no dropped frames.
Both humans moved and rendered on both clients. Final own residuals were
0.5173204824 and 0.0949096680 world units. The primary continued for about 43 seconds
after peer closure, with 16 position packets, 388 pongs and 43 clock updates.

Two online attempts: the first was setup-only and rejected because a privacy
overlay covered primary Accept. No movement prohibition or native patch was added.
See `f1_live_validation.json` and ignored per-client logs for exact evidence hashes.
