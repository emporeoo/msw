"""Check measured projections and preservation, without approving new tolerances."""
import json
import unittest
from unittest.mock import patch
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_v1 as evidence


class NativeContractsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sealed = evidence.seal()
        cls.comparison = evidence.compare(cls.sealed)

    def test_sealed_numeric_evidence_reproduces(self):
        self.assertEqual((HERE / 'native_oracle_v1.json').read_bytes(), evidence.encoded(self.sealed))
        self.assertEqual((HERE / 'comparison_v1.json').read_bytes(), evidence.encoded(self.comparison))

    def test_rotated_membership_matches_without_tie_claim(self):
        rows = [r for r in self.comparison['cases'] if r['kind'] in ('fan', 'rectangle')]
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(r['membership_exact'] for r in rows))
        self.assertTrue(all(r['order_contract'].startswith('OPEN:') for r in rows))

    def test_nonpenetrate_rays_landings_and_source_branches(self):
        rows = [r for r in self.comparison['cases'] if r['kind'] == 'force']
        self.assertEqual(len(rows), 20)
        self.assertTrue(all(r['destination_xz_exact'] and r['branch_exact'] for r in rows))
        self.assertEqual(self.comparison['ray_queries'], 52)
        self.assertEqual(self.comparison['ray_mismatches'], 0)
        self.assertTrue({'positive-side', 'negative-side', 'both-sides-blocked', 'ray-at-least-70-percent'}
                        <= {r['predicted_branch'] for r in rows})

    def test_expression_events_keep_exact_frames(self):
        rows = [r for r in self.comparison['cases'] if 'event_mismatch_frames' in r]
        self.assertEqual(len(rows), 32)
        self.assertFalse(any(r['event_mismatch_frames'] for r in rows))
        self.assertTrue(all(r['proposed_frame_bound'] == 0 for r in rows))
        self.assertTrue(all('y/terrain-height model remains open' in r['scope'] for r in rows))

    def test_visibility_filter_projection(self):
        rows = [r for r in self.comparison['cases'] if r['kind'] == 'sight']
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]['mismatch_frames'])
        self.assertIn('does not independently model visibility', rows[0]['scope'])

    def test_failed_edge_fixtures_stay_excluded(self):
        rows = [r for r in self.comparison['cases'] if 'fixture_defect' in r]
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(r['proposed_class'] is None for r in rows))

    def test_no_owner_approval_fabricated(self):
        self.assertFalse(self.comparison['numerical_bounds_approved'])
        self.assertTrue(all(not r['owner_approved'] for r in self.comparison['cases']))

    def test_device_restoration_and_build_provenance(self):
        for session, label, probe in [('session0', 'shapes-v1', 'shape_probe_v1'),
                                      ('session1', 'force-v1', 'force_probe_v1'),
                                      ('session2', 'edge-v2', 'edge_probe_v2')]:
            record = json.loads((HERE / 'live' / ('device_integrity-' + label + '.json')).read_text())
            for flag in ['document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
                         'npks_identical', 'guest_unchanged', 'generated_overlay_removed']:
                self.assertTrue(record[flag], (session, flag))
            self.assertEqual(record['document_count'], 113)
            build = json.loads((HERE / ('build-' + probe + '-' + session + '.json')).read_text())
            self.assertEqual(build['native_sha256'], evidence.NATIVE)
            self.assertEqual(build['probe_sha256'], evidence.sha(HERE / (probe + '.py')))

    def test_changed_map_or_arithmetic_helper_is_rejected(self):
        pins = json.loads((HERE / 'provenance_v1.json').read_text())
        targets = [name for name in pins['files'] if name.endswith('collision.py') or '/private/maps/' in name]
        self.assertGreater(len(targets), 1)
        original = evidence.sha
        for name in targets:
            target = evidence.ROOT / name
            with self.subTest(name=name), patch.object(evidence, 'sha', side_effect=lambda path:
                    'changed' if Path(path) == target else original(path)):
                with self.assertRaisesRegex(AssertionError, 'dependency drift'):
                    evidence.verify_provenance()


if __name__ == '__main__':
    unittest.main()
