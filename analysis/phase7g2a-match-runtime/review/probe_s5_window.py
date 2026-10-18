"""Probe: peer B's socket closes after A reports OVER but before B's inbox runs."""
import sys
sys.path.insert(0, sys.argv[1])
from unittest.mock import patch
from server.combat_gateway.tests.test_phase7g1_paired_end import drain, paired_gameplay
from server.combat_gateway.tests.test_phase7f2_attack import request
def clock(ms): return patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=ms * 1000000)
with patch('time.time_ns', return_value=1700000000000000000), patch('time.time', return_value=1700000000):
    shared, gateways, queues, _ = paired_gameplay()
for g in gateways: g.send_local = lambda *a: None; g.stop_at = float('inf')
first, second = gateways
for g in gateways:
    with clock(428000): g.update_gameplay()
s1, s2 = first.sessions.current, second.sessions.current
s1.gameplay.receive(request(11, 1, 511), s1, first.hall)
s2.gameplay.receive(request(12, True, 512), s2, second.hall)
with clock(435000): first.update_gameplay()          # A reaches OVER and reports
end = first.ending
print('B.ending before inbox:', second.ending is end)
with patch('time.monotonic_ns', return_value=435000 * 1000000):
    second.disconnect('client_closed')                 # B socket closes inside the window
print('B retired:', second.hall.player_entity_id in shared.retired_gateways)
drain(queues)
for now in (436000, 438000, 439000):
    for g in gateways:
        with clock(now):
            if g.sessions.current is not None and g.stop_reason == 'gameplay_active':
                g.update_gameplay()
            else:
                g.poll()
    drain(queues)
print('shutdown_count', end.shutdown_count, 'end.closed', end.closed,
      'shared.combat', shared.combat, 'results', first.hall.match_results.state, second.hall.match_results.state,
      'B session', second.sessions.current, 'A session', first.sessions.current is None)
