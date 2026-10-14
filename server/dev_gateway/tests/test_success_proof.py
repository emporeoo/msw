import unittest

from server.dev_gateway.player import PLAYER_ENTITY_ID
from server.dev_gateway.success_proof import SUCCESS_EVENTS, verify_success


class SuccessProofTests(unittest.TestCase):
    def records(self):
        return [dict(event=name, entity_id=PLAYER_ENTITY_ID.hex(), received_seq=4,
            status=[11, 0, 0, 0], online=True, player_present=True, player_is_entity=True,
            stage=1, ui_type=2, current_ui_class='HallUI', login_ui_present=False,
            auth_uid_present=False) for name in SUCCESS_EVENTS]

    def test_original_hall_ui_completion_proves_success_without_sdk_uid(self):
        result = verify_success(self.records())
        self.assertTrue(result['player_present'])
        self.assertTrue(result['login_ui_exited'])
        self.assertFalse(result['auth_uid_present'])

    def test_entry_only_wrong_player_or_missing_ui_exit_is_insufficient(self):
        for records in (self.records()[:-1], list(reversed(self.records())), self.records() + [self.records()[-1]]):
            with self.assertRaises(ValueError):
                verify_success(records)
        for key, value in [('player_is_entity', False), ('status', [12, 0, 0, 0]),
                           ('received_seq', 3), ('entity_id', '0' * 24), ('login_ui_present', True)]:
            records = self.records()
            records[-1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_success(records)
