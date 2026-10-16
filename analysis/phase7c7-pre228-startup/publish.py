"""Derive publishable Phase 7C-7 evidence from private captures (no device/secret values)."""
import json
from pathlib import Path
import re
import sys

import msgpack

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.framing import Frame  # noqa: E402
from server.dev_gateway.protocol import decode  # noqa: E402
from server.combat_gateway.pregame import DATA, POST_MAP_INIT_STEPS, start_game_go_frame  # noqa: E402

RUN = OUT / 'private/pregame-02'


def jsonable(value):
    if isinstance(value, msgpack.ExtType):
        return {'extension': value.code, 'value': value.data.decode('ascii', 'replace')}
    if isinstance(value, bytes):
        return value.decode('ascii', 'replace')
    if isinstance(value, list):
        return [jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    return value


def notify(hex_frame):
    frame = Frame(8, bytes.fromhex(hex_frame)[6:])
    return msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'], raw=False, strict_map_key=False)


def runtime_records(path):
    lines = path.read_text(errors='replace').splitlines()
    start = max(i for i, line in enumerate(lines) if 'combat_observer_installed' in line)
    records = [json.loads(m.group(1)) for line in lines[start:]
               if (m := re.search(r'PHASE7B_JSON (\{.*\})', line))]
    return records, sum('Traceback' in line for line in lines[start:])


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


if __name__ == '__main__':
    capture = json.loads((RUN / 'combat_capture.json').read_text())['records']
    i409 = next(i for i, r in enumerate(capture) if r.get('method') == 'NotifyInitMapVisual')
    order = []
    for r in capture[i409:]:
        if r['event'] == 'combat_response':
            values = notify(r['plain_frame_hex'])
            order.append(dict(timestamp_utc=r['timestamp_utc'], direction='S->C', gate=8, method=r['method'],
                              opcode=values[-1], parameters=jsonable(values[:-1]), plain_frame_hex=r['plain_frame_hex']))
        elif r['event'] == 'pregame_request_applied':
            order.append(dict(timestamp_utc=r['timestamp_utc'], direction='C->S', gate=r['gate_index'],
                              method=r['method'], opcode=r.get('opcode'), parameters=r['parameters'],
                              applied_in_memory=True, reply=None))
        elif r['event'] in ('pregame_boundary_reached', 'combat_boundary_packet_ignored', 'combat_disconnected'):
            order.append(dict(timestamp_utc=r['timestamp_utc'], event=r['event'],
                              **{k: r[k] for k in ('method_index', 'reason', 'missing_prerequisites') if k in r}))
    before = sum(1 for r in capture[:i409] if r['event'] == 'combat_response' and r['gate_index'] == 8
                 and r['method'] not in ('NotifyInitCombatGame',))
    startup_ops = [notify(r['plain_frame_hex'])[-1] for r in capture
                   if r['event'] == 'combat_response' and r['gate_index'] == 8]
    first = startup_ops.index(235)
    write('message_order.json', dict(run='pregame-02', classification='CONFIRMED live',
        startup_opcode_counts={str(op): startup_ops[first:].count(op) for op in sorted(set(startup_ops[first:]))},
        startup_packets_total=len(startup_ops[first:]), opcode_228_sent=228 in startup_ops,
        opcode_235_count=startup_ops.count(235), post_409=order))
    records, tracebacks = runtime_records(RUN / 'final-runtime.txt')
    i_rt = next(i for i, r in enumerate(records) if r['event'] == 'bootstrap_notify_completed' and r['opcode'] == 409)
    states = [r for r in records if r['event'] == 'pregame_notify_state']
    loading = [r for r in records[i_rt:] if r['event'] == 'loading_sample']
    final = states[-1]
    live = dict(classification='CONFIRMED live pregame-02', tracebacks_after_observer=tracebacks,
        receiver_enter=sum(r['event'] == 'bootstrap_notify_enter' for r in records),
        receiver_completed=sum(r['event'] == 'bootstrap_notify_completed' for r in records),
        post_409_completed=[r['opcode'] for r in records[i_rt:] if r['event'] == 'bootstrap_notify_completed'],
        start_game_go_received=any(r['event'] == 'start_game_go_received' for r in records),
        observer_errors=[r for r in records if r['event'] == 'observer_error'],
        client_map_component_iteration=final['map_component_iteration'],
        predicted_client_iteration=['spawn', 'building_boom', 'res_occupy', 'monster'],
        per_packet_state=[{k: v for k, v in s.items() if k not in ('helper_units', 'tick')} for s in states],
        final_state=dict(client_step=final['client_step'], game_status=final['game_status'],
            combat_ui=final['combat_ui'], unit_count=final['unit_count'], building_dict=final['building_count'],
            hero_count=final['hero_count'], boss_head_events=final['boss_head_events'],
            big_boss_spawn_time=final['big_boss_spawn_time'], small_boss_spawn_time=final['small_boss_spawn_time'],
            ori_boss_spawn_time=final['ori_boss_spawn_time'], total_tick=final['total_tick'],
            sync_server_tick=final['sync_server_tick'], helper_units=final['helper_units']),
        waiting_samples_after_409=len(loading),
        waiting_span_ms=(loading[-1]['tick'] - loading[0]['tick']) if loading else 0,
        last_waiting_sample={k: v for k, v in loading[-1].items() if k != 'tick'} if loading else None,
        visual_ui='original VS loading screen, all ten cards, 100% (stable-20s.png private)')
    write('pre228_live.json', live)
    boundary = json.loads((RUN / 'pregame_boundary.json').read_text())
    write('post409_notifications.json', dict(source='MapSystem.MapInit components (CPython2.7 dict order) then StartServerGame subsystems',
        steps=[dict(step=s, kind=k, opcodes=list(p), deferred=d) for s, k, p, d in POST_MAP_INIT_STEPS],
        packets=[o for o in order if o.get('direction') == 'S->C'], boundary=boundary))
    write('helper_units.json', dict(classification='CONFIRMED source; live accepted', units=[dict(h, guid=63 + i,
        guid_policy='isolated deterministic after buildings21..62 (INFERRED)', wire_x=999.0, wire_z=999.0, wire_yaw=1.0,
        template=DATA['unit_templates'][str(h['unit_id'])]) for i, h in enumerate(DATA['helper_units'])],
        spell_208001=dict(learned_by='4086 and 4099 slot spl1', module='gcore/spells/boom_tower.py', has_SpellLearn=False,
                          client_packet=None, cast_only_on='OnUnitBeforeDies boom threshold (gameplay)'),
        deferred=['NotifyAddImmune102 per unit', 'boom kill subscription', 'God atk1 205100 learn', 'periodic behavior: none started'],
        live_runtime=final['helper_units']))
    write('start_game_go_228.json', dict(name='NotifyStartGameGo', opcode=228, direction='S->C', gate=8,
        wrapper='IGateClient.notify_message NotifyMessage.message', messagepack=[228], arguments=[],
        plain_frame_hex=start_game_go_frame().encode().hex(),
        sender="CombatSystem.StartServerGame: core_env.notify_mgr.NotifyAll('NotifyStartGameGo') after HeroInteractSystemStart",
        receiver='gcore/notifys/game_notify.py NotifyStartGameGo.RunNotify(rebuid=False)',
        receiver_effects=['load_visual.OnGameStart -> LoadingPostProcess, stop CheckLoading, gui.FinishLoading (closes VS UI)',
            'client_step WAITING5 -> PLAYING6', 'combat_game.status LOADING3 -> PLAYING4', 'head_light, StartBattleSound',
            'combat_ui.NotifyUIGameStartGo, ShowSoftGuidePanel, CorrectPanelState(False)',
            'map_visual.MapStartGameVisual -> Play_StartGameVisual (res_occupy returns: not yule)',
            'MusicInit if NEW_BATTLE_MUSIC; ON_COMBAT_BEGIN; GameStartRecord', 'PostNotify starts DC network tool'],
        server_prerequisites=['server PLAYING4 with ticks reset to 0', 'initial 235', 'ten 222', 'ten hero 245 + human 246',
            '42 building 245 + 350', '100 grass 325', '409', 'post-409 components', 'quanshui/faction-spell/rules/sound/dynamic/MVP/interaction'],
        unmet_prerequisites_at_live_boundary=boundary['missing_prerequisites'],
        activates_recurring_loop=('not by itself: server StartServerGame returns, then the next PLAYING CoreGameUpdateFrame '
                                  'advances ticks and emits recurring 235 every 1000 ms'),
        immediately_after=['388 NotifyStartCombatVX [unit guids..., 388] (PreNotify adds buffs 100043/100045/100044)',
                           'SendGameLoaded(map_guid); is_game_start_go=True', 'StartActivityServerGame'],
        sent_in_phase_7c7=False))
    print('published', len(order), 'post-409 records; live tracebacks', tracebacks)
