"""Replay the versioned natural-objective continuous seal and first-wave prefix."""
import importlib.util
from pathlib import Path
import unittest

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('phase7j2_continuous_golden_test',
                                            PHASE / 'golden_continuous.py')
golden = importlib.util.module_from_spec(spec)
spec.loader.exec_module(golden)


class ContinuousGoldenTests(unittest.TestCase):
    def test_two_replays_match_seal_and_first_wave_prefix(self):
        # Latest successor; each one's replay record pins its own production inputs.
        result = golden.verify()
        self.assertTrue(result['matched'])
        self.assertEqual(result['repetitions'], 2)
        self.assertTrue(result['prefix']['matched'])
        self.assertEqual(result['prefix']['through_ms'], 37933)
        self.assertEqual(result['prefix']['differing_fields'], [])


if __name__ == '__main__':
    unittest.main()
