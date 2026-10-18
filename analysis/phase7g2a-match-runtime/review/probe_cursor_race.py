"""Probe F1: peer A's thread advances through OVER+shutdown while B is between its
cursor mirror and its drain; B's shutdown callback must not resend drained frames."""
import sys
sys.path.insert(0, sys.argv[1])
from collections import Counter
from threading import Thread
from server.combat_gateway.tests.test_phase7g2a_runtime import paired, runtime_of, clock
from server.combat_gateway.tests.test_phase7g1_paired_end import drain
from server.combat_gateway.tests.test_phase7f2_attack import request

shared, gateways, queues, logs = paired()
first, second = gateways
for g in gateways:
    with clock(428000):
        g.update_gameplay()
s1, s2 = first.sessions.current, second.sessions.current
s1.gameplay.receive(request(11, 1, 511), s1, first.hall)
s2.gameplay.receive(request(12, True, 512), s2, second.hall)
runtime = runtime_of(first)
real, peer = runtime.drain, []
def racing(cursor, faction=None, unit_guid=None):
    if not peer and unit_guid == 12:
        peer.append(Thread(target=s1.gameplay.update, args=(s1, first.hall, 440000)))
        peer[0].start()
        peer[0].join(.5)    # unblocked: completes in the gap; repaired: waits on the match lock
    return real(cursor, faction, unit_guid)
runtime.drain = racing
before = len(logs[1])
with clock(428000):          # B: stale timestamp -> no-op advance, mirror, (race), drain
    second.update_gameplay()
peer[0].join(5)
with clock(440000):          # A's owner loop then reports OVER and posts the shutdown
    first.update_gameplay()
drain(queues)
names = Counter(n for n, _, _ in logs[1][before:]
                if n in ('NotifySomeoneSurrender', 'NotifyTeamSurrender', 'NotifyGameOver'))
print('B match-end frames delivered:', dict(names), ' expected exactly once each: 236 x2, 237 x1, 230 x1')
