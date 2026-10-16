# Source-backed loading state

The original human CombatMember starts with load_progress=-1. The bounded adapter
retains the earlier phase's temporary 0 initialization. StartLoading sets game
LOADING3/start_loading_tick and AI progress100, then sends225 to online humans.
No AI account, actor or network loading request is created.

486 is [BIN player_guid, INT or FLOAT percent, INT486] on gate7. The handler
requires LOADING and FindCombatMember without include_ai. It stores min(99, pct)
and broadcasts227 with the original pct on every update. The source does not
enforce monotonicity, suppress repeats, round floats or reject out-of-range input.
The adapter additionally validates the owner/session/allocation/map/human/roster,
finite numeric 0..100 and exact protobuf/MessagePack shape. BOOL is rejected.
Regressions and repeated values before completion retain source behavior.

LoadVisual caps periodic reports at99. On local resource completion it sets
client_step WAITING5 and sends486/100 followed by487 [BIN player_guid, INT487].
No observed99 report is required before487. NotifyPlayerFinishLoading calls
PlayerFinishLoading(player_guid, False). During LOADING it stores progress100
and calls SetPlayerCreated(player_guid, True) on the original server. It emits
no final227 and no separate acknowledgment. The adapter records that created
flag only in temporary memory; it does not create an actor or PlayerAvatar.

IsMemberFinishLoading checks online non-AI members and watchers. AI are in a
separate dictionary and are excluded. This bounded match has one online human,
nine AI and no watchers. Thus the human487 is the only readiness blocker.
The general source has an IS_SYNC loading-timeout alternative; the adapter
does not fabricate completion or implement that alternative.

The next CoreGameUpdate would mark server PLAYING4, reset current/total ticks,
and call StartServerGame. This adapter stops with loading readiness recorded,
before that state change or any235/222/entity/409/228 notification.

The live progress stage captures487 without applying it. The complete stage
applies487 once, evaluates readiness and freezes dispatch. Duplicate completion
or later progress cannot regress the bounded completed state. Disconnect clears
all progress/completion/created flags and the existing selection/session state.

Reconnect is outside this adapter: the original PLAYING branch rebuilds combat,
clears cached notifications and marks the actor reconnecting. The487 signature
still carries only player_guid; it has no reconnect flag or extra readiness data.
