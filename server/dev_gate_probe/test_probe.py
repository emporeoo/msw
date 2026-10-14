"""Synthetic validation only. These packets are not MSW client evidence."""

import json
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time
import unittest
import uuid

import probe


CATALOG = probe.CATALOG.read_bytes()


class FrameTests(unittest.TestCase):
    def test_fragmented_seed(self):
        frame = bytes.fromhex("020000000000")
        for size in range(len(frame)):
            self.assertIsNone(probe.parse_first_frame(frame[:size], CATALOG))
        result = probe.parse_first_frame(frame, CATALOG)
        self.assertEqual(result["method_name"], "seed_request")
        self.assertEqual(result["protobuf_length"], 0)
        self.assertTrue(result["decoded"]["valid_required_fields"])

    def test_connect_fields_from_descriptor_and_trailing(self):
        payload = bytes.fromhex("10001a03616263")
        frame = struct.pack("<IH", 2 + len(payload), 2) + payload
        result = probe.parse_first_frame(frame + b"trailing", CATALOG)
        self.assertEqual(result["method_name"], "connect_server")
        self.assertEqual(result["trailing_bytes_hex"], b"trailing".hex())
        self.assertEqual(result["decoded"]["fields"][0]["enum_name"], "NEW_CONNECTION")
        self.assertEqual(result["decoded"]["fields"][1]["value_hex"], b"abc".hex())

    def test_invalid_lengths(self):
        for size in (0, 1, probe.MAX_FRAME_BODY + 1):
            with self.assertRaises(ValueError):
                probe.parse_first_frame(struct.pack("<I", size), CATALOG)

    def test_unknown_method_is_preserved(self):
        result = probe.parse_first_frame(struct.pack("<IH", 2, 65535), CATALOG)
        self.assertFalse(result["expected_initial_method"])
        self.assertIsNone(result["method_name"])

    def test_missing_required_type(self):
        result = probe.parse_first_frame(bytes.fromhex("020000000200"), CATALOG)
        self.assertEqual(result["decoded"]["missing_required_fields"], ["type"])

    def test_malformed_protobuf_keeps_raw_frame(self):
        for payload in (b"\x10\x80", b"\x1a\x05x", b"\x00", b"\x12\x00"):
            frame = struct.pack("<IH", 2 + len(payload), 2) + payload
            result = probe.parse_first_frame(frame, CATALOG)
            self.assertIn("decode_error", result)
            self.assertEqual(result["frame_hex"], frame.hex())


class ListenerTests(unittest.TestCase):
    def exercise(self, frame):
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        out = probe.ROOT / "analysis/live-transport/validation" / uuid.uuid4().hex
        process = subprocess.Popen([
            sys.executable, str(Path(probe.__file__)), "--bind", "127.0.0.1",
            "--port", str(port), "--out", str(out), "--duration", "10",
            "--traffic-origin", "synthetic-test",
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 5
            while True:
                try:
                    client = socket.create_connection(("127.0.0.1", port), timeout=0.2)
                    break
                except PermissionError as error:
                    self.fail(f"socket connections are blocked in this environment: {error}")
                except OSError:
                    if process.poll() is not None or time.monotonic() > deadline:
                        if process.poll() is None:
                            process.terminate()
                        stdout, stderr = process.communicate(timeout=2)
                        self.fail(f"listeners did not start: {stdout} {stderr}")
                    time.sleep(0.05)
            client.close()
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
                udp.settimeout(0.2)
                udp.sendto(b"unexpected", ("127.0.0.1", port))
                udp.sendto(probe.EXPECTED_PROBE, ("127.0.0.1", port))
                with self.assertRaises(socket.timeout):
                    udp.recvfrom(65535)
            with socket.create_connection(("127.0.0.1", port), timeout=2) as tcp:
                for part in (frame[:1], frame[1:4], frame[4:5], frame[5:]):
                    tcp.sendall(part)
                    time.sleep(0.03)
                self.assertEqual(tcp.recv(1), b"")
            stdout, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, 0, stdout + stderr)
            udp_capture = json.loads((out / "udp_capture.json").read_text())
            tcp_capture = json.loads((out / "tcp_capture.json").read_text())
            rpc = json.loads((out / "first_rpc.json").read_text())
            run = json.loads((out / "run.json").read_text())
            self.assertEqual([p["expected_probe"] for p in udp_capture["packets"]], [False, True])
            self.assertEqual(udp_capture["sent_datagrams"], 0)
            self.assertEqual(tcp_capture["application_bytes_sent"], 0)
            self.assertEqual(rpc["frame_hex"], frame.hex())
            self.assertEqual(rpc["traffic_origin"], "synthetic-test")
            self.assertEqual(run["stop_reason"], "first_complete_rpc_captured")
            self.assertGreater(run["timing"]["first_probe_to_tcp_accept_ms"], 0)
            print(f"Synthetic artifacts: {out}")
        finally:
            if process.poll() is None:
                process.terminate()
                process.communicate(timeout=5)

    def test_seed_listener_capture_without_reply(self):
        self.exercise(bytes.fromhex("020000000000"))

    def test_connect_listener_capture_without_reply(self):
        self.exercise(bytes.fromhex("0400000002001000"))


if __name__ == "__main__":
    unittest.main()
