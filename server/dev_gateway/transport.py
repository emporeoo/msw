"""The live client enables zlib after its initial plain connect request."""
import zlib

from .framing import MAX_BODY


class CompressedStream:
    def __init__(self):
        self.output = zlib.compressobj(level=-1, wbits=12, memLevel=5)
        self.input = zlib.decompressobj(wbits=15)

    def encode(self, frame_bytes):
        return self.output.compress(frame_bytes) + self.output.flush(zlib.Z_SYNC_FLUSH)

    def decode(self, wire_bytes):
        data = self.input.decompress(wire_bytes, MAX_BODY + 5)
        if self.input.unconsumed_tail or self.input.unused_data or self.input.eof:
            raise ValueError('unexpected or oversized zlib stream')
        return data
