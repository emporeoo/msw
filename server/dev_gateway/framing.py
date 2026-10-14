"""Plain TCP gate framing verified against the matched ARM64 build."""
from dataclasses import dataclass
import struct

MAX_BODY = 1024 * 1024


@dataclass(frozen=True)
class Frame:
    method_index: int
    payload: bytes

    def encode(self):
        if not 0 <= self.method_index <= 65535:
            raise ValueError('method index outside uint16')
        if len(self.payload) + 2 > MAX_BODY:
            raise ValueError('frame body exceeds capture limit')
        return struct.pack('<IH', len(self.payload) + 2, self.method_index) + self.payload


class FrameParser:
    def __init__(self):
        self.buffer = bytearray()

    def feed(self, data):
        self.buffer.extend(data)
        frames = []
        while len(self.buffer) >= 4:
            length = struct.unpack_from('<I', self.buffer)[0]
            if not 2 <= length <= MAX_BODY:
                raise ValueError(f'invalid frame body length {length}')
            if len(self.buffer) < length + 4:
                break
            index = struct.unpack_from('<H', self.buffer, 4)[0]
            frames.append(Frame(index, bytes(self.buffer[6:length + 4])))
            del self.buffer[:length + 4]
        return frames

    def finish(self):
        if self.buffer:
            raise ValueError('incomplete frame at end of stream')
