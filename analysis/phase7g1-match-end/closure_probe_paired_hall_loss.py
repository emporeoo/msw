"""7G-1 R1 CLOSURE PROBE: reruns the independent review's failing scenario after the repair.

The original failing record (review_probe_paired_hall_loss.json) is preserved unchanged.

Probes paired match end after one peer's whole hall loop has ended (combat retired and
PairedMatch.disconnect_hall called, as dev_gateway.server's finally block does), then
the surviving peer's faction surrenders. Writes closure_probe_paired_hall_loss.json.
"""
from pathlib import Path
import json
import sys
import traceback
from unittest.mock import patch

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1]))

from server.combat_gateway.tests.test_phase7g1_paired_end import paired_gameplay, drain
from server.combat_gateway.tests.test_phase7f2_attack import request


def clock(ms):
    return patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=ms * 1000000)


def main():
    shared, gateways, queues, sent = paired_gameplay()
    for gateway in gateways:
        with clock(428000):
            gateway.update_gameplay()
    # Peer 0's app exits: combat disconnect, then its hall loop's finally block.
    gateways[0].disconnect('client_closed')
    shared.disconnect_hall(gateways[0].hall)
    queues[0].clear()  # that hall thread no longer drains its inbox
    session = gateways[1].sessions.current
    end = session.gameplay.match_end
    session.gameplay.receive(request(12, 1, 511), session, gateways[1].hall)
    record = dict(helper='closure_probe_paired_hall_loss.py', tier='R1 closure probe, synthetic paired harness',
                  failing_baseline='review_probe_paired_hall_loss.json')
    try:
        with clock(434000):
            gateways[1].update_gameplay()
        record['game_over_report'] = 'no exception'
    except Exception as error:
        record['game_over_report'] = 'raised %s: %s' % (type(error).__name__, error)
        record['caught_by_gateway_poll'] = isinstance(error, (ValueError, OSError))
        record['traceback_tail'] = traceback.format_exc().strip().splitlines()[-3:]
    drain([queues[1]])
    record.update(is_gameover=end.is_gameover, hall_reported=end.hall_reported,
                  survivor_hall_state=gateways[1].hall.match_results.state,
                  survivor_ending_set=gateways[1].ending is end)
    try:
        with clock(437000):
            gateways[1].update_gameplay()
        drain([queues[1]])
        record['shutdown_step'] = 'no exception'
    except Exception as error:
        record['shutdown_step'] = 'raised %s: %s' % (type(error).__name__, error)
    record.update(shutdown_count=end.shutdown_count, match_end_closed=end.closed,
                  shutdown_peers=sorted(e.hex() for e in shared.shutdown_peers),
                  shared_combat_released=shared.combat is None,
                  survivor_hall_state_after=gateways[1].hall.match_results.state,
                  survivor_session_closed=gateways[1].sessions.current is None,
                  departed_removed=gateways[0].hall.player_entity_id not in shared.gateways,
                  retired_empty=not shared.retired_gateways)
    (OUT / 'closure_probe_paired_hall_loss.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
