"""Assignment runner preserving the committed 7K-0 suite and evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
K0 = ROOT / 'analysis/phase7k0-kit-contract'
BASELINE = '4109ce4'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def write(path, value):
    with path.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def entry():
    assert not git('diff', '--name-only') and not git('diff', '--cached', '--name-only')
    assert git('rev-parse', 'HEAD') == git('rev-parse', BASELINE)
    subprocess.run(['git', 'merge-base', '--is-ancestor', 'd13025f', 'HEAD'], cwd=ROOT, check=True)
    tracked = git('ls-files').splitlines()
    write(HERE / 'entry.json', dict(
        timestamp_utc=datetime.now(timezone.utc).isoformat(), head=git('rev-parse', 'HEAD'),
        branch=git('branch', '--show-current'), clean_tracked_tree=True, empty_index=True,
        pre_setup_porcelain='', starting_database_running=False,
        tracked={name: sha(ROOT / name) for name in tracked if (ROOT / name).is_file()},
        assignment_authority='Owner supplied Autonomous Development Assignment 1, 2026-10-22',
        baseline_review='analysis/phase7k0-kit-contract/FINAL_REVIEW.md',
        starting_database_evidence='No listener observed on 55432; accepted service-after.json reports stopped.'))
    print('Recorded committed baseline and', len(tracked), 'tracked hashes')


def verify():
    import successors
    scoped=successors.current()
    record = json.loads((HERE / 'entry.json').read_text())
    assert git('rev-parse', 'HEAD') == record['head']
    assert not git('diff', '--cached', '--name-only'), 'index changed'
    for name, expected in record['tracked'].items():
        if name not in ('HANDOFF.md', 'ROADMAP.md'):
            assert sha(ROOT / name) == scoped.get(name, expected), name
    pins = json.loads((K0 / 'tooling_pins.json').read_text())
    for name, expected in pins['historical_test_sources'].items():
        assert sha(ROOT / name) == expected, name
    for name, expected in pins['phase_tools'].items():
        assert sha(K0 / name) == expected, name
    return record


def inherited(label):
    verify()
    runner = load('foundations_behavioral', HERE / 'behavioral_runner.py')
    sys.argv = [str(HERE / 'behavioral_runner.py'), label]
    return runner.main()


def run(label):
    assert re.fullmatch('[a-z0-9-]+', label)
    target = HERE / ('tests-' + label + '.json')
    assert not target.exists(), 'fresh label required'
    verify()
    private = HERE / 'private'
    private.mkdir(exist_ok=True)
    inherited_path = HERE / ('behavioral-' + label + '.json')
    with (private / ('suite-' + label + '.txt')).open('x', encoding='utf-8') as log:
        child = subprocess.run([sys.executable, '-X', 'utf8=0', __file__, '--inherited', label],
                               cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    if not inherited_path.exists():
        raise RuntimeError('Inherited runner did not produce a record; see private suite log')
    prior = json.loads(inherited_path.read_text())
    sys.path.insert(0, str(K0))
    tools = load('foundations_k0_tests', K0 / 'test_tooling.py')
    k0_suite = unittest.defaultTestLoader.loadTestsFromModule(tools)
    original_byte_id = 'test_historical_bytes_unchanged'
    k0_cases = [test for group in k0_suite for test in group]
    assert sum(test._testMethodName == original_byte_id for test in k0_cases) == 1

    class BaselineByteGuard(unittest.TestCase):
        def runTest(self):
            completed = subprocess.run([sys.executable, '-X', 'utf8', str(HERE / 'baseline_byte_guard.py')],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.assertEqual(completed.returncode, 0, completed.stdout)

    k0_suite = unittest.TestSuite([test for test in k0_cases if test._testMethodName != original_byte_id]
                                + [BaselineByteGuard()])
    k0_count = k0_suite.countTestCases()
    native = ROOT / 'analysis/phase7k0b-native-contracts'
    native_suite = unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_native_tests', native / 'test_native_contracts.py'))
    native_suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_parent_tile_sol2', native / 'test_parent_tile_sol2.py')))
    native_suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_kit_triggers_k1b', native / 'trigger_k1a/test_kit_triggers_k1b.py')))
    native_suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_trigger_checker_k1b', native / 'trigger_k1a/test_trigger_checker_k1b.py')))
    native_count = native_suite.countTestCases()
    tie_suite = unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_tie_tests', native / 'test_tie_provenance_v3.py'))
    tie_count = tie_suite.countTestCases()
    capture_suite = unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_capture_tests', native / 'test_capture_integrity_v6.py'))
    capture_count = capture_suite.countTestCases()
    force_suite = unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_force_tests', native / 'test_force_integrity_v7.py'))
    force_count = force_suite.countTestCases()
    selection_suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_' + name, native / (name + '.py')))
        for name in ('test_selection_v8', 'test_domain_v9', 'test_rehash_v11', 'test_force_rate_v14', 'test_force_rate_validation_v2')])
    selection_count = selection_suite.countTestCases()
    kit_suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_' + name, ROOT / 'analysis/phase7k1a-shared-core' / (name + '.py')))
        for name in ('test_kit_core_v2', 'test_kit_damage_c3', 'test_kit_selection', 'test_core_corrections_c3', 'test_cooldown_amounts', 'test_kit_attributes_v2', 'test_attack_attributes', 'test_kit_random', 'test_cure_limits_c3', 'test_resource_cure_v2', 'test_buff_refresh_v3', 'test_kit_casting_v3', 'test_random_selection', 'test_damage_boundaries', 'test_damage_immunity_vamp_v3', 'test_cast_forbid_icon_v2', 'test_damage_bonus_branches', 'test_reduce_resource_v2', 'test_addition_damage_break', 'test_immune_health_floor', 'test_damage_review_c3', 'test_nonhero_spell_damage', 'test_vamp_source_consumers', 'test_buff_amount_consumers', 'test_buff_amount_timers', 'test_effect_source_rows', 'test_cast_effect_eligibility', 'test_cast_resource_callbacks', 'test_resource_modifier_callbacks', 'test_buff_delete_callbacks_v3', 'test_level_up_callbacks', 'test_buff_predelete_callbacks', 'test_buff_forbid_icons', 'test_spell_end_callbacks', 'test_source_preflights_sol1', 'test_buff_groups_v2', 'test_buff_group_source', 'test_shield_lifecycle_sol2_v2', 'test_cross_caster_buffs_sol2', 'test_shield_amount_callbacks_sol2', 'test_kit_animation_sol2', 'test_animation_break_cd_sol2', 'test_kit_coroutines_sol2_v2', 'test_buff_add_callbacks_sol2', 'test_callback_refusals_sol1_v2', 'test_buff_dead_eligibility_sol1', 'test_spell_distance_sol1', 'test_kit_switching_sol1', 'test_organic_damage_c3', 'test_coroutine_refusal_lifecycle_sol2_v2', 'test_buff_preadd_sol2', 'test_buff_periodic_sol2', 'test_combined_shields_sol2', 'test_buff_level_bonus_sol2', 'test_post_damage_review_sol1', 'test_post_damage_payload_sol1', 'test_notify_service_sol1', 'test_hook_service_sol1', 'test_captain_hook_names_sol1', 'test_damage_observer_order_impl2', 'test_cast_dispatch_impl2_v2', 'test_control_effects_impl2', 'test_cast_lifecycle_impl2', 'test_parallel_cache_impl2', 'test_lifecycle_boundaries_impl2', 'test_control_duration_impl2', 'test_silenced_attacks_impl2', 'test_silenced_tower_impl2', 'test_final_damage_impl2', 'test_late_organic_impl2', 'test_damage_veto_impl2', 'test_calc_over_impl2', 'test_before_damage_impl2', 'test_health_callbacks_impl2', 'test_damage_context_impl2', 'test_incoming_review_c3', 'test_context_integrations_c3', 'test_callback_stages_c3', 'test_action_options_c3', 'test_addition_action_c3', 'test_review_fatal_order_c3', 'test_speed_dot', 'test_dot_review_c3', 'test_inborn_k1a_v2', 'test_inborn_review_k1a', 'test_speed_repair', 'test_speed_refusal_review', 'test_hit_statistics_k1a', 'test_random_acceptance_k1a', 'test_random_recording_k1a', 'test_cure_statistics_k1a', 'test_hit_fx_k1a_v2', 'test_census_k1a', 'test_assist_enhance_k1a', 'test_atk_switch_k1a', 'test_review_deepseek_k1a')])
    kit_count = kit_suite.countTestCases()
    roster_phase = ROOT / 'analysis/phase7k2-roster-shell'
    roster_suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_roster_' + name, roster_phase / (name + '.py')))
        for name in ('test_roster_data', 'test_roster_runtime', 'test_roster_captain_k0', 'test_roster_captain_world', 'test_roster_birth_packets', 'test_roster_learning', 'test_roster_learning_services', 'test_roster_attack_dependencies_sol2', 'test_roster_damage_lifecycle_sol2', 'test_roster_actor_world_sol2', 'test_roster_attack_data_sol3', 'test_roster_post_damage_sol3')])
    roster_count = roster_suite.countTestCases()
    successor_suite = unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_successor_tests', HERE / 'test_successors_c.py'))
    successor_count = successor_suite.countTestCases()
    tower_phase=ROOT / 'analysis/phase7j3-tower-scaling'
    tower_suite = unittest.defaultTestLoader.loadTestsFromModule(
        load('foundations_tower_level_tests', tower_phase / 'test_tower_levels.py'))
    tower_count = tower_suite.countTestCases()
    with (private / ('tools-' + label + '.txt')).open('x', encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
            unittest.TestSuite([k0_suite, native_suite, tie_suite, capture_suite, force_suite, selection_suite, kit_suite, roster_suite, successor_suite, tower_suite]))
    verify()
    passed = (child.returncode == 0 and prior['passed'] and result.wasSuccessful()
              and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses)
    out = dict(phase='Assignment 1', label=label, timestamp_utc=datetime.now(timezone.utc).isoformat(),
        baseline_head=git('rev-parse', 'HEAD'), runner_sha256=sha(__file__),
        tests_run=prior['tests_run'] + result.testsRun,
        successful_tests=prior['successful_tests'] + result.testsRun - len(result.failures) - len(result.errors),
        inherited_tests=prior['tests_run'], k0_tool_tests=k0_count, native_tool_tests=native_count,
        tie_provenance_tests=tie_count, capture_integrity_tests=capture_count,
        force_forecast_tests=force_count,
        selection_lifecycle_tests=selection_count,
        kit_core_tests=kit_count,
        roster_shell_tests=roster_count,
        successor_guard_tests=successor_count,
        tower_level_tests=tower_count,
        tower_test_sha256=sha(tower_phase / 'test_tower_levels.py'),
        behavioral_runner_sha256=sha(HERE / 'behavioral_runner.py'),
        successor_guard_sha256=sha(HERE / 'successors.py'),
        force_test_sha256=sha(native / 'test_force_integrity_v7.py'),
        force_verifier_sha256=sha(native / 'evaluate_force_v7.py'),
        baseline_byte_guard=dict(original_source=sha(K0 / 'test_tooling.py'),
            original_entry_sha256=sha(K0 / 'implementation-entry.json'),
            context='Original K0 pure-byte test body in isolated verified snapshot; all behavioral tests current tree.',
            snapshot_guard_sha256=sha(HERE / 'baseline_byte_guard.py')),
        scoped_production_successors=__import__('successors').current(),
        capture_test_sha256=sha(native / 'test_capture_integrity_v6.py'),
        capture_verifier_sha256=sha(native / 'evaluate_grid_v6.py'), passed=passed,
        failures=prior['failures'] + [t.id() for t, _ in result.failures],
        errors=prior['errors'] + [t.id() for t, _ in result.errors],
        skipped=prior['skipped'] + [t.id() for t, _ in result.skipped],
        expected_failures=prior['expected_failures'],
        unexpected_successes=prior['unexpected_successes'] + [t.id() for t in result.unexpectedSuccesses],
        inherited_record=inherited_path.relative_to(ROOT).as_posix(), inherited_sha256=sha(inherited_path),
        head_adapter='Committed descendant HEAD only; original successor baseline and all byte guards preserved.',
        superseded_test_sources={'analysis/phase7-autonomous-foundations/test_successors.py': dict(
            original_sha256=sha(HERE / 'test_successors.py'), successor='test_successors_c.py',
            successor_sha256=sha(HERE / 'test_successors_c.py'),
            reason='Checkpoint C production layer; only the current-guard allowlist widens to declared C paths')},
        checkpoint_c_test_successor=dict(
            original='analysis/phase7k1a-shared-core/test_kit_core.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_core.py'),
            successor='analysis/phase7k1a-shared-core/test_kit_core_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_core_v2.py'),
            reason='Unaccepted checkpoint C tests: add missing source effect notifications; preserve original assertions on disk'),
        checkpoint_c_damage_successor=dict(
            original='analysis/phase7k1a-shared-core/test_kit_damage.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_damage.py'),
            successor='analysis/phase7k1a-shared-core/test_kit_damage_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_damage_v2.py'),
            reason='Unaccepted checkpoint C tests: can_crit critical hits are now ported, so the original "can_crit must refuse" assertion is superseded; original assertions preserved on disk'),
        checkpoint_c_vamp_successor=dict(
            original='analysis/phase7k1a-shared-core/test_damage_immunity_vamp.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_damage_immunity_vamp.py'),
            successor='analysis/phase7k1a-shared-core/test_damage_immunity_vamp_v3.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_damage_immunity_vamp_v3.py'),
            intermediate='analysis/phase7k1a-shared-core/test_damage_immunity_vamp_v2.py',
            intermediate_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_damage_immunity_vamp_v2.py'),
            reason='Correct unaccepted ADDITION exemption to NORMAL_RANGE, then implement pinned AoE attenuation; original and v2 preserved'),
        checkpoint_c_buff_refresh_successor=dict(
            original='analysis/phase7k1a-shared-core/test_buff_refresh.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_buff_refresh.py'),
            successor='analysis/phase7k1a-shared-core/test_buff_refresh_v3.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_buff_refresh_v3.py'),
            intermediate='analysis/phase7k1a-shared-core/test_buff_refresh_v2.py',
            intermediate_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_buff_refresh_v2.py'),
            reason='Known timer shapes and source non-reset replacement now ported after pinned bytecode proof; original and v2 preserved'),
        checkpoint_c_casting_successor=dict(
            original='analysis/phase7k1a-shared-core/test_kit_casting.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_casting.py'),
            successor='analysis/phase7k1a-shared-core/test_kit_casting_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_casting_v2.py'),
            reason='Source cost and amount callbacks now implemented; obsolete blanket refusal cases superseded; original preserved'),
        checkpoint_c_resource_cure_successor=dict(
            original='analysis/phase7k1a-shared-core/test_resource_cure.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_resource_cure.py'),
            successor='analysis/phase7k1a-shared-core/test_resource_cure_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_resource_cure_v2.py'),
            reason='Source mana-zero/resource-change callbacks now implemented; obsolete refusal tests superseded; originals preserved'),
        checkpoint_c_reduce_resource_successor=dict(
            original='analysis/phase7k1a-shared-core/test_reduce_resource.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_reduce_resource.py'),
            successor='analysis/phase7k1a-shared-core/test_reduce_resource_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_reduce_resource_v2.py'),
            reason='Source mana-zero/resource-change callbacks now implemented; obsolete refusal tests superseded; originals preserved'),
        checkpoint_c_shield_amount_successor=dict(
            original='analysis/phase7k1a-shared-core/test_shield_lifecycle_sol2.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_shield_lifecycle_sol2.py'),
            successor='analysis/phase7k1a-shared-core/test_shield_lifecycle_sol2_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_shield_lifecycle_sol2_v2.py'),
            reason='Unaccepted shield suite: source amount hooks now supported; keep attribute hook refusal and original suite bytes'),
        checkpoint_c_break_clock_successor=dict(
            original='analysis/phase7k1a-shared-core/test_cast_forbid_icon.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_cast_forbid_icon.py'),
            successor='analysis/phase7k1a-shared-core/test_cast_forbid_icon_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_cast_forbid_icon_v2.py'),
            reason='Unaccepted cast-forbid suite: source animation clock now supports break_cd; retain original refusal bytes separately'),
        checkpoint_c_buff_add_successor=dict(
            original='analysis/phase7k1a-shared-core/test_buff_delete_callbacks.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_buff_delete_callbacks.py'),
            successor='analysis/phase7k1a-shared-core/test_buff_delete_callbacks_v3.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_buff_delete_callbacks_v3.py'),
            intermediate='analysis/phase7k1a-shared-core/test_buff_delete_callbacks_v2.py',
            intermediate_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_buff_delete_callbacks_v2.py'),
            reason='Unaccepted buff lifecycle suite: pre-add events now supported; replace obsolete refusal with positive source contract; original and v2 bytes unchanged'),
        checkpoint_c_unit_bound_wait_successor=dict(
            original='analysis/phase7k1a-shared-core/test_kit_coroutines_sol2.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_coroutines_sol2.py'),
            successor='analysis/phase7k1a-shared-core/test_kit_coroutines_sol2_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_coroutines_sol2_v2.py'),
            reason='Source BIND_UNIT unit-bound waits are now ported, so the original "scaled waits must refuse" assertion is superseded by positive source-yield assertions; original bytes preserved'),
        checkpoint_c_unit_bound_refusal_successor=dict(
            original='analysis/phase7k1a-shared-core/test_coroutine_refusal_lifecycle_sol2.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_coroutine_refusal_lifecycle_sol2.py'),
            successor='analysis/phase7k1a-shared-core/test_coroutine_refusal_lifecycle_sol2_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_coroutine_refusal_lifecycle_sol2_v2.py'),
            reason='Refusal fixtures now use malformed unit-bound yields instead of the newly supported well-formed BIND_UNIT wait; original bytes preserved'),
        checkpoint_c_animation_refusal_successor=dict(
            original='analysis/phase7k1a-shared-core/test_callback_refusals_sol1.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_callback_refusals_sol1.py'),
            successor='analysis/phase7k1a-shared-core/test_callback_refusals_sol1_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_callback_refusals_sol1_v2.py'),
            reason='Animation-bridge refusal case now uses a malformed unit-bound yield because the well-formed BIND_UNIT wait is supported; original bytes preserved'),
        checkpoint_c_post_damage_successor=dict(
            original='analysis/phase7k1a-shared-core/test_sol1_damage_review.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_sol1_damage_review.py'),
            successor='analysis/phase7k1a-shared-core/test_damage_review_sol1_v3.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_damage_review_sol1_v3.py'),
            intermediate='analysis/phase7k1a-shared-core/test_damage_review_sol3_v2.py',
            intermediate_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_damage_review_sol3_v2.py'),
            reason='Source _OnDamage publishes ON_MAKE_/ON_TAKE_DAMAGE (and the ADDITION pair) after health resolves, so the two "any take-damage subscriber must refuse" assertions are superseded; v2 inherits all ten original cases and overrides only those two; v3 additionally preserves the source None subtype instead of normalizing it to zero; original and v2 files stay byte-identical'),
        checkpoint_c_damage_hook_successor=dict(
            original='analysis/phase7k1a-shared-core/test_core_corrections.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_core_corrections.py'),
            successor='analysis/phase7k1a-shared-core/test_core_corrections_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_core_corrections_v2.py'),
            reason='ON_MAKE_DAMAGE is now a post-resolution observer, so that event is dropped from the fail-closed loop and replaced by still-unported pre-calculation events; original bytes preserved'),
        checkpoint_c_dispatch_successor=dict(
            original='analysis/phase7k1a-shared-core/test_cast_dispatch_impl2.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_cast_dispatch_impl2.py'),
            successor='analysis/phase7k1a-shared-core/test_cast_dispatch_impl2_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_cast_dispatch_impl2_v2.py'),
            reason='Pinned _InitSpellById allocates before SpellCheck; require distinct positive failure GUIDs, retain original unaccepted assertion bytes'),
        checkpoint_c_predefense_successors=[dict(original=old, original_sha256=sha(ROOT / old),
            successor=new, successor_sha256=sha(ROOT / new),
            reason='Unaccepted pre-defense refusal assertion superseded by pinned source callback implementation; all original bytes and other assertions retained')
            for old, new in (
                ('analysis/phase7k1a-shared-core/test_kit_damage_v2.py', 'analysis/phase7k1a-shared-core/test_kit_damage_v3.py'),
                ('analysis/phase7k1a-shared-core/test_core_corrections_v2.py', 'analysis/phase7k1a-shared-core/test_core_corrections_v3.py'),
                ('analysis/phase7k1a-shared-core/test_damage_review_sol1_v3.py', 'analysis/phase7k1a-shared-core/test_damage_review_sol1_v4.py'),
                ('analysis/phase7k1a-shared-core/test_organic_attack_damage_sol1.py', 'analysis/phase7k1a-shared-core/test_organic_attack_damage_sol1_v2.py'))],
        checkpoint_c_callback_successors=[dict(
            original='analysis/phase7k1a-shared-core/' + row[0] + '.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core' / (row[0] + '.py')),
            successor='analysis/phase7k1a-shared-core/' + row[3] + '.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core' / (row[3] + '.py')),
            reason='Unaccepted blanket refusal superseded only for pinned source critical/attack/health/cure stages; positive C3 cases added and all originals retained')
            for row in load('callback_successors_c3', ROOT / 'analysis/phase7k1a-shared-core/callback_successors_c3.py').ROWS],
        checkpoint_c_cannot_forbid_successor=dict(
            original='analysis/phase7k1a-shared-core/test_kit_casting_v2.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_casting_v2.py'),
            successor='analysis/phase7k1a-shared-core/test_kit_casting_v3.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_casting_v3.py'),
            reason='Unaccepted blanket cannot_forbid refusal superseded where the pure parent-tile getter is unobservable; refusal retained when the outcome depends on it; v2 bytes unchanged'),
        checkpoint_c_speed_consumer_successor=dict(
            original='analysis/phase7k1a-shared-core/test_kit_attributes.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_attributes.py'),
            successor='analysis/phase7k1a-shared-core/test_kit_attributes_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_kit_attributes_v2.py'),
            reason='Speed now has a source consumer; the multi-attribute refusal fixture uses still-unported atk_distance; all other cases and v1 bytes unchanged'),
        checkpoint_c_speed_repair_successors=[dict(
            original='analysis/phase7k1a-shared-core/' + old + '.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core' / (old + '.py')),
            successor='analysis/phase7k1a-shared-core/' + new + '.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core' / (new + '.py')),
            reason=reason) for old, new, reason in (
                ('test_buff_groups', 'test_buff_groups_v2',
                 'Unaccepted speed-refusal fixture now uses still-unported atk_distance; all original bytes and other assertions retained'),
                ('test_speed_k1a', 'test_speed_repair',
                 'Unaccepted fountain-owner API assertion superseded by byte-identical Fountain adapter integration; all original bytes and other cases retained'))],
        checkpoint_c_atk_switch_successor=dict(
            original='analysis/phase7k1a-shared-core/test_inborn_k1a.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_inborn_k1a.py'),
            successor='analysis/phase7k1a-shared-core/test_inborn_k1a_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_inborn_k1a_v2.py'),
            reason='Unaccepted shield-go refusal superseded because ordinary atk1 switching is now ported; the positive source contract replaces it and all other inherited cases are retained'),
        checkpoint_c_hit_fx_successor=dict(
            original='analysis/phase7k1a-shared-core/test_hit_fx_k1a.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_hit_fx_k1a.py'),
            successor='analysis/phase7k1a-shared-core/test_hit_fx_k1a_v2.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_hit_fx_k1a_v2.py'),
            reason='Unaccepted coexistence-only flush assertion contradicted pinned sfx_system.py:52 early return; independent review F1 replaces only that case, all other inherited cases retained'),
        checkpoint_c_speed_dot_successor=dict(
            original='analysis/phase7k1a-shared-core/test_dot_callbacks_c3.py',
            original_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_dot_callbacks_c3.py'),
            successor='analysis/phase7k1a-shared-core/test_speed_dot.py',
            successor_sha256=sha(ROOT / 'analysis/phase7k1a-shared-core/test_speed_dot.py'),
            reason='Two source speed-dependent DOT rows now load through the reviewed human speed consumer; only obsolete unloaded-speed assertion overridden, all original bytes and other cases retained'),
        new_supersessions=31)
    write(target, out)
    print(json.dumps(out, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('label', nargs='?')
    parser.add_argument('--entry', action='store_true')
    parser.add_argument('--inherited', action='store_true')
    args = parser.parse_args()
    if args.entry:
        entry()
    elif args.inherited:
        raise SystemExit(inherited(args.label))
    else:
        raise SystemExit(run(args.label))
