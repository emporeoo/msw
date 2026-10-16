# Exact source contract

NotifyInitMapVisual409 is gate8 NotifyMessage field1 bytes containing [INT409].
MessagePack91cd0199; complete plain frame0800000008000a0491cd0199.
RunNotify has zero arguments, verified from active normalized Python2 bytecode.
No GUID, map name, map configuration, scene, roster, entities, faction, tick,
seed, time or reconnect flag is inside409. Existing visual_env map context and
installed data supply everything the receiver references.

Receiver MapVisual.MapInit(visual_env.map_name) constructs SPAWN, RES_OCCUPY,
MONSTER and BOOM visual components for this5v5 map. Play_Init is inherited empty;
the BOOM constructor loads its sound bank. It does not explicitly acknowledge,
change client_step or start gameplay. This is the online source path, not a
local-training capture substituted for an unknown payload.

The zero-argument encoding is unit-tested. There is no live409 sender, so no
malformed or duplicate409 can be emitted. Socket tests explicitly prove the
completion boundary emits neither235,222,409 nor228, even after extra packets.
