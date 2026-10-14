"""Derive checkpoint metadata from validated captures and literal client tables."""
from collections import Counter
import json
from pathlib import Path

from extract_catalogue import literals

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def expanded(data, key):
    value = data[key]
    if isinstance(value, dict):
        return value.copy()
    result = expanded(data, value[0]) if len(value) == 3 else {}
    result.update(zip(value[-2], value[-1]))
    return result


if __name__ == '__main__':
    data = literals(ROOT / 'recovered-client/original/py/eb6d8eac.py')
    chapters = []
    for key in sorted(data):
        row = expanded(data, key)
        chapters.append(dict(chapter_id=key, map=row['map_name'], match_id=row.get('match_id'),
            train_type=row['train_type'], assigned_hero=row.get('hero_id'), ai_heroes=row.get('ai_heros', [])))
    save('practice_paths.json', dict(selected_match=301, selected_map='m1', training_ui_mode=330,
        original_training_chapters=chapters, source='active identical NewbieTrainMapProto / eb6d8eac'))
    runs = ['passive-01', 'passive-02', 'practice-03', 'practice-04', 'practice-05']
    explanations = [
        ('Retained guest; fresh observer staging', 'New observer used module hall_env instead of built-in environment',
         'Original hall path works; timer observer needs explicit built-in environment',
         'Read-only timer lookup corrected; no practice packet change',
         'Stable hall and practice samples', 'Hall loaded; no practice action; observer-only callback error',
         'Repeat passive practice with corrected observer'),
        ('Same persisted guest LOAD and stable hall', 'Hero selection empty after original practice entry',
         'Minimal profile clears public open_heroes and leaves integrity digest inconsistent',
         'Passive capture only; later add exact active public catalogue to opt-in bootstrap',
         'Identify first blocking contract', 'StartLocalGame{} accepted locally; SelectUI; no hero list; Back returns hall without response',
         'Supply public catalogue, preserve empty ownership'),
        ('Same guest LOAD; practice catalogue and lifecycle code;99 tests pass', 'Five-minute observation expires before control input',
         'Battle works locally but harness deadline is too short for interactive proof',
         'Practice-only cap raised to900s; bootstrap unchanged',
         'Select, prepare and enter battle', 'CombatUI/PLAYING/m1/Captain America loaded; planned gateway expiry interrupts later control check',
         'Repeat with sufficient bounded connection/observation window'),
        ('Client launched; same database/credential retained', 'Ten-minute listener expires before TCP connection',
         'Login UI delays exceeded listener wait, not a protocol rejection',
         'Restart listener with duration3600; same client retries ordinary Enter Game',
         'Connect and test control', 'Zero UDP/TCP, no protocol responses or database lookup in this attempt',
         'Retry known original connection with fresh account proofs'),
        ('Same client after failed connection; retained guest LOAD;99 tests pass', 'None in selected practice path',
         'Original local simulation should remain controllable with public catalogue and responsive hall',
         'Same practice bootstrap; connection wait3600, observation900; no new packet semantics',
         'Battle control and coherent teardown', 'Captain America moves; local bot/minions; local upgrade/attack;155.517s sampled play; connected return hall and empty session',
         'Phase6C complete; preserve evidence and stop before online combat audit')]
    attempts = []
    for run, values in zip(runs, explanations):
        folder = OUT / 'private' / run
        events = [json.loads(l) for l in (folder / 'events.jsonl').read_text().splitlines()]
        result = json.loads((folder / 'run.json').read_text())
        attempts.append(dict(run=run, first_event_utc=events[0]['timestamp_utc'], last_event_utc=events[-1]['timestamp_utc'],
            **dict(zip(('starting_state','observed_blocker','hypothesis','change','expected_result','actual_result','next_conclusion'), values)),
            stop_reason=result['stop_reason'], frames_sent=result['response_count'], bytes_sent=result['application_bytes_sent'],
            persistent_guest=json.loads((folder / 'persistent_guest.json').read_text())['path']
                if (folder / 'persistent_guest.json').exists() else None,
            evidence=[str((folder / 'events.jsonl').relative_to(OUT)), str((folder / 'run.json').relative_to(OUT))]))
    save('attempts.json', dict(total_live_attempts=5, tcp_connected_attempts=4, practice_entry_attempts=3,
        control_proven_attempts=1, protocol_field_guessing=False, attempts=attempts))
    save('response_catalog.json', dict(new_practice_callback_sent=False,
        rationale='StartLocalGame is a one-way local report; earliest blocking prerequisite is the bootstrap public catalogue',
        responses=[dict(method='create_entity', gate_index=3, class_name='PlayerAvatar', class_index=1873386716,
            target_raw='MSWLOGIN0001', target_hex='4d53574c4f47494e30303031',
            schema=dict(type='Md5OrIndex field2', id='bytes field3', info='MessagePack map bytes field4'),
            added_field=dict(name='open_heroes', type='list of int', count=91,
                source='practice_catalogue.json / installed OpenHeroProto.openhero.heroes'),
            ordering='committed SQL LOAD, account proof, player creation then contiguous promotion, before UI entry',
            persisted_profile_changed=False, ownership_granted=False),
            dict(method='GetHallActivityCb', gate_index=5, index=121271383, target='same PlayerAvatar', parameters={'_':[[]]}),
            dict(method='HallPong', gate_index=5, index=24376704, target='same PlayerAvatar', parameters={'time':'exact request integer'}),
            dict(method='UpdateServerTime', gate_index=5, index=755078075, target='same PlayerAvatar', parameters={'t':'current epoch milliseconds'})],
        practice_notifications=[dict(method='StartLocalGame', index=351309359, gate_index=3, parameters={}, response=None),
            dict(method='ClientCombatGameOver', index=749229985, gate_index=3, parameters={'gi':'local result dict'}, response=None),
            dict(method='LeaveCombatGame', index=1376388969, gate_index=3, parameters={'is_play_again':False}, response=None)]))
    first_run = json.loads((OUT / 'private/passive-02/hall_requests.json').read_text())
    row = next(r for r in first_run if r['entity_method_index'] == 351309359)
    save('first_practice_request.json', dict(classification='CONFIRMED live original UI action',
        order=row['order'], timestamp_utc=row['timestamp_utc'], entity_id_hex=row['entity_id_hex'],
        gate_method='EntityMessage', gate_index=3, method='StartLocalGame', index=351309359,
        parameters={}, parameters_hex=row['parameters_hex'], plain_frame_hex=row['frame_hex'],
        callback_expected=False, retries=False, blocks_progress=False,
        source='dlg_chapter_main.OpenHeroesTraining -> visual_main.StartLocalGame'))
    final_events = [json.loads(l) for l in (OUT / 'private/practice-05/events.jsonl').read_text().splitlines()]
    counts = Counter(e.get('request_name') for e in final_events if e['event'] == 'hall_response')
    save('live_summary.json', dict(final_run='practice-05', hall_response_counts=dict(counts),
        request_count=len(json.loads((OUT / 'private/practice-05/hall_requests.json').read_text())),
        final_run_metadata={k:v for k,v in json.loads((OUT / 'private/practice-05/run.json').read_text()).items() if k!='tcp_chunks'}))
