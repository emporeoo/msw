import unittest

import msgpack

from server.dev_gateway.bootstrap import ACCOUNT_ENTITY_ID
from server.dev_gateway.framing import Frame, FrameParser
from server.dev_gateway.login import parse_login_request
from server.dev_gateway.protocol import bytes_field, encode_varint
from server.dev_gateway.promotion import TRY_LOGIN_GAME_INDEX
from server.dev_gateway.transport import CompressedStream


class LoginTests(unittest.TestCase):
    def setUp(self):
        self.args = dict(auth={}, entry=0, pid='', is_new=False, sauth='', debug_key='',
                         is_audit=False, region=4, hotfix_version=0, intranet_login=False)

    def frame(self, args=None, target=ACCOUNT_ENTITY_ID, index=TRY_LOGIN_GAME_INDEX):
        identifier = b'\x10' + encode_varint(index << 1)
        return Frame(3, bytes_field(2, target) + bytes_field(3, identifier) +
                     bytes_field(4, msgpack.packb(self.args if args is None else args, use_bin_type=False)))

    def test_empty_legacy_identity_is_structurally_accepted(self):
        self.assertEqual(parse_login_request(self.frame()), self.args)

    def test_live_python2_binary_strings(self):
        args = {k.encode(): v.encode() if isinstance(v, str) else v for k, v in self.args.items()}
        identifier = b'\x10' + encode_varint(TRY_LOGIN_GAME_INDEX << 1)
        frame = Frame(3, bytes_field(2, ACCOUNT_ENTITY_ID) + bytes_field(3, identifier) +
                      bytes_field(4, msgpack.packb(args, use_bin_type=True)))
        self.assertEqual(parse_login_request(frame), self.args)

    def test_login_target_method_fields_and_types(self):
        invalid = [self.frame(target=b'MSW5CACC0002'), self.frame(index=1),
                   self.frame({**self.args, 'region': 0}), self.frame({**self.args, 'auth': ''}),
                   self.frame({**self.args, 'unknown': 1}), self.frame({**self.args, 'entry': False})]
        for frame in invalid:
            with self.subTest(frame=frame), self.assertRaises(ValueError):
                parse_login_request(frame)
        frame = self.frame()
        with self.assertRaises(ValueError):
            parse_login_request(Frame(5, frame.payload))
        with self.assertRaises(ValueError):
            parse_login_request(Frame(3, frame.payload[:-1]))

    def test_login_compression_and_fragmented_frame(self):
        sender, receiver, parser = CompressedStream(), CompressedStream(), FrameParser()
        wire = sender.encode(self.frame().encode())
        frames = []
        for byte in wire:
            frames.extend(parser.feed(receiver.decode(bytes([byte]))))
        self.assertEqual(parse_login_request(frames[0]), self.args)


if __name__ == '__main__':
    unittest.main()
