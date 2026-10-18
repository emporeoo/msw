"""Publish only bounded, source-correlated facts from private guest rehearsal evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
PRIVATE = OUT.parent / 'private/continuation'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(number):
    run = PRIVATE / ('guest' + str(number))
    device = PRIVATE / ('device-login' + str(number))
    epoch = (device / 'epoch.txt').read_text().strip()
    log_path = run / 'final-runtime.txt'
    log = log_path.read_text(errors='replace')
    marker = 'PHASE7G2B_EPOCH ' + epoch
    assert marker in log
    fresh = log.rsplit(marker, 1)[1]
    events = [json.loads(line) for line in (run / 'events.jsonl').read_text().splitlines()]
    state = json.loads((run / 'run.json').read_text())
    integrity = OUT / ('device-integrity-login' + str(number) + '.json')
    restored = json.loads(integrity.read_text())
    selected = [line for line in fresh.splitlines() if 'PHASE5A_CONNECT_GATE ' in line]
    expected = 'server=950104 host=192.168.1.42 port=22104'
    records = [json.loads(line.split('PHASE5D_JSON ', 1)[1])
               for line in fresh.splitlines() if 'PHASE5D_JSON ' in line]
    names = [row['event'] for row in records]
    created = [row for row in records if row['event'] == 'account_created']
    safe_events = []
    for row in events:
        if row['event'] in ('listeners_bound', 'combat_listener_bound', 'tcp_accept',
                            'connect_server', 'connect_reply_sent', 'create_entity_sent',
                            'become_player_sent', 'gateway_state', 'client_closed', 'stopped'):
            safe_events.append({key: row[key] for key in
                ('event', 'timestamp_utc', 'elapsed_ms', 'state', 'reason') if key in row})
    lines = fresh.splitlines()
    reply = next((line for line in lines if 'PHASE5C_CONNECTED ' in line), None)
    wire_reply = next((row for row in events if row['event'] == 'connect_reply_sent'), None)
    mapping = None
    if reply and wire_reply:
        stamp = re.search(r'\[(\d\d:\d\d:\d\d\.\d{3})\]', reply).group(1)
        date = wire_reply['timestamp_utc'][:10]
        client_utc = datetime.fromisoformat(date + 'T' + stamp + '+08:00')
        server_utc = datetime.fromisoformat(wire_reply['timestamp_utc'])
        mapping = dict(client_connected_clock=stamp, client_utc_offset_hours=8,
            server_reply_utc=wire_reply['timestamp_utc'],
            server_minus_client_ms=(server_utc-client_utc).total_seconds()*1000,
            limitation='Single reply anchor includes delivery/handler delay; not synchronized clocks.')
    build = json.loads((device / 'build.json').read_text())
    return dict(attempt=number, traffic_origin='live-client',
        fresh_epoch_present=True, fresh_run_root=True,
        owner_ui='Repeated Enter Game presses reported' if number == 1 else 'One corrected UI-flow retry requested',
        epoch_sha256=hashlib.sha256(epoch.encode()).hexdigest(),
        observer_sha256=digest(device / 'observer.nxs'),
        staged_files=[dict(path=row['path'], sha256=row['sha256']) for row in build['files']],
        native_sha256=restored['native_sha256'], original_launcher=True,
        local_gate_calls=len(selected), local_endpoint_match=bool(selected) and all(expected in line for line in selected),
        sdk_empty_guard_observed='UID_empty=True UIN_empty=True SESSION_empty=True' in fresh,
        region_four_observed=any('LOGIN_COMPLETION_JSON ' in line and
            '"region": 4' in line for line in lines),
        connected_proof_written=(run / 'connected.json').exists(),
        created_proof_written=(run / 'created.json').exists(),
        promoted_proof_written=(run / 'promoted.json').exists(),
        client_account_created=len(created),
        client_creation_schema_valid=bool(created) and all(row['class_name'] == 'AccountAvatar' and
            row['received_seq'] == 1 and row['proxy_stub_matches'] and row['proxy_owner_matches']
            for row in created),
        original_callback_completed=names.count('original_callback_completed'),
        login_enter=names.count('login_enter'),
        online_proof_written=(run / 'guest-online.json').exists(),
        stop_reason=state['stop_reason'], gateway_state=state['gateway_state'],
        observer_errors=fresh.count('PHASE7G2B_OBSERVER_ERROR'),
        traceback_count=fresh.count('Traceback (most recent call last)'),
        client_clock_mapping=mapping, server_events=safe_events,
        restore_record=integrity.relative_to(OUT.parent).as_posix(),
        documents_config_packages_restored=all(restored[key] for key in
            ('documents_identical', 'config_identical', 'packages_native_npk_identical', 'guest_unchanged')),
        raw_evidence_sha256={path.name:digest(path) for path in
            (run / 'events.jsonl', run / 'run.json', log_path, device / 'build.json')})


if __name__ == '__main__':
    destination = OUT / 'guest_attempts.json'
    assert not destination.exists()
    attempts = [summarize(number) for number in (1, 2)]
    destination.write_text(json.dumps(dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
        attempts=attempts, evidence_tier='guest-entry prerequisite only',
        economy_live_executed=False), indent=2)+'\n')
    print('Sanitized guest-attempt evidence written; raw logs remain private')
