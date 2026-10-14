"""Passive Phase 5A UDP/TCP observation. No application data is sent."""

import argparse
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
from pathlib import Path
import selectors
import socket
import struct
import time


ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "analysis/protocol-login/message_catalog.json"
EXPECTED_PROBE = b"\x01" + bytes(21)
MAX_FRAME_BODY = 1024 * 1024


def stamp(start_ns):
    now_ns = time.monotonic_ns()
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        "monotonic_ns": now_ns,
        "elapsed_ms": (now_ns - start_ns) / 1_000_000,
    }


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def read_varint(data, offset):
    value = 0
    for shift in range(0, 70, 7):
        if offset >= len(data):
            raise ValueError("truncated protobuf varint")
        byte = data[offset]
        offset += 1
        if shift == 63 and byte > 1:
            raise ValueError("protobuf varint exceeds uint64")
        value |= (byte & 127) << shift
        if byte < 128:
            return value, offset
    raise ValueError("protobuf varint exceeds uint64")


def decode_initial_payload(payload, message):
    fields = {field["number"]: field for field in message["fields"]}
    decoded = []
    seen = set()
    offset = 0
    while offset < len(payload):
        tag, offset = read_varint(payload, offset)
        number, wire = tag >> 3, tag & 7
        if number == 0 or number > 0x1FFFFFFF:
            raise ValueError("invalid protobuf field number")
        field = fields.get(number)
        item = {"number": number, "wire_type": wire, "name": field["name"] if field else None}
        if wire == 0:
            value, offset = read_varint(payload, offset)
            item["value"] = value
        elif wire in (1, 2, 5):
            if wire == 2:
                size, offset = read_varint(payload, offset)
            else:
                size = 8 if wire == 1 else 4
            end = offset + size
            if end > len(payload):
                raise ValueError("truncated protobuf field")
            item["value_hex"] = payload[offset:end].hex()
            offset = end
        else:
            raise ValueError(f"unsupported protobuf wire type {wire}; raw bytes preserved")
        if field:
            expected_wire = {12: 2, 14: 0}.get(field["type"])
            if wire != expected_wire:
                raise ValueError(f"descriptor wire type mismatch for {field['name']}")
            if field["type"] == 14:
                enum_name = field["type_name"].rsplit(".", 1)[-1]
                enum = next(e for e in message["enums"] if e["name"] == enum_name)
                item["enum_name"] = next((k for k, v in enum["values"].items() if v == value), None)
            seen.add(number)
        decoded.append(item)
    missing = [f["name"] for f in fields.values() if f["label"] == 2 and f["number"] not in seen]
    return {"fields": decoded, "missing_required_fields": missing, "valid_required_fields": not missing}


def parse_first_frame(data, catalog_bytes):
    if len(data) < 4:
        return None
    body_length = struct.unpack_from("<I", data)[0]
    if not 2 <= body_length <= MAX_FRAME_BODY:
        raise ValueError(f"invalid or oversized LE32 body length {body_length}")
    frame_length = 4 + body_length
    if len(data) < frame_length:
        return None
    method = struct.unpack_from("<H", data, 4)[0]
    payload = bytes(data[6:frame_length])
    catalog = json.loads(catalog_bytes)
    definition = next((m for m in catalog["services"]["IGateService"] if m["index"] == method), None)
    name = definition["name"] if definition else None
    result = {
        "frame_length": frame_length,
        "body_length": body_length,
        "method_index": method,
        "method_name": name,
        "expected_initial_method": name in ("seed_request", "connect_server"),
        "protobuf_length": len(payload),
        "frame_hex": bytes(data[:frame_length]).hex(),
        "protobuf_hex": payload.hex(),
        "trailing_bytes_hex": bytes(data[frame_length:]).hex(),
        "catalog_sha256": hashlib.sha256(catalog_bytes).hexdigest(),
        "native_binary_sha256": catalog["binary_sha256"],
        "decoded": None,
    }
    if result["expected_initial_method"]:
        message_name = definition["input"].rsplit(".", 1)[-1]
        result["protobuf_message"] = message_name
        try:
            result["decoded"] = decode_initial_payload(payload, catalog["messages"][message_name])
        except ValueError as error:
            result["decode_error"] = str(error)
    return result


