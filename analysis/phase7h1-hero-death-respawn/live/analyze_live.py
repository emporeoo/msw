"""Phase 7H-1 live verification: original-client receiver evidence against the server record.

Reads the private client runtime log (receiver observer, bound to the session epoch) and the
private server proof state, and writes the nonsecret ``live/live_verified-<label>.json``.
Expected values come from ``hero_death_data.json`` at the victim's level at death, not from
the production helpers. Fails closed on any missing or extra step, observer error,
traceback or client-side kill-banner warning.

Usage: analyze_live.py LABEL RUN_DIR RUNTIME_LOG
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

LIVE = Path(__file__).resolve().parent
PHASE = LIVE.parent
SEQUENCE = [253, 258, 461, 248, 251, 249, 247]
VICTIM, ATTACKER = 16, 11


def main(label, run, log_path):
    assert re.fullmatch('[a-z0-9-]+', label)
    target = LIVE / ('live_verified-' + label + '.json')
    assert not target.exists(), 'fresh label required'
    data = json.loads((PHASE / 'hero_death_data.json').read_text())
    epoch = (PHASE / 'private/client0/epoch.txt').read_text().strip()
    text = log_path.read_text(encoding='utf-8', errors='replace')
    assert text.count('PHASE7H1_EPOCH ' + epoch) == 1, 'session epoch missing or repeated'
    lines = text.split('PHASE7H1_EPOCH ' + epoch, 1)[1].splitlines()
    enters = sum('PHASE7H1_RECV_ENTER ' in line for line in lines)
    done = [json.loads(line.split('PHASE7H1_RECV_DONE ', 1)[1]) for line in lines
            if 'PHASE7H1_RECV_DONE ' in line]
    errors = dict(observer_errors=sum('PHASE7H1_OBSERVER_ERROR' in line for line in lines),
                  tracebacks=sum('Traceback' in line for line in lines),
                  kill_banner_warnings=sum('UIKillHeroEvent failed' in line for line in lines))
    steps = [row for row in done if row['opcode'] in SEQUENCE]
    rows = {row['opcode']: row for row in steps}
    final = json.loads((run / 'hero-final.json').read_text())
    death = final['state']['deaths'][0]
    level = death['level']
    expected_exp = int(data['respawn']['rows'][str(level)]['kill_exp']
                       * data['level_diff'][str(0)])
    expected_reborn = data['respawn']['rows'][str(level)]['reborn_ms']
    kill_event = data['constants']['kill_event']
    expected_events = [kill_event['FIRST_BLOOD'], kill_event['SINGLE_KILL'],
                       kill_event['FACTION_FIRST_BLOOD']]
    banner = rows[461]['args'][3]
    reborn = rows[247]['args']
    checks = dict(
        receiver_entries_equal_completions=enters == len(done),
        sequence_exact=[row['opcode'] for row in steps] == SEQUENCE,
        no_client_errors=not any(errors.values()),
        damage_lethal=rows[253]['args'][2] == 0 and rows[253]['victim']['health'] == 0,
        kill_exp=rows[258]['main']['exp'] - rows[253]['main']['exp'] == expected_exp == death['exp'],
        banner_events=banner['event'] == expected_events == death['events'],
        banner_kda=banner[str(ATTACKER)] == [1, 0, 0] and banner[str(VICTIM)] == [0, 1, 0],
        gold_plus_260=rows[248]['main']['gold'] - rows[461]['main']['gold'] == 260 == death['gold'],
        victim_dead_after_248=rows[248]['victim']['is_dead'] is True,
        countdown=rows[251]['args'][1] == expected_reborn == death['reborn_ms'],
        client_countdown_started=rows[251]['victim']['reborn_line_time']
            == rows[251]['tick'] + expected_reborn,
        delete_next_frame=rows[249]['tick'] > rows[251]['tick'],
        reborn_within_one_phase=0 <= (rows[251]['tick'] + expected_reborn) - rows[247]['tick'] <= 566,
        reborn_at_well=(reborn[1], round(reborn[2], 2)) == (501.0, 500.01),
        reborn_alive_full_health=(rows[247]['victim']['is_dead'] is False
                                  and rows[247]['victim']['health'] == reborn[6]
                                  and abs(reborn[6] - final['victim']['max_health']) < 0.01),
        server_final_alive_at_well=(final['victim']['is_dead'] is False
                                    and (final['victim']['x'], final['victim']['z']) == (501.0, 500.01)
                                    and not final['state']['reborn']),
        collision_masks_unchanged=final['masks_unchanged'] is True)
    fire = json.loads((run / 'fire.json').read_text())
    record = dict(label=label, timestamp_utc=datetime.now(timezone.utc).isoformat(),
        passed=all(checks.values()), checks=checks, client_errors=errors,
        receiver=dict(entries=enters, completions=len(done)),
        sequence=[dict(opcode=row['opcode'], client_tick=row['tick']) for row in steps],
        server=dict(death_tick=death['tick'], victim_level=level, gold=death['gold'],
                    exp=death['exp'], reborn_ms=death['reborn_ms'], events=death['events'],
                    bounty_row=death['bounty_row'], first_blood=death['first_blood']),
        fire=dict(reason=fire['reason'], distance=fire['distance'], tick=fire['tick']),
        visual=dict(kill_banner_on_screen='see dead.png (First K.O.)',
                    countdown_on_screen='dead/dead-late/reborn.png HUD 9/5/0',
                    victim_model_on_screen=False,
                    note='The victim stood ~237 units beyond the camera; the kill banner, score, '
                         'kill counter and enemy respawn countdown are visible, the victim model '
                         'and its death/reborn animation are not.'),
        controlled_instrumentation=True, organic_attack=False, persisted=False)
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(passed=record['passed'], checks=checks, errors=errors), indent=1))
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    raise SystemExit(main(sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()))
