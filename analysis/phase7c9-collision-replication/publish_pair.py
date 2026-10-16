"""Verify the real shared-match evidence and publish only numerical results."""
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0,str(ROOT))
from summarize_attempt import packet
from server.combat_gateway.mapper import MapperAssets


def stamp(row):
    return datetime.fromisoformat(row['timestamp_utc']).timestamp()*1000


def runtime(path):
    text = path.read_text(errors='replace')
    rows = []
    for line in text.splitlines():
        if 'PHASE7B_JSON ' in line:
            rows.append(json.loads(line.split('PHASE7B_JSON ',1)[1]))
    return text,rows


if __name__ == '__main__':
    run = OUT/'private'/'paired-08'
    events,states,sessions,clients = [],[],[],[]
    for index in range(2):
        folder = run/('client%d'%index)
        events.append([json.loads(l) for l in (folder/'events.jsonl').read_text().splitlines()])
        states.append(json.loads((folder/'gameplay.json').read_text()))
        sessions.append(json.loads((folder/'combat_session.json').read_text()))
        clients.append(runtime(folder/'final-runtime.txt'))
    assert len({s['aid'] for s in sessions}) == len({s['role_guid'] for s in sessions}) == 2
    assert len({s['entity_id_hex'] for s in sessions}) == 2
    assert len({s['map_guid'] for s in sessions}) == 1
    grid = MapperAssets(OUT/'private/maps').grid(1,0)
    result = []
    disconnect = next(r for r in events[1] if r['event']=='combat_disconnected')
    for index,(rows,state,(text,observed)) in enumerate(zip(events,states,clients)):
        sends = [r for r in rows if r['event']=='combat_response']
        positions = [(r,packet(r)[0][0]) for r in sends if r['method']=='NotifyPosToAllList']
        by_unit = {guid:[(r,p) for r,p in positions if p[0]==guid] for guid in (11,12)}
        assert all(by_unit.values())
        assert all(all(b[1][3]>a[1][3] for a,b in zip(values,values[1:]))
                   for guid,values in by_unit.items())
        own_end = next(r for r in rows if r['event']=='combat_disconnected')
        samples = [r for r in observed if r['event']=='gameplay_sample' and r['tick']<=stamp(own_end)]
        entered = Counter(r['opcode'] for r in observed if r['event']=='bootstrap_notify_enter')
        completed = Counter(r['opcode'] for r in observed if r['event']=='bootstrap_notify_completed')
        assert entered == completed and 'Traceback (most recent call last)' not in text
        assert all({u['guid'] for u in s['human_units']}=={11,12} for s in samples)
        assert all(all(u['model'] for u in s['human_units']) for s in samples)
        assert not any(r['event']=='combat_protocol_or_transport_error' for r in rows)
        errors = {}
        for guid,other in ((11,states[0]),(12,states[1])):
            if index==1 and guid==11:
                continue
            unit = next(u for u in samples[-1]['human_units'] if u['guid']==guid)
            movement = other['movement']
            errors[guid] = math.hypot(unit['x']-movement['x'],unit['z']-movement['z'])
        progress = [r for r in rows if r['event']=='gameplay_frame_progress'
                    and r.get('movement',{}).get('layer')==0]
        assert all(grid.clear(r['movement']['x'],r['movement']['z']) for r in progress)
        age = [r['tick']-r['last_back_pong'] for r in samples if r.get('last_back_pong')]
        result.append(dict(client=index,aid=sessions[index]['aid'],role_guid=sessions[index]['role_guid'],
            owned_unit=state['movement']['unit_guid'],owned_actor=state['movement']['actor_guid'],
            selected_hero=1001 if index==0 else 1002,
            total_tick=state['total_tick'],dropped_frames=state['dropped_frames'],
            genuine_owned_inputs=state['movement']['input_count'],
            server_final=[state['movement']['x'],state['movement']['z']],
            snapshots_received_by_unit={g:len(v) for g,v in by_unit.items()},
            sent=Counter(r['method'] for r in sends),
            timestamp_order_strict_per_unit=True,root_progress_points=len(progress),
            all_root_progress_points_walkable=True,both_human_models_present=True,
            client_final_reconciliation_error=errors,
            reconciliation_comparison_valid_for_units=[11,12] if index==0 else [12],
            comparison_limit='Second client was stopped before the survivor moved again' if index==1 else None,
            gameplay_samples=len(samples),all_entered_receivers_completed=True,runtime_tracebacks=0,
            pong_age_ms=dict(median=statistics.median(age),p95=sorted(age)[int((len(age)-1)*.95)],maximum=max(age)),
            event_sha256=hashlib.sha256((run/('client%d'%index)/'events.jsonl').read_bytes()).hexdigest(),
            runtime_sha256=hashlib.sha256((run/('client%d'%index)/'final-runtime.txt').read_bytes()).hexdigest()))
    after = [r for r in events[0] if stamp(r)>stamp(disconnect)]
    after_sends = [r for r in after if r['event']=='combat_response']
    assert any(r.get('method')=='NotifyPosToAllList' and packet(r)[0][0][0]==11 for r in after_sends)
    assert any(r.get('method')=='NotifyTickTimeSync' for r in after_sends)
    assert any(r.get('method')=='NotifyPong' for r in after_sends)
    end = next(r for r in events[0] if r['event']=='combat_disconnected')
    value = dict(attempt='paired-08',status='PASSED',real_clients=2,independent_backend_players=True,
        shared_map_guid=sessions[0]['map_guid'],human_actors=2,ephemeral_ai=8,
        transport='ordered compressed TCP',clients=result,
        peer_disconnect_isolated=True,survivor_after_peer_disconnect_ms=stamp(end)-stamp(disconnect),
        survivor_responded_after_disconnect=Counter(r['method'] for r in after_sends),
        cross_unit_rejection='focused gateway/movement tests; no forged live packet',
        fog_or_competitive_aoi_parity=False,transient_sql_writes=False)
    (OUT/'paired-08.json').write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(value))
