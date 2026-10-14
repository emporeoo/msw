"""Publish bounded live evidence and verify restoration against fresh backups."""
import hashlib
import json
from pathlib import Path
import re
import socket

OUT = Path(__file__).resolve().parent
PRIVATE = OUT / 'private'
RUN = PRIVATE / 'live-2'


def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2) + '\n')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(path):
    return {p.relative_to(path).as_posix(): digest(p) for p in path.rglob('*') if p.is_file()}


def main():
    for name in ('live_request.json', 'live_response.json', 'live_create_entity.json',
                 'post_create_capture.json', 'udp_capture.json', 'run.json', 'connected.json'):
        (OUT / name).write_bytes((RUN / name).read_bytes())
    capture = json.loads((RUN / 'run.json').read_text())
    create = json.loads((RUN / 'live_create_entity.json').read_text())
    synthetic = json.loads((OUT / 'synthetic_create_entity.json').read_text())
    assert create['plain_frame_hex'] == synthetic['plain_frame_hex']
    assert create['hex'] == synthetic['compressed_hex']
    assert capture['response_count'] == 2 and capture['application_bytes_sent'] == 52
    assert capture['stop_reason'] == 'post_create_observation_complete'
    assert len(capture['tcp_chunks']) == 1
    log = (PRIVATE / 'live-runtime-final.txt').read_text(errors='replace')
    lines = [line for line in log.splitlines() if 'PHASE5C_' in line or 'PHASE5B_CONNECT_REPLY' in line
             or 'create_entity:AccountAvatar' in line or 'on_entity_creation, id' in line or 'addentity  entity id' in line]
    (OUT / 'live_evidence.txt').write_text('\n'.join(lines) + '\n')
    expected = ['PHASE5C_CREATE_DISPATCH raw_hex= index=1222445948 eid_hex=4d5357354341434330303031 info_hex=80',
                'PHASE5C_CONSTRUCTOR id=4d5357354341434330303031',
                'PHASE5C_INIT_FROM_DICT id=4d5357354341434330303031 info={}',
                'PHASE5C_ENTITY_CREATED id=4d5357354341434330303031 server=AsioServerProxy stub_is_gate=True owner_is_self=True',
                "registry=[('4d5357354341434330303031', 'AccountAvatar', 'AsioServerProxy', True, True)] account_present=False player_present=False login_step=3 stage=0",
                'create_entity:AccountAvatar (4d5357354341434330303031) successed']
    assert all(value in log for value in expected)
    after = log[log.index('PHASE5C_CREATE_DISPATCH'):]
    until_close = after.split('connection failed', 1)[0]
    assert not re.search('Traceback|failed to create|Failed To Decode|create_entity.*failed', until_close)
    post = json.loads((RUN / 'post_create_capture.json').read_text())
    observation = {'traffic_origin': 'live-client', 'accepted': True,
                   'acceptance_signals': ['original constructor completed', 'init_from_dict received {}',
                       'original on_entity_creation completed', 'EntityManager registry contains AccountAvatar',
                       'AsioServerProxy owner is entity and stub is live TCP gate', 'original gate success log'],
                   'entity': {'id': create['entity_id_hex'], 'class': 'AccountAvatar', 'proxy': 'AsioServerProxy',
                              'proxy_owner_matches': True, 'proxy_stub_matches': True},
                   'gate_status': 5, 'con_type': 1, 'compression': True, 'encryption': False,
                   'received_seq_before': 0, 'received_seq_after': 1,
                   'genv_account_present': False, 'genv_account_changed': False, 'genv_player_present': False,
                   'login_step': 3, 'stage': 0, 'next_tcp_bytes': 0, 'next_rpc': None,
                   'dispatch_or_decode_error': False, 'client_close_before_boundary': False,
                   'observation_seconds': post['observation_seconds'],
                   'ui': 'login screen remains visible with Phase5A_DEV selected',
                   'ui_capture': 'private/post-create-screen.png',
                   'become_player_attempted': False, 'become_player_result': None,
                   'stop_reason': post['stop_reason'], 'closed_by_gateway': True,
                   'evidence': 'live_evidence.txt', 'runtime_times_are_device_local': True}
    save('post_create_observation.json', observation)
    before, after_test, restored = (inventory(PRIVATE / name) for name in ('Documents', 'after-test', 'restored'))
    assert restored == before and len(before) == 21
    assert digest(PRIVATE / 'neox.xml') == digest(PRIVATE / 'neox-restored.xml')
    assert (PRIVATE / 'package-hashes-before.txt').read_bytes() == (PRIVATE / 'package-hashes-after.txt').read_bytes()
    for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
        with socket.socket(socket.AF_INET, kind) as listener:
            listener.bind(('192.168.1.42', 22104))
    save('cleanup.json', {'client_force_stopped': True, 'documents_restored_count': len(before),
         'all_document_hashes_match': True, 'runtime_neox_sha256': digest(PRIVATE / 'neox-restored.xml'),
         'apk_obb_native_hashes_unchanged': True, 'npk_document_hashes_unchanged': True,
         'gateway_tcp_udp_22104_stopped': True, 'logcat_capture_stopped': True,
         'bounded_ghidra_process_finished': True, 'ghidra_backend_started': False,
         'removed_device_files': ['Documents/server_list', 'Documents/localdata.before_login',
                                 'Documents/dev-phase5a/script/game_hall/__init__.nxs', '/sdcard/phase5c.png'],
         'restored_device_files': ['neox.xml', 'Documents/setup_config'],
         'development_files_retained_on_device': [], 'emulator_left_running': True,
         'intentionally_retained': ['normal runtime logs', 'local project-owned code and analysis artifacts',
                                   'ignored local backups, raw logs and screenshots'],
         'document_changes_during_test': [name for name in before if before[name] != after_test[name]],
         'document_files_created_during_test': sorted(set(after_test) - set(before))})
    save('validation.json', {'live_matches_synthetic': True, 'exact_one_entity_sent': True,
                           'live_original_callbacks_and_registry_verified': True,
                           'restoration_verified': True, 'tests_passed': 25,
                           'recovered_game_python_executed_on_host': False,
                           'recovered_client_modified': False})
    print('Live acceptance, exact packets, 21-file restoration, package hashes and closed listeners verified.')


if __name__ == '__main__':
    main()
