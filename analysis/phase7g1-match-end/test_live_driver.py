"""Regression for the live proof ending before surrender becomes available."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1]))
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.tests.test_movement import moving_session

spec = importlib.util.spec_from_file_location('live_driver', OUT / 'run_live.py')
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


class ProofDurationTests(unittest.TestCase):
    def test_inherited_boundary_does_not_close_before_surrender(self):
        _, _, session, hall = moving_session()
        hall.allocations.generation = 1
        gateway = driver.MatchEndProofGateway('127.0.0.1', 0, hall,
            lambda name, **values: dict(event=name, **values), lambda *args: None, 'move')
        gateway.sessions.current = session
        gateway.stop_reason = 'gameplay_active'
        gateway.stop_at = 1180
        client = gateway.client = object()
        with patch.object(CombatGateway, 'update_gameplay'), patch.object(driver.time, 'monotonic', return_value=1000):
            self.assertIsNone(gateway.poll())
        with patch.object(CombatGateway, 'update_gameplay'), patch.object(driver.time, 'monotonic', return_value=1500):
            self.assertIsNone(gateway.poll())
        self.assertIs(gateway.client, client)
        self.assertGreater(gateway.stop_at, 1500)


if __name__ == '__main__':
    unittest.main()
