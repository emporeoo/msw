# All confirmed to final preparation and END

All ten temporary members have nonzero heroes/status2. Next period update enters4
with20,000ms, exchange_hero_list[] and vote_left_duration10,000ms. Non-ranked PvE
has no cancel vote. No active list in4/5; client clears its list, server retains it.
Selection UI stays visible during final adjustment. Actual full duration20.213585s.

BaseFinalPrepare expiry calls EnterNextPeriod5. BaseEnd enters StartLoading inside
entry before NotifyUpdatePeriod runs, giving225 then END1402 withleft_duration0.
No forced END or zero-duration preparation. Expiry auto-selection is source-traced
but not implemented for the bounded adapter, which requires the genuine human lock.
