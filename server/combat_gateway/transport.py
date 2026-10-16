"""Plain first frame followed by independent persistent zlib in each direction."""
import struct

from server.dev_gateway.framing import FrameParser, MAX_BODY
from server.dev_gateway.transport import CompressedStream


class CombatTransport:
    def __init__(self):
        self.first = bytearray()
        self.parser = FrameParser()
        self.stream = CompressedStream()
        self.active = False

    def feed(self, data):
        if self.active:
            return self.parser.feed(self.stream.decode(data))
        self.first.extend(data)
        if len(self.first) < 4:
            return []
        size = struct.unpack_from('<I', self.first)[0]
        if not 2 <= size <= MAX_BODY:
            raise ValueError('invalid first combat frame length')
        size += 4
        if len(self.first) < size:
            return []
        frames = self.parser.feed(self.first[:size])
        tail = bytes(self.first[size:])
        self.first.clear()
        self.active = True
        if tail:
            frames.extend(self.parser.feed(self.stream.decode(tail)))
        return frames

    def encode(self, frame):
        if not self.active:
            raise ValueError('combat response before first request')
        return self.stream.encode(frame.encode())

    def finish(self):
        if self.first:
            raise ValueError('incomplete first combat frame')
        self.parser.finish()
