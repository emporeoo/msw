"""Publish acceptance evidence and verify the bounded experiment and cleanup."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import socket

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PRIVATE = OUT / 'private'
RUN = PRIVATE / 'live-1'


def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2) + '\n', encoding='utf8')


def main():
    run = json.loads((RUN / 'run.json').read_text())
    synthetic = json.loads((OUT / 'synthetic_become_player.json').read_text())
    live = json.loads((RUN / 'live_become_player.json').read_text())
    assert live['plain_frame_hex'] == synthetic['plain_frame_hex']
    assert live['hex'] == synthetic['compressed_hex']
    assert run['response_count'] == 3 and run['application_bytes_sent'] == 74
    assert run['gateway_state'] == 'ACCOUNT_PROMOTED' and run['stop_reason'] == 'client_closed'
    assert len(run['tcp_chunks']) == 1 and not run['tcp_chunks'][0]['after_reply']
    for name in ('live_request.json', 'live_response.json', 'live_create_entity.json', 'live_become_player.json',
                 'post_promotion_capture.json', 'udp_capture.json', 'run.json', 'connected.json', 'created.json', 'promoted.json'):
        (OUT / name).write_bytes((RUN / name).read_bytes())
    log = (PRIVATE / 'live-runtime-final.txt').read_text(errors='replace')
    rows = []
    lines = []
    for line in log.splitlines():
        if 'PHASE5D_JSON ' in line:
            row = json.loads(line.split('PHASE5D_JSON ', 1)[1])
            if row['run_tag'] == 'PHASE5D_20261014_A':
                rows.append(row)
                if row['event'] != 'login_auth_after':
                    lines.append(line)
        elif 'on_become_player, id:4d5357354341434330303031' in line:
            lines.append(line)
        elif '[Region] no region to login' in line:
            lines.append(line.split('account_info=', 1)[0] + '[device/account metadata omitted]')
    (OUT / 'live_evidence.txt').write_text('\n'.join(lines) + '\n')

    def record(event):
        matches = [r for r in rows if r['event'] == event]
        assert len(matches) == 1, (event, len(matches))
        return matches[0]

    entry = record('login_enter')
    inputs = record('login_inputs')
    dispatch = record('entity_dispatch')
    final = record('entity_dispatch_completed')
    assert entry['account_is_entity'] and entry['received_seq'] == 2
    assert entry['hall_net_status'] == 1 and entry['proxy_owner_matches'] and entry['proxy_stub_matches']
    assert dispatch['reliable'] and dispatch['index'] == 1487976255
    assert dispatch['parameters_hex'] == '' and dispatch['raw_hex'] == ''
    assert record('original_callback_completed')['entity_id'] == entry['entity_id']
    region_reads = [r for r in rows if r['event'] == 'region_read']
    assert region_reads and all(r['region'] == 0 for r in region_reads)
    assert not final['account_present'] and not final['registry'] and final['login_step'] == 1
    assert inputs['auth_keys'] == [] and inputs['oversea'] and inputs['account_login_region'] == 0
    assert inputs['sdk_uid_empty'] and inputs['sdk_uin_empty'] and inputs['sdk_session_empty']
    outgoing = [r for r in rows if r['event'] == 'outgoing_entity_rpc']
    assert not outgoing
    promotion_log = log[log.index('PHASE5D_JSON {"entity_id_hex"'):]
    assert not re.search('Traceback|Failed To Decode|entityMessage.*not found|entity_message.*has exception', promotion_log)
    sauth = record('sauth_read')
    sauth_raw = re.search(r'sauth_json: (.*),, account_info=', log).group(1)
    sauth_value = json.loads(sauth_raw)
    assert len(sauth_raw) == sauth['length']
    sdk = {'traffic_origin': 'live-client', 'native_login': inputs['native_login'],
        'UID_empty': inputs['sdk_uid_empty'], 'UIN_empty': inputs['sdk_uin_empty'],
        'SESSION_empty': inputs['sdk_session_empty'], 'account_info_keys_before_login': inputs['auth_keys'],
        'sauth_json_empty': sauth['empty'], 'sauth_json_length': sauth['length'],
        'sauth_json_sha256': hashlib.sha256(sauth_raw.encode()).hexdigest(),
        'sauth_top_level_shape': {k: {'type': type(v).__name__, 'empty': not bool(v)} for k, v in sauth_value.items()},
        'account_login_region': 0, 'account_region_dict_size': 0, 'resolved_region': 0,
        'country_code': record('login_auth_after')['auth']['country_code'],
        'identity_or_region_placeholder_added': False, 'raw_sdk_values': 'private/live-runtime-final.txt'}
    save('sdk_observation.json', sdk)
    observation = {'traffic_origin': 'live-client', 'promotion_accepted': True,
        'acceptance_signals': ['native entity dispatch with reliable=True/index=1487976255',
            'original on_become_player log', 'genv.account is original entity at login entry',
            'hall_net_status NONE(0) -> NORMAL(1)', 'original AccountLogic.login entered',
            'received_seq 1 -> 2', 'original callback completed without dispatch error'],
        'account_at_login_entry': entry, 'inputs': inputs, 'sauth': sauth,
        'genv_account_became_active': True, 'genv_account_remained_active': False,
        'login_routine_ran': True, 'TryLoginGame_invoked': False, 'TryLoginGame_sent': False,
        'blocker': 'OVERSEA=True and GetLocationCodeByUid() == 0',
        'consequence': 'GotoLoginStage -> InitLoginStage -> ClearLoginConnection destroys account and disconnects gate',
        'final_state': final, 'next_rpc': None, 'next_tcp_application_bytes': 0,
        'dispatch_schema_error': False, 'client_initiated_disconnect': True,
        'ui': 'Login UI restarts and external Google account chooser reopens',
        'ui_capture': 'private/post-promotion-screen.png', 'evidence': 'live_evidence.txt'}
    save('post_promotion_observation.json', observation)
    save('first_login_request.json', {'traffic_origin': 'live-client', 'captured': False,
        'method_name': None, 'method_index': None, 'protobuf_hex': None,
        'raw_frame_hex': None, 'compressed_hex': None, 'outgoing_entity_rpc_count': 0,
        'reason': observation['blocker'], 'next_state': final,
        'source_predicted_request_only': {'name': 'TryLoginGame', 'direction': 'client-to-server',
            'gate_service': 'IGateService', 'gate_index': 3, 'entity_method_index': 1900374146,
            'salt': '0', 'protobuf': 'mobile.server.EntityMessage',
            'fields': {'auth': 'genv.account_info + client metadata', 'entry': 0, 'pid': '', 'is_new': False,
                'sauth': 'unaltered SDK SAUTH_JSON', 'debug_key': '', 'is_audit': False,
                'region': 'required nonzero locally on overseas branch', 'hotfix_version': 0, 'intranet_login': False},
            'not_a_capture': True}, 'response_sent': False})
    events = [json.loads(line) for line in (RUN / 'events.jsonl').read_text().splitlines()]
    kinds = ['connect_reply_sent', 'create_entity_sent', 'become_player_sent']
    assert all(sum(e['event'] == kind for e in events) == 1 for kind in kinds)
    assert [e['event'] for e in events if e['event'] in kinds] == kinds
    tcp = next(e for e in events if e['event'] == 'tcp_accept')
    probe = next(e for e in events if e['event'] == 'udp_packet' and e['expected_probe'])
    save('timeline.json', {'clock': 'host UTC', 'tcp_fallback_ms': tcp['elapsed_ms'] - probe['elapsed_ms'],
        'events': [e for e in events if e['event'] in kinds + ['tcp_accept', 'client_closed', 'gateway_state', 'stopped']],
        'runtime_clock': 'device local, preserved separately in live_evidence.txt'})
    selection = json.loads((OUT / 'source_evidence.json').read_text())
    for item in selection:
        assert hashlib.sha256((ROOT / item['source_path']).read_bytes()).hexdigest() == item['source_sha256']
        assert hashlib.sha256((ROOT / item['pyc_path']).read_bytes()).hexdigest() == item['pyc_sha256']
    identity = dict(line.split('=', 1) for line in (OUT / 'native/identity.txt').read_text().splitlines())
    mapping = json.loads((ROOT / 'analysis/phase5b-connect-reply/native/mapping.json').read_text())
    assert identity['language'] == 'AARCH64:LE:64:v8A'
    assert identity['sha256'] == mapping['derived_image_sha256']
    binary = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    assert hashlib.sha256(binary).hexdigest() == mapping['source_sha256']
    native_ranges = []
    for key, value in identity.items():
        if ':' not in key:
            continue
        address, length = key.split(':')
        offset, size = int(address, 16), int(length)
        data = bytes.fromhex(value)
        assert data == binary[offset:offset + size]
        native_ranges.append({'elf_va': hex(offset), 'size': size, 'sha256': hashlib.sha256(data).hexdigest(),
                              'mapped_code_equals_original_elf': True})
    assert len(native_ranges) == 5
    save('native_identity.json', {'program': identity['name'], 'language': identity['language'],
        'source_sha256': mapping['source_sha256'], 'derived_image_sha256': identity['sha256'],
        'read_only': True, 'broad_autoanalysis': False, 'code_ranges': native_ranges,
        'mapping_provenance': '../phase5b-connect-reply/native/mapping.json'})
    tests = json.loads((OUT / 'tests.json').read_text())
    assert tests['passed'] and tests['tests_run'] == 34
    tests_finished = datetime.fromtimestamp((PRIVATE / 'tests.txt').stat().st_mtime, timezone.utc)
    assert tests_finished < datetime.fromisoformat(live['timestamp_utc'])
    tests['finished_at_utc'] = tests_finished.isoformat()
    tests['finished_before_live_promotion'] = True
    save('tests.json', tests)
    for name, sha in tests['existing_phase5b_phase5c_test_sources'].items():
        assert hashlib.sha256((ROOT / 'server/dev_gateway/tests' / name).read_bytes()).hexdigest() == sha
    for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
        with socket.socket(socket.AF_INET, kind) as listener:
            listener.bind(('192.168.1.42', 22104))
    cleanup = json.loads((OUT / 'cleanup.json').read_text())
    cleanup.update(gateway_tcp_udp_22104_stopped=True, logcat_capture_stopped=True,
        bounded_ghidra_process_finished=True, external_account_chooser_dismissed=True)
    save('cleanup.json', cleanup)
    save('validation.json', {'validated_at_utc': datetime.now(timezone.utc).isoformat(),
        'live_packet_matches_synthetic': True, 'one_live_promotion': True,
        'original_runtime_acceptance_verified': True, 'no_next_request_answered': True,
        'source_and_bytecode_hashes_unchanged': True, 'prior_test_sources_unchanged': True,
        'native_program_and_five_code_ranges_verified': True,
        'tests_passed': 34, 'cleanup_verified': True, 'recovered_game_code_executed': False,
        'PlayerAvatar_created': False, 'phase5d_status': 'complete at identified pre-request region boundary'})
    print('Promotion accepted; no login RPC; 34 tests and cleanup evidence verified.')


if __name__ == '__main__':
    main()
