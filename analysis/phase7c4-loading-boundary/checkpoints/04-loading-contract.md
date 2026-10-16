# Online loading contract before live use

CONFIRMED active source: CombatSystem.StartLoading marks LOADING3, saves loading
start tick server-side and sets all AI load_progress100. It sends NotifyStartLoading
map_name,False,member.faction to the human. Gate8 NotifyMessage bytes contains
[BIN pvp_5v5_match_pre_com,BOOLfalse,INT1,INT225]. No roster/hero/skin/timestamp.
Client reuses its CombatGame and member selections, names empty AI from hero data,
sets gameLOADING3/client_stepLOADING4 and schedules LoadVisual.StartLoading.

BaseEnd.EnterPeriod invokes StartLoading inside EnterNextPeriod before the
subsequent NotifyUpdatePeriod. Preserve225 before END1402. FINAL_PREPARE uses20s
with exchange_hero_list[] and vote_left_duration10000 from the default cancel
extension even though this PvE has no cancel vote. No active list in period4/5.

LoadVisual reports per-player progress automatically with gate7 opcode486:
[BIN human_guid,number progress,486]. Progress can be FLOAT. Completion487 is later.
Capture the first genuine loading packet without answering; no409/228/spawn/sync.
