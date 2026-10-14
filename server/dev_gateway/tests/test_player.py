import json
from pathlib import Path
import tempfile
import unittest

import msgpack

from server.dev_gateway.bootstrap import account_create_frame
from server.dev_gateway.framing import Frame, FrameParser
from server.dev_gateway.login_experiment import LoginExperiment
from server.dev_gateway.player import (PLAYER_CLASS_INDEX, PLAYER_ENTITY_ID, player_create_frame,
                                       player_profile, player_promote_frame)
from server.dev_gateway.protocol import decode, serialize_connect_reply
from server.dev_gateway.promotion import become_player_frame
from server.dev_gateway.state import LoginState
from server.dev_gateway.transport import CompressedStream


class PlayerTests(unittest.TestCase):
    def test_profile_has_only_audited_initialization(self):
        profile = player_profile(1791968400000, 4)
        self.assertEqual(set(profile), {'svr_time', 'base_comp', 'hero_comp', 'combat_comp', 'rank_comp', 'display_comp'})
        self.assertEqual(profile['base_comp']['aid'], 1)
        self.assertEqual(profile['base_comp']['region'], 4)
        for name in ('hero_comp', 'combat_comp', 'rank_comp', 'display_comp'):
            self.assertEqual(profile[name], {})
        for time, region in [(0, 4), (1, 0), (True, 4)]:
            with self.assertRaises(ValueError):
                player_profile(time, region)

    def test_player_wire_target_and_schema(self):
        profile = player_profile(1791968400000, 4)
        frame = player_create_frame(profile)
        fields = decode(frame.payload, 'EntityInfo')
        self.assertEqual((frame.method_index, fields['type']), (3, {'index': PLAYER_CLASS_INDEX}))
        self.assertEqual(fields['id'], PLAYER_ENTITY_ID)
        self.assertEqual(msgpack.unpackb(fields['info'], raw=False), profile)
        promoted = decode(player_promote_frame().payload, 'EntityMessage')
        self.assertEqual(promoted, {'id': PLAYER_ENTITY_ID, 'method': {'index': 1487976255}})

    def test_five_frames_share_one_compressor(self):
        frames = [Frame(2, serialize_connect_reply()), account_create_frame(), become_player_frame(),
                  player_create_frame(player_profile(1791968400000, 4)), player_promote_frame()]
        sender, receiver, parser = CompressedStream(), CompressedStream(), FrameParser()
        stream = b''.join(sender.encode(frame.encode()) for frame in frames)
        actual = []
        for byte in stream:
            actual.extend(parser.feed(receiver.decode(bytes([byte]))))
        self.assertEqual(actual, frames)
        self.assertFalse(receiver.input.eof)

    def test_login_state_order_and_compatibility_identity(self):
        state = LoginState()
        with self.assertRaises(ValueError):
            state.advance('PLAYER_CREATED', 'PLAYER_PROMOTION_SENT')
        with self.assertRaises(ValueError):
            state.received({'region': 0})
        state.received({'region': 4})
        self.assertEqual(state.pending_player_id, PLAYER_ENTITY_ID)
        self.assertEqual(state.compatibility_account, 'msw-development')
        with self.assertRaises(ValueError):
            state.received({'region': 4})

    def test_experiment_proof_gating_and_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            sent = []
            experiment = LoginExperiment(out, lambda name, **v: v,
                lambda name, v: (out / name).write_text(json.dumps(v)),
                lambda frame: sent.append(frame) or frame.encode())
            experiment.flow.received({'region': 4})
            experiment.poll('PROMOTION_SENT')
            self.assertEqual(sent, [])
            experiment.poll('ACCOUNT_PROMOTED')
            self.assertEqual(sent[0].method_index, 3)
            proof = {'entity_id': PLAYER_ENTITY_ID.hex(), 'class_name': 'PlayerAvatar', 'received_seq': 3,
                     'proxy_owner_matches': True, 'proxy_stub_matches': True, 'player_present': False,
                     'aid': 1, 'region': 4, 'original_init_completed': True, 'original_create_completed': True}
            (out / 'player-created.json').write_text(json.dumps({**proof, 'received_seq': 2}))
            with self.assertRaises(ValueError):
                experiment.poll('ACCOUNT_PROMOTED')
            self.assertEqual(len(sent), 1)
            (out / 'player-created.json').write_text(json.dumps(proof))
            experiment.poll('ACCOUNT_PROMOTED')
            self.assertEqual(sent[1], player_promote_frame())
            (out / 'lobby-boundary.json').write_text(json.dumps({'player_present': True}))
            self.assertTrue(experiment.poll('ACCOUNT_PROMOTED'))
            self.assertEqual(experiment.flow.state, 'LOBBY_BOUNDARY')
            self.assertEqual(len(sent), 2)

    def test_actual_early_lobby_request_prevents_late_promotion(self):
        frame = FrameParser().feed(bytes.fromhex(
            '1b0000000300120c4d53574c4f47494e303030311a0610c8b88ea308220180'))[0]
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            sent, saved = [], {}
            experiment = LoginExperiment(out, lambda name, **v: v,
                lambda name, v: saved.update({name: v}),
                lambda frame: sent.append(frame) or frame.encode())
            experiment.flow.received({'region': 4})
            experiment.poll('ACCOUNT_PROMOTED')
            self.assertTrue(experiment.request(frame))
            self.assertEqual(experiment.flow.state, 'LOBBY_REQUEST_CAPTURED')
            self.assertEqual(saved['first_post_login_rpc.json']['entity_method_name'], 'GetHallActs')
            (out / 'player-created.json').write_text('{}')
            experiment.poll('ACCOUNT_PROMOTED')
            self.assertEqual(len(sent), 1)
            first = saved['first_post_login_rpc.json']
            self.assertTrue(experiment.request(Frame(3, b'')))
            self.assertEqual(saved['first_post_login_rpc.json'], first)


if __name__ == '__main__':
    unittest.main()
