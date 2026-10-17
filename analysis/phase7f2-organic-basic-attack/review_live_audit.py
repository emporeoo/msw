"""Independent read-only review audit of attempt-4 raw evidence; writes only review_live_audit.json."""
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
import msgpack
from server.dev_gateway.protocol import decode


def notify(raw):
    return msgpack.unpackb(decode(raw[6:], 'NotifyMessage')['message'], raw=False, strict_map_key=False)


def main():
    folder = OUT / 'private/attempt4'
    events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    inbound, outbound = [], []
    for event in events:
        if event['event'] == 'combat_frame' and event['method_index'] == 7:
            inbound.append((event['elapsed_ms'], notify(bytes.fromhex(event['frame_hex']))))
        elif event['event'] == 'combat_response' and event['gate_index'] == 8:
            outbound.append((event['elapsed_ms'], notify(bytes.fromhex(event['plain_frame_hex']))))
    opcodes = sorted({p[-1] for _, p in inbound})
    attacks = [(t, p) for t, p in inbound if p[-1] == 489 and p[1] == 3]
    stops = [(t, p) for t, p in inbound if p[-1] == 297]
    downs = [t for t, p in inbound if p[-1] == 489 and p[1] == 1]
    ups = [t for t, p in inbound if p[-1] == 489 and p[1] == 2]
    stop_t = stops[0][0]
    downs_before_stop = [t for t in downs if attacks[0][0] < t <= stop_t]
    ups_before_stop = [t for t in ups if attacks[0][0] < t <= stop_t]
    state = json.loads(next(folder.glob('attack-state-0-*.json')).read_text())['state']
    results = state['attacks']['results']
    starts = [r for r in results if r['event'] == 'start']
    hits = [r for r in results if r['event'] == 'hit']
    commands = [r for r in results if r['event'] == 'command']
    rejected = [r for r in results if r['event'] == 'repeat_rejected' or (r['event'] == 'hit' and not r.get('applied'))]
    wire = [p for _, p in outbound]
    damage_codes = [(p[-1], p[0][0][3] if p[-1] == 252 else p[3]) for p in wire if p[-1] in (252, 253)]
    record = dict(
        inbound_gate7_opcodes=opcodes,
        attack_489_count=len(attacks),
        attack_489_values=[repr(p) for _, p in attacks],
        attack_489_elapsed_ms=[t for t, _ in attacks],
        stop_297_count=len(stops), stop_297_elapsed_ms=[t for t, _ in stops],
        rocker_down_between_first_attack_and_297=len(downs_before_stop),
        first_rocker_down_before_297_ms=downs_before_stop[0] if downs_before_stop else None,
        rocker_up_between_first_attack_and_297=len(ups_before_stop),
        inbound_516=sum(p[-1] == 516 for _, p in inbound),
        command_results=[(r['tick'], r['result']) for r in commands],
        start_ticks=[r['tick'] for r in starts], start_indexes=[r['index'] for r in starts],
        start_targets=sorted({r['target'] for r in starts}),
        hit_frame_ticks=[r['frame_tick'] for r in hits],
        hit_anim_crossings=[(r['previous_anim_time'], r['anim_time']) for r in hits],
        hit_damage_types=[r['damage_type'] for r in hits], hit_reductions=[r['reduction'] for r in hits],
        hit_cast_guids_match_starts=[r['cast_guid'] for r in hits] == [r['cast_guid'] for r in starts],
        rejected_or_unapplied=rejected,
        wire_damage_type_codes=damage_codes,
        wire_type7_damage=sum(code == 7 for _, code in damage_codes),
        wire_238=sum(p[-1] == 238 for p in wire),
        deaths=len(state['deaths']), death_drain_blocked=state.get('death_drain_blocked'),
        pending_deaths=state.get('pending_deaths'), scheduled_results=state['results'],
        gap_before_resume_start=(starts[4]['tick'] - starts[3]['tick']) if len(starts) > 4 else None,
    )
    (OUT / 'review_live_audit.json').write_text(json.dumps(record, indent=2, default=str) + '\n')
    print(json.dumps(record, indent=2, default=str))


if __name__ == '__main__':
    main()
