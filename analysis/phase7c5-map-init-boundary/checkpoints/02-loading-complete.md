# Genuine completion captured before applying it

progress-05 captures automatic gate7 NotifyPlayerFinishLoading487 as
[BIN human_guid,INT487], immediately after the client's final486/100.
It has no additional parameter, callback, service route or reconnect flag.
This stage leaves completion unapplied: server human99, AI100, no created flag,
all-required-loaded=False. No final227 or separate acknowledgment is sent.

Source PlayerFinishLoading during LOADING sets human load_progress100 and calls
SetPlayerCreated(guid,True). IsMemberFinishLoading checks online humans/watchers
and excludes AI. The current one-human/no-watcher match therefore has one blocker.
After another full218-test pass, complete-07 applies the genuine487. Human
progress100, temporary created flag and all-required-loaded=True are captured.
The client remains WAITING5/game LOADING3 with100% VS UI. Six distinct connected
runtime samples and zero tracebacks are verified. No extra227 or acknowledgment
is sent. Dispatch freezes before CoreGameUpdate starts ticks, actors or gameplay.