def run(bind, port, out, duration, traffic_origin):
    catalog_bytes = CATALOG.read_bytes()
    out.mkdir(parents=True, exist_ok=False)
    start_ns = time.monotonic_ns()
    start = stamp(start_ns)
    udp_packets, connections = [], []
    first_rpc = {"status": "not_captured", "traffic_origin": traffic_origin}
    reason = "duration_expired"
    active = {}
    udp = tcp = None
    selector = selectors.DefaultSelector()
    events = (out / "events.jsonl").open("w", encoding="utf-8", buffering=1)

    def emit(kind, **details):
        event = {"event": kind, **stamp(start_ns), **details}
        events.write(json.dumps(event) + "\n")
        print(json.dumps(event), flush=True)
        return event

    try:
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # Windows reuse can silently share a port with an unrelated listener.
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            for listener in (udp, tcp):
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        udp.bind((bind, port))
        tcp.bind((bind, port))
        tcp.listen(4)
        for listener, label in ((udp, "udp"), (tcp, "tcp")):
            listener.setblocking(False)
            selector.register(listener, selectors.EVENT_READ, label)
        emit("listeners_bound", bind=bind, port=port, protocols=["udp", "tcp"], traffic_origin=traffic_origin)
        deadline = time.monotonic() + duration
        done = False
        while not done and time.monotonic() < deadline:
            for key, _ in selector.select(min(0.25, max(0, deadline - time.monotonic()))):
                sock, label = key.fileobj, key.data
                if label == "udp":
                    data, peer = sock.recvfrom(65535)
                    packet = emit("udp_packet", source=list(peer), destination=[bind, port], length=len(data), hex=data.hex(), expected_probe=data == EXPECTED_PROBE)
                    udp_packets.append(packet)
                elif label == "tcp":
                    client, peer = sock.accept()
                    client.setblocking(False)
                    record = emit("tcp_accept", connection_id=len(connections) + 1, source=list(peer), destination=list(client.getsockname()))
                    record.update(chunks=[], raw_hex="", raw_length=0, closed=False)
                    connections.append(record)
                    active[client] = (record, bytearray())
                    selector.register(client, selectors.EVENT_READ, "client")
                else:
                    record, buffer = active[sock]
                    try:
                        data = sock.recv(65536)
                    except ConnectionResetError:
                        data = b""
                    if not data:
                        record["closed"] = True
                        record["close_observed"] = emit("tcp_closed", connection_id=record["connection_id"])
                        selector.unregister(sock)
                        sock.close()
                        del active[sock]
                        continue
                    chunk = emit("tcp_bytes", connection_id=record["connection_id"], length=len(data), hex=data.hex())
                    record["chunks"].append(chunk)
                    buffer.extend(data)
                    record["raw_hex"] = buffer.hex()
                    record["raw_length"] = len(buffer)
                    try:
                        frame = parse_first_frame(buffer, catalog_bytes)
                    except ValueError as error:
                        emit("framing_mismatch", connection_id=record["connection_id"], error=str(error))
                        reason, done = "framing_mismatch", True
                        break
                    if frame is not None:
                        first_rpc = {"status": "captured", "traffic_origin": traffic_origin, **stamp(start_ns), "connection_id": record["connection_id"], "source": record["source"], **frame}
                        reason, done = "first_complete_rpc_captured", True
                        emit("first_rpc", method_index=frame["method_index"], method_name=frame["method_name"], frame_length=frame["frame_length"])
                        break
    except KeyboardInterrupt:
        reason = "interrupted"
    except Exception as error:
        reason = "harness_error"
        emit("harness_error", error=f"{type(error).__name__}: {error}")
        raise
    finally:
        for record, _ in active.values():
            record["closed_by_harness"] = True
        for sock in list(active) + [udp, tcp]:
            if sock is not None:
                sock.close()
        selector.close()
        matched_udp = [p for p in udp_packets if first_rpc.get("source", [None])[0] == p["source"][0] and p["expected_probe"]]
        accepted = next((c for c in connections if c["connection_id"] == first_rpc.get("connection_id")), None)
        timing = None
        if matched_udp and accepted:
            timing = {
                "correlation": "same source IP; verify client selection separately",
                "first_probe_to_tcp_accept_ms": (accepted["monotonic_ns"] - matched_udp[0]["monotonic_ns"]) / 1_000_000,
                "last_probe_to_tcp_accept_ms": (accepted["monotonic_ns"] - matched_udp[-1]["monotonic_ns"]) / 1_000_000,
                "first_probe_to_complete_rpc_ms": (first_rpc["monotonic_ns"] - matched_udp[0]["monotonic_ns"]) / 1_000_000,
            }
        write_json(out / "udp_capture.json", {"traffic_origin": traffic_origin, "packets": udp_packets, "sent_datagrams": 0})
        write_json(out / "tcp_capture.json", {"traffic_origin": traffic_origin, "connections": connections, "application_bytes_sent": 0})
        write_json(out / "first_rpc.json", first_rpc)
        write_json(out / "run.json", {"started": start, "ended": stamp(start_ns), "bind": bind, "port": port, "traffic_origin": traffic_origin, "stop_reason": reason, "timing": timing, "udp_datagrams_sent": 0, "tcp_application_bytes_sent": 0})
        emit("stopped", reason=reason, timing=timing)
        events.close()
    return 0 if reason == "first_complete_rpc_captured" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", required=True, help="explicit private LAN IPv4, or loopback for synthetic tests")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new capture directory under analysis/live-transport")
    parser.add_argument("--duration", type=float, default=180)
    parser.add_argument("--traffic-origin", choices=("live-client", "synthetic-test"), default="live-client")
    args = parser.parse_args()
    try:
        address = ipaddress.IPv4Address(args.bind)
    except ipaddress.AddressValueError as error:
        parser.error(str(error))
    private_lan = any(address in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
    if not (private_lan or address.is_loopback):
        parser.error("bind must be a private LAN or loopback IPv4 address")
    if not 1 <= args.port <= 65535 or not 0 < args.duration <= 3600:
        parser.error("port must be 1..65535 and duration must be >0 and <=3600 seconds")
    out = args.out.resolve()
    capture_root = (ROOT / "analysis/live-transport").resolve()
    if not out.is_relative_to(capture_root) or out == capture_root:
        parser.error("out must be a new subdirectory of analysis/live-transport")
    return run(str(address), args.port, out, args.duration, args.traffic_origin)


if __name__ == "__main__":
    raise SystemExit(main())
