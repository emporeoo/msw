"""Probe: combat-hero layers seen by lifecycle/combat in a paired match, old vs new."""
import sys
sys.path.insert(0, sys.argv[1])
from unittest.mock import patch
from server.combat_gateway.tests.test_peer_layers import playing_pair
shared, gateways = playing_pair()
out = []
for deadline in (1000, 1066, 7000, 7066):
    for g in gateways:
        s = g.sessions.current
        s.gameplay.update(s, g.hall, deadline)
    out.append((deadline, {guid: h.layer for guid, h in sorted(shared.combat.heroes.items())},
                {guid: h.human for guid, h in sorted(shared.combat.heroes.items())} if deadline == 1000 else None))
for row in out: print(row)
