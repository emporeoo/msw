# Next bounded slice

Phase 5D is complete at the permitted blocker boundary. One matched promotion
was accepted, genv.account was active at original login entry, and the exact
pre-request region failure was observed. There is no real TryLoginGame request
to respond to yet.

Next task: establish an explicit development region through the client's original
region/default mechanism, with a fresh backup and without adding SDK identity or
changing SAUTH_JSON. The static minimum is a nonzero existing ERegionCode; MAS=4
is an existing choice consistent with this runtime's MY country metadata. Treat
that as chosen development state, not authenticated account data.

In a fresh connection, reuse the accepted CONNECTED and AccountAvatar creation,
verify the target, and send one identical become_player. Capture the first
outgoing login RPC and stop without replying. Expected from source only:
IGateService.entity_message=3, EntityMessage, inner TryLoginGame=1900374146,
salt '0', account ID, reliable true, ten-field MessagePack map. Decode the actual
bytes before planning a subsequent server response. No login handler or
PlayerAvatar profile is prepared by Phase 5D.

Preserve the fresh proof sequence, native raw init bytes 8f000006, both salt-0
indices, and the persistent compressor. The previous watcher was started before
the agreement UI and expired without releasing a packet; start its bounded wait
after that UI step. Only one promotion was sent in the whole Phase 5D session.

No dispatch/schema/compression error or traceback was observed. The disconnect
was initiated by the client's original GotoLoginStage cleanup. The final old
gate object status must not be used as proof that the connection survived.
genv.account/player and the registry were cleared; login_step restarted HTTP(1).

Cleanup: original config and all 21 document hashes restored, packages/NPKs
unchanged, development files removed, app/logger/gateway/Ghidra stopped, TCP/UDP
22104 free, external chooser dismissed. MuMu stays running. Private raw logs,
SDK/device metadata, screenshots and backups remain local and ignored.
