"""Pure host checks for live evidence evaluation; no device or database access."""
from collections import Counter
import importlib.util
from pathlib import Path
import unittest

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('continuous_capture', PHASE / 'evaluate_live_continuous.py')
capture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capture)


class LiveToolingTests(unittest.TestCase):
    def test_later_surrender_cannot_credit_an_earlier_natural_end_and_requeue(self):
        end = dict(args=[1, 230], timestamp_utc='2026-10-21T00:10:00+00:00')
        request = dict(opcode=511, accepted=True, tick=433133)
        before = dict(event='gameplay_request', request=request,
                      timestamp_utc='2026-10-21T00:09:54+00:00')
        after = dict(event='gameplay_request', request=request,
                     timestamp_utc='2026-10-21T00:20:00+00:00')
        self.assertEqual(capture.primary_surrender_events([before, after], [end]), [request])
        self.assertEqual(capture.primary_surrender_events([after], [end]), [])
        self.assertEqual(capture.primary_surrender_events([before], []), [])

    def test_later_match_staging_does_not_count_as_primary_super_proof(self):
        runtime = 'PHASE7J2_EPOCH ' + 'a' * 32 + '\nPHASE7J2_RECEIVER_INSTALLED\n'
        server = [dict(generation=1, tick=0, units=[], heroes=[], trace=[], deaths=[])]
        result = capture.evaluate(runtime, [], server, supplemental=dict(
            staged=[dict(generation=2, tick=250000, unit_id=4068)]))
        self.assertEqual(result['gates']['LW5']['trigger_checks'], [])
    def test_last_hit_checks_nested_gold_notify_and_exact_exp(self):
        after = dict(gold=576, exp=206)
        self.assertTrue(capture.last_hit_wire_matches([[576,576],39],206,after,39))
        self.assertFalse(capture.last_hit_wire_matches([576,39],206,after,39))
        self.assertFalse(capture.last_hit_wire_matches([[576,576],38],206,after,39))
        self.assertFalse(capture.last_hit_wire_matches([[576,576],39],205,after,39))
    def test_deleted_buff_refs_require_prior_deletion_and_exact_remaining_fields(self):
        self.assertTrue(capture.deleted_buff_references([None,69,670], [26,69,670], {26}))
        self.assertTrue(capture.deleted_buff_references([None,100036,69,None,662],
                        [26,100036,69,26,662], {26}))
        self.assertFalse(capture.deleted_buff_references([None,69,670], [26,69,670], set()))
        self.assertFalse(capture.deleted_buff_references([None,70,670], [26,69,670], {26}))
        self.assertFalse(capture.deleted_buff_references([None,69,669], [26,69,669], {26}))
    def test_source_creation_queue_has_next_frame_side_then_mid(self):
        rows = capture.creation_oracle(17000)
        self.assertEqual(len(rows), 24)
        self.assertEqual([(row['event_id'], row['creation_tick']) for row in rows[:4]],
                         [(2023, 8066), (2001, 8066), (2039, 8133), (2017, 8133)])
        self.assertEqual(min(row['creation_tick'] for row in rows if row['way'] == 2), 13066)

    def test_queue_oracle_keeps_three_soldier_siege_composition(self):
        rows = capture.creation_oracle(341000)
        wave10 = [row for row in rows if row['soldier_level'] == 10]
        self.assertEqual(len(wave10), 18)
        self.assertEqual(Counter(row['way'] for row in wave10), {1: 6, 2: 6, 3: 6})
        self.assertEqual(Counter(capture.ORACLE['stats'][str(row['unit_id'])]['sub_type']
                                 for row in wave10), {42: 6, 44: 6, 41: 6})

    def test_clock_outlier_is_retained_and_rejected(self):
        packet = dict(timestamp_utc='2026-10-21T00:00:00+00:00')
        clock = dict(samples=[dict(device_minus_host_low_ms=-2, device_minus_host_high_ms=2)])
        self.assertTrue(capture.receipt_timing(dict(device_wall_seconds=28800.03), packet, clock)
                        ['within_one_67ms_frame'])
        outlier = capture.receipt_timing(dict(device_wall_seconds=28800.106), packet, clock)
        self.assertFalse(outlier['within_one_67ms_frame'])
        self.assertAlmostEqual(outlier['calibrated_receipt_interval_ms'][0], 104, places=4)

    def test_inconsistent_clock_brackets_refuse_evaluation(self):
        with self.assertRaisesRegex(ValueError, 'do not intersect'):
            capture.receipt_timing(dict(device_wall_seconds=28800),
                dict(timestamp_utc='2026-10-21T00:00:00+00:00'),
                dict(samples=[dict(device_minus_host_low_ms=2, device_minus_host_high_ms=1)]))

    def test_empty_capture_cannot_pass_any_live_gate(self):
        runtime = 'PHASE7J2_EPOCH ' + 'a' * 32 + '\nPHASE7J2_RECEIVER_INSTALLED\n'
        result = capture.evaluate(runtime, [], [])
        self.assertEqual(result['verdict'], 'LIVE_GATES_INCOMPLETE')
        self.assertFalse(any(row['passed'] for row in result['gates'].values()))


if __name__ == '__main__':
    unittest.main()
