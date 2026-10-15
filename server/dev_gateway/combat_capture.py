"""Passive combat-endpoint capture: records UDP/TCP bytes and never replies."""
import selectors
import socket
import struct
import zlib

from .framing import FrameParser
from .protocol import METHOD_INDEX, decode, json_fields

EXPECTED_KCP_PROBE = b'\x01' + bytes(21)
MAX_CONNECTIONS = 8


class CombatConnection:
    def __init__(self, number, peer):
        self.number, self.peer = number, peer
        self.parser = FrameParser()
        self.inflate = None
        self.frames = 0


class CombatCapture:
    def __init__(self, bind, port, emit, save):
        self.bind, self.port, self.emit, self.save = bind, port, emit, save
        self.udp = self.tcp = None
        self.connections = {}
        self.records = []
        self.first_packet = None
        self.first_frame = None
        self.accepted = 0

    def open(self, selector):
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        for sock in (self.udp, self.tcp):
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            sock.bind((self.bind, self.port))
            sock.setblocking(False)
        self.tcp.listen(MAX_CONNECTIONS)
        selector.register(self.udp, selectors.EVENT_READ, 'combat_udp')
        selector.register(self.tcp, selectors.EVENT_READ, 'combat_tcp')
        self.emit('combat_listeners_bound', bind=self.bind, port=self.port, replies_enabled=False)

    def _record(self, kind, **values):
        record = self.emit(kind, order=len(self.records) + 1, **values)
        self.records.append(record)
        if self.first_packet is None and kind in ('combat_udp_packet', 'combat_tcp_bytes'):
            self.first_packet = record
            self.save('first_combat_packet.json', record)
        self.save('combat_capture.json', dict(records=self.records, replies_sent=0))
        return record

    def handle(self, selector, sock, kind):
        """Process one readable combat socket; return True after the first parsed frame."""
        if kind == 'combat_udp':
            data, peer = sock.recvfrom(65535)
            self._record('combat_udp_packet', source=list(peer), length=len(data), hex=data.hex(),
                         expected_kcp_probe=data == EXPECTED_KCP_PROBE)
            return False
        if kind == 'combat_tcp':
            client, peer = sock.accept()
            client.setblocking(False)
            self.accepted += 1
            if self.accepted > MAX_CONNECTIONS:
                client.close()
                self._record('combat_tcp_refused_over_limit', source=list(peer))
                return False
            self.connections[client] = CombatConnection(self.accepted, peer)
            selector.register(client, selectors.EVENT_READ, 'combat_client')
            self._record('combat_tcp_accept', connection=self.accepted, source=list(peer))
            return False
        state = self.connections[sock]
        try:
            data = sock.recv(65536)
        except ConnectionResetError:
            data = None
        if not data:
            selector.unregister(sock)
            sock.close()
            del self.connections[sock]
            self._record('combat_tcp_closed', connection=state.number, reset=data is None,
                         incomplete_hex=state.parser.buffer.hex())
            return False
        values = dict(connection=state.number, length=len(data), hex=data.hex())
        # The gate client sends connect_server plain, then enables a persistent zlib stream.
        plain = data
        if state.inflate is not None:
            try:
                plain = state.inflate.decompress(data)
                values['decompressed_hex'] = plain.hex()
            except zlib.error as error:
                values['decompress_error'] = str(error)
                plain = b''
        self._record('combat_tcp_bytes', **values)
        parsed = False
        frames = []
        try:
            if state.inflate is None:
                # Only the first frame is plain; split exactly at its length prefix.
                state.parser.buffer.extend(plain)
                buffer = state.parser.buffer
                if len(buffer) >= 4:
                    end = 4 + struct.unpack_from('<I', buffer)[0]
                    if len(buffer) >= end:
                        head, rest = bytes(buffer[:end]), bytes(buffer[end:])
                        buffer.clear()
                        frames = state.parser.feed(head)
                        state.inflate = zlib.decompressobj(wbits=15)
                        if rest:
                            frames += state.parser.feed(state.inflate.decompress(rest))
            else:
                frames = state.parser.feed(plain)
        except (ValueError, zlib.error) as error:
            self._record('combat_frame_error', connection=state.number, error=str(error))
            return False
        for frame in frames:
            state.frames += 1
            frame_values = dict(connection=state.number, frame_number=state.frames,
                                method_index=frame.method_index, frame_hex=frame.encode().hex(),
                                protobuf_hex=frame.payload.hex(), plain=state.frames == 1)
            if state.frames == 1 and frame.method_index == METHOD_INDEX:
                try:
                    frame_values['decoded'] = json_fields(decode(frame.payload, 'ConnectServerRequest'))
                except ValueError as error:
                    frame_values['decode_error'] = str(error)
            record = self._record('combat_frame', **frame_values)
            if self.first_frame is None:
                self.first_frame = record
                self.save('first_combat_frame.json', record)
                parsed = True
        return parsed

    def close(self):
        for sock in list(self.connections) + [self.udp, self.tcp]:
            if sock is not None:
                sock.close()
        self.connections.clear()
