"""Reviewable five-case replacement plan; deliberately inactive pending owner approval."""
PREFIX = 'server.combat_gateway.tests.'
REPLACEMENTS = {
    PREFIX + 'test_phase7f2_attack.TargetTests.test_secondary_enemy_rejected_before_any_cast_effect':
        PREFIX + 'test_phase7h2_hero_combat.SecondaryTests.test_fan_and_rear_extension_hit_independently_and_exclude_invalid_units',
    PREFIX + 'test_phase7h1_hero_death.HeroDeathTests.test_repeat_hero_kill_is_refused_before_settlement':
        PREFIX + 'test_phase7h2_hero_combat.RepeatAssistTests.test_repeated_kills_pay_bounty_rows_and_first_blood_only_once',
    PREFIX + 'test_phase7h1_hero_death.HeroDeathTests.test_scheduled_repeat_hero_kill_is_recorded_as_rejected':
        PREFIX + 'test_phase7h2_hero_combat.RepeatAssistTests.test_duplicate_scheduled_identity_and_late_damage_cannot_settle_twice',
    PREFIX + 'test_phase7h1_hero_death.HeroDeathTests.test_assist_in_window_is_refused_before_settlement':
        PREFIX + 'test_phase7h2_hero_combat.RepeatAssistTests.test_distant_dead_damager_gets_assist_but_expired_history_does_not',
    PREFIX + 'test_phase7h1_hero_death.HeroDeathTests.test_nearby_ally_is_refused_before_settlement':
        PREFIX + 'test_phase7h2_hero_combat.RepeatAssistTests.test_proximity_rewards_do_not_grant_damage_assist_statistics',
}

# The phase runner executes the historical tests until a recorded owner decision.
OWNER_APPROVAL = None
