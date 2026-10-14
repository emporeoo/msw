"""Check capture bytes and source integrity without importing recovered code."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'server/dev_gate_probe'))
sys.path.insert(0, str(ROOT / 'dev-overrides'))
from probe import parse_first_frame
from build_nxs import build


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rpc = json.loads((OUT / 'first_rpc.json').read_text())
    frame = bytes.fromhex(rpc['frame_hex'])
    parsed = parse_first_frame(frame, (ROOT / 'analysis/protocol-login/message_catalog.json').read_bytes())
    assert parsed['method_index'] == 2 and parsed['method_name'] == 'connect_server'
    assert parsed['frame_length'] == len(frame) == 40
    assert struct.unpack_from('<IH', frame) == (36, 2)
    assert frame[6:].hex() == rpc['protobuf_hex'] and len(frame[6:]) == 34
    assert parsed['decoded']['valid_required_fields'] and not parsed['trailing_bytes_hex']
    udp = json.loads((OUT / 'udp_capture.json').read_text())
    packets = udp['packets']
    assert len(packets) == 10
    assert bytes.fromhex(packets[0]['hex']) == b'\x01' + bytes(21)
    assert all(p['hex'] == '01' and p['length'] == 1 for p in packets[1:])
    assert udp['sent_datagrams'] == 0
    tcp = json.loads((OUT / 'tcp_capture.json').read_text())
    assert tcp['application_bytes_sent'] == 0 and len(tcp['connections']) == 1
    assert tcp['connections'][0]['raw_hex'] == rpc['frame_hex']
    cleanup = json.loads((OUT / 'cleanup.json').read_text())
    assert cleanup['document_bytes_identical'] and not cleanup['temporary_device_files_retained']
    marker = json.loads((OUT / 'override_marker_test.json').read_text())
    encoded = build((ROOT / 'dev-overrides/src/marker.py').read_bytes(), 'DEVELOPMENT_ONLY/marker.py')
    assert hashlib.sha256(encoded).hexdigest() == marker['files'][2]['sha256']
    assert digest(ROOT / 'dev-overrides/generated/neox.xml') == '4e8c1263c84495a5adbeb0789a166c8240a9ea57c71b869067adb535b908f0ab'
    assert digest(ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs') == 'f3214cb3b4bf0c5e12a4e9a580e9ad320c0d6ece24f69a73edb19d440bc2fce7'

    manifest = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']
    evidence = []
    for stem in ('23ea6f5a', 'f416002a', 'c1043fb2', '7167455b', '76eb299e', 'c58a65d3', '59cc801d'):
        record = manifest[stem + '.bin']
        checks = {'blob': digest(Path(record['source_path'])) == record['source_sha256']}
        for ext in ('py', 'pyc'):
            checks[ext] = digest(ROOT / 'recovered-client' / record[ext]) == record['sha256'][ext]
        assert all(checks.values()), stem
        evidence.append({'stem': stem, 'virtual_filename': record['virtual_filename'],
                         'blob_sha256': record['source_sha256'], 'source_sha256': record['sha256']['py'],
                         'pyc_sha256': record['sha256']['pyc'], 'integrity': checks})
    (OUT / 'source_evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
    result = {'status': 'pass', 'capture_origin': 'live-client',
              'frame_roundtrip': True, 'probe_and_retry_bytes': True, 'no_replies': True,
              'marker_rebuild_matches': True, 'unblock_rebuild_matches': True,
              'config_rebuild_matches': True, 'document_restoration_matches': True,
              'source_records_verified': len(evidence), 'recovered_code_executed': False}
    (OUT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
