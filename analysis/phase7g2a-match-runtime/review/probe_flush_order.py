"""Probe: two concurrent flushers to ONE destination, first blocked mid-batch."""
import sys
sys.path.insert(0, sys.argv[1])
from threading import Event, Thread
from unittest.mock import patch
from server.combat_gateway.tests.test_phase7g1_paired_end import paired_gameplay
from server.combat_gateway.hero_select import notify_frame
with patch('time.time_ns', return_value=1700000000000000000), patch('time.time', return_value=1700000000):
    shared, gateways, queues, _ = paired_gameplay()
first, second = gateways
wire, entered, release = [], Event(), Event()
def send(name, frame):
    tag = frame.encode().hex()[-12:]
    if not entered.is_set():
        entered.set(); release.wait(3)   # first frame blocks (slow socket)
    wire.append(order[tag])
second.send_local = send
order = {}
def push(i):
    f = notify_frame([[11, i, [0, 0, 1], i, 0]], 12); order[f.encode().hex()[-12:]] = i
    shared.sent(first, 'NotifyPosToAllList', f)
push(0); push(1)
t1 = Thread(target=shared.flush, args=(second,)); t1.start(); entered.wait(3)
push(2)
t2 = Thread(target=shared.flush, args=(second,)); t2.start(); t2.join(1)
release.set(); t1.join(); t2.join()
print('delivered order', wire, 'queue left', len(shared.pending[second.hall.player_entity_id]))
