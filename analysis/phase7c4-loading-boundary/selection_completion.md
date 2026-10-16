# Source-backed completion

BaseSelectHero.CheckPeriodFinish updates AI and collects unconfirmed active members.
Before45s expiry, any unconfirmed member or enabled cancel-confirm prevents finish.
With all10 confirmed and aitrain cancellation disabled, enterFINAL_PREPARE4.
Source expiry can auto-pick/confirm; bounded development leaves missing human lock
as an experiment stop instead. This fallback is traced, not implemented generally.

FINAL_PREPARE4 lasts20s from aitrain.prepare_time. Payload is inperiods.json.
No exchange or cancellation vote is enabled. BaseFinalPrepare expiry entersEND5.
EnterNextPeriod sets5, BaseEnd enters combat_system.StartLoading and sends225,
then NotifyUpdatePeriod sends5. Exact ordering is socket-tested and live-confirmed.
