# Original active practice paths

Evidence: source_evidence.json verifies30 relevant installed modules. Public
availability and map hero lists are updater replacements. The entry, matching,
local initializer and battle systems otherwise match the selected original bytes.
No recovered module was executed on the host or staged to Android.

| Entry | Source function | Mode/map | Requirements and mechanism |
| --- | --- | --- | --- |
| Match -> Training -> Hero Training | dlg_chapter_main.Panel.OpenHeroesTraining | UI330 -> match301, m1 | CheckCanStartLocalGame/out_of_jade and group-battle guard; local core/visual, no matching, no room, no combat endpoint. Chosen and live tested. |
| Training -> Basic | OpenBaseChapter -> dlg_chapter_select -> StartNewbieGameByMapId | chapter10001..10007; matches201..207; xinshou1_1..xinshou1_7 | Original chapter gates, assigned hero1004, configured AI and scripted tasks; train_type1 local battle. More progression/task dependencies than Hero Training. Not tested. |
| Training -> Advanced | OpenAdvancePractice -> chapter selector | chapter20001 maps xinshou2_2/match211; chapter20002 maps xinshou2_1/no match; chapter20003..20007 map xinshou2_3..xinshou2_7/matches212..216 | Original base-chapter completion/unlock gate, assigned heroes and scripted lessons. xinshou2_1 is a hall preparation tutorial, train_type2. Other chapters are local train_type1. No unlock values sent. Not tested. |
| Training -> Devourer of Worlds | OpenGamesTraining -> StartNewbieGameByMapId(30001) | chapter30001, match330, tunxing_guide | Local battle, original tutorial hero1004, scripted Galactus objectives/buffs. Not tested. |
| Hero detail -> Try | hero_display.Panel.InitRightBottomBtn callback | match301, m1 | Same original local initializer with displayed hero/default skin; checks newbie-guide completion and hall/idle/group state, owned-skin check. Active updated source audited. Not tested. |
| Event skin trial | activity_national_menu.Panel.init_btn callback | match301, m1 | Same initializer with event hero/skin and event eligibility. Depends on event data, not an appropriate minimal target. Not tested. |
| Legacy direct Hero Training branch | HallUI.CreateGameByMode(320) | configured match301, m1 | Not exposed by current mode selector. Current MatchUIProto320 lacks group_id, so its preceding group-data guard rejects this legacy branch. Not a usable entry for Phase6C. |
| PvE Clash easy/normal/hard | mode_select_main.InitAi -> CreateGameByMode | UI121/122/123 -> matches6/13/15, pvp_5v5_match_pre_com | Group/team and RequestMatch online path, game type MATCH, server allocation/AI and combat handoff. Distinct from single-player local practice. Not used. |

Chosen path is visible in the active original HallUI and live-proven through real
ADB input. It requires no hero ownership grants, chapter completion, public room,
matching queue or battle server. UI330 is the Training selector, not match330.
Hero Training inside that selector uses match301 and select_id test_pick_formal.

Original StartLocalGame creates a client map ID, one real player F1/slot0 and an
empty other faction. MapRuleProto causes original CombatGame to fill one F2 AI
member with an ai_fill_ ID. Human and bot hero selection occurs locally.
test_pick_formal uses pick_mode ALONE_ONLINE=5 despite nonsync LOCAL=2 execution;
the enum name does not imply a combat connection. SET=2 allows the configured
hero pool without ownership, excluding pay_hero_list unless already owned.

ORIGINAL ACTIVE FLOW: visible Training -> Hero Training. REVIVAL CLUE: the
historical overlay exposed a hidden login map selector by removing internal-build
restrictions. Both ultimately share StartLocalGame, but use different UI entries
and may use different match/select configurations. PROJECT IMPLEMENTATION:
server-supplied public availability catalogue and temporary hall lifecycle record.
No hidden entry, internal flag, data-check switch, battle callback or FSM was forced.
