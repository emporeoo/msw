"""Probe: a lane registered after the 1 s intro transition re-fans computer tiles to ALL."""
import sys
sys.path.insert(0, sys.argv[1])
from collections import Counter
from server.combat_gateway.tests.test_peer_layers import playing_pair
from server.combat_gateway.mapper import IntroLayers
shared, gateways = playing_pair()
first, second = gateways
s1, s2 = first.sessions.current, second.sessions.current
runtime = s1.gameplay.runtime
lane = runtime.lanes[12]
runtime.unregister_lane(12)                      # B not yet registered
s1.gameplay.update(s1, first.hall, 2000)         # A drives through the 1 s transition alone
runtime.register_lane(lane.movement, lane.faction, intro_layers=IntroLayers(),
                      fountain=lane.fountain, wall_origin=lane.wall_origin, assets=lane.assets)
a = s1.gameplay.update(s1, first.hall, 2066)
b = s2.gameplay.update(s2, second.hall, 2066)
tiles = lambda frames: Counter(n for n, _ in frames if n == 'NotifySetParentTile')
print('A extra tiles at 2066:', tiles(a), ' B tiles on first drain:', tiles(b), ' B 235s:', sum(n == 'NotifyTickTimeSync' for n, _ in b))
