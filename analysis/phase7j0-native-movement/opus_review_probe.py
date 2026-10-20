"""Independent Opus review probes of the 7J-0 mover lifecycle; read-only against production.

Writes ``opus-review-probe-<label>.json`` and refuses to overwrite. Uses the same staged
fixture as ``replay_movement.py``; it never touches the device, database or pinned files.
"""
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
sys.path.insert(0, str(PHASE))
from replay_movement import fixture
from server.combat_gateway.tests.test_selection_accept import unpack

PATH = [{'x': -442., 'z': -340.}, {'x': -472., 'z': -340.}, {'x': -472., 'z': -370.}]


def kinds(rows, faction):
    return [r[1] for r in rows.get(faction, [])]


def probe():
    res = {}
    # A normal match never creates a mover, grant or opcode 6 by itself.
    combat, target, runtime = fixture()
    for i in range(1, 60):
        runtime.advance_to(i * 67)
    names = [n for n, _ in runtime.drain(0, 1, 11)[1] + runtime.drain(0, 2, None)[1]]
    res['no_automatic_start'] = (not combat.ai_movement.movers and 'NotifyAIMovement' not in names
                                 and 'NotifyUnitSight' not in names)
    combat.close()

    combat, target, runtime = fixture()
    move = combat.ai_movement
    res['grant_refusals'] = [move.grant_visibility(target.guid, g) for g in (True, None, target.guid, 999)]
    res['grant_same_faction_or_ai'] = sorted({move.grant_visibility(target.guid, g)
                                              for g, h in combat.heroes.items()
                                              if h.faction == target.faction or not h.human})
    res['duplicate_grant_single_143'] = (move.grant_visibility(target.guid, 11), move.grant_visibility(target.guid, 11),
                                         sum(n == 'NotifyUnitSight' for n, _ in combat.events))
    move.move_path(target.guid, PATH)
    rows = dict(move.step(66))
    res['entry_then_walk'] = [kinds(rows, f) for f in (1, 2)]
    for _ in range(5):
        move.step(67)
    replaced = move.move_path(target.guid, [{'x': -442., 'z': -300.}])
    rows = dict(move.step(66))
    res['replacement'] = dict(accepted=replaced, kinds=[kinds(rows, f) for f in (1, 2)], segment=rows[1][0][4:8])
    move.stop(target.guid)
    first = dict(move.step(67))
    move.stop(target.guid)
    res['stop_then_idle_stop'] = dict(first=[kinds(first, f) for f in (1, 2)], second=move.step(66))
    move.move_path(target.guid, PATH)
    move.step(66)
    count = len(runtime.journal)
    combat.schedule_damage('death', 66, combat.context(11), target, 1226)
    for _ in range(5):
        runtime.advance_to(runtime.total_tick + 67)
    res['death_mid_walk'] = dict(dead=target.is_dead, mover_left=target.guid in move.movers,
        later_opcode6=sum(n == 'NotifyAIMovement' for _, _, n, _ in runtime.journal[count:]),
        commands_after=[move.move_path(target.guid, PATH), move.stop(target.guid),
                        move.grant_visibility(target.guid, 11)])
    combat.close()

    a, ta, ra = fixture()
    b, tb, rb = fixture()
    a.ai_movement.grant_visibility(ta.guid, 11)
    a.ai_movement.move_path(ta.guid, PATH)
    for i in range(1, 10):
        ra.advance_to(i * 67)
        rb.advance_to(i * 67)
    cursor, early = ra.drain(0, 1, 11)
    res['match_isolation'] = dict(a=sum(n == 'NotifyAIMovement' for n, _ in early),
                                  b=sum(n == 'NotifyAIMovement' for n, _ in rb.drain(0, 1, 11)[1]),
                                  b_movers=len(b.ai_movement.movers))
    for i in range(10, 80):
        ra.advance_to(i * 67)
    _, late = ra.drain(cursor, 1, 11)
    full = ra.drain(0, 1, 11)[1]
    res['session_cursor'] = dict(split_equals_full=early + late == full,
        last_kind_per_packet=[unpack(f)[0][-1][1] for n, f in full if n == 'NotifyAIMovement'])
    ra.close()
    res['teardown_movers'] = len(a.ai_movement.movers)
    a.close()
    b.close()
    res['passed'] = (res['no_automatic_start'] and not any(res['grant_refusals'])
        and res['grant_same_faction_or_ai'] == [False] and res['duplicate_grant_single_143'] == (True, True, 1)
        and res['entry_then_walk'] == [[4, 1], [1]] and res['replacement']['accepted']
        and res['replacement']['kinds'] == [[1], [1]] and res['stop_then_idle_stop']['second'] == []
        and res['death_mid_walk']['dead'] and not res['death_mid_walk']['mover_left']
        and res['death_mid_walk']['later_opcode6'] == 0 and not any(res['death_mid_walk']['commands_after'])
        and res['match_isolation'] == dict(a=1, b=0, b_movers=0)
        and res['session_cursor']['split_equals_full']
        and res['session_cursor']['last_kind_per_packet'] == [1, 1, 1, 2] and res['teardown_movers'] == 0)
    return res


if __name__ == '__main__':
    result = probe()
    if len(sys.argv) == 2:
        path = PHASE / ('opus-review-probe-' + sys.argv[1] + '.json')
        assert not path.exists(), 'fresh label required'
        path.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)
