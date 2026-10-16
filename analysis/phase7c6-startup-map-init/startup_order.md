# Bounded startup order

Genuine487 sets human progress100/created/readiness. It sends no completion reply.
A later gateway poll checks the same original all-loaded condition, excluding AI
from the human/watcher check. This allocation has one human and no watchers.

The original CoreGameUpdate changes server LOADING3 to PLAYING4 and resets
cur_tick_time and total_tick_time to integer0 before StartServerGame. PLAYING
prevents repeating the loading branch. The adapter adds explicit one-shot and
active session/allocation/roster guards. It uses the existing selector poll,
bounded at250ms, instead of claiming the unavailable native scheduler's cadence.
The final live completion-to235 interval is5.377ms. Reconnect and timeout-driven
completion are unsupported. PLAYING itself has no separate notification.

The implemented notification subsequence, in original source order, is:

1. One235: [0,[],true,1,235].
2. Ten individual222 actors, sorted positions1..10.
3. Ten245 heroes, sorted positions1..10. The human246 follows its245.
4. Forty-two245 static building placements, then350 delay-show metadata.
5. One hundred325 system grasses, ascending installed grass IDs.
6. One409: [409]. Stop sending startup notifications here.

The166-packet final startup chain is checked against the real capture and every
receiver completion. Cosmetic spring effects and server-only AI statistics,
waypoints, tower attack logic, triggers and passive effects are classified in
static_startup.md. They are not prerequisites of the409 receiver. This phase
constructs static state without implementing those simulation systems.

After409, original MapSystem.MapInit constructs core SPAWN, MONSTER, RES_OCCUPY,
RIVER, RES_BUFFER and BUILDING_BOOM components and calls Play_Init through a
dictionary. That continuation is not executed by the replacement. Its exact
first wire notification is still unknown. BOOM initialization, for example,
constructs helper units4086/4099 and learns spell208001. Do not assume228 is next.

After MapInit returns, StartServerGame initializes spring triggers, faction
spells, game rules, worldview sound, dynamic data, MVP and hero interaction.
NotifyStartGameGo228 and then combat VX occur later. None is implemented here.

Continuous simulation begins at the next original PLAYING CoreGameUpdateFrame:
frame index/world time advance, movement, timers, commands, AI, spawns, buildings,
map updates and damage run. Its1000ms accumulator later emits recurring235 with
is_force=False and gold-sync data. The adapter never enters that frame function
or advances server time. The client's own visual frame reaches33ms; that is not
a replacement server tick loop.
