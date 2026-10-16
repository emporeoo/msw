import json
import math
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from server.combat_gateway.collision import MapGrid, StaticMapper
from server.combat_gateway.gameplay_start import GameplayStart
from server.combat_gateway.mapper import DATA, IntroLayers, MapperAssets
from server.combat_gateway.tests.test_pregame import pregame_session
from server.combat_gateway.tests.test_selection_accept import unpack


def grid(wall=False):
    cells = bytearray(30*30)
    for z in range(30):
        for x in range(30):
            if min(x,z)<2 or max(x,z)>=28 or wall and x==16:
                cells[z*30+x] = 128
    return MapGrid(0,0,4,30,30,bytes(cells))


class CollisionTests(unittest.TestCase):
    def test_arm64_provenance_excludes_the_open_arm32_program(self):
        root = Path(__file__).resolve().parents[3]
        target = json.loads((root/'analysis/phase7c9-collision-replication/arm64_mapper_target.json').read_text())
        self.assertEqual(target['source_sha256'], DATA['native_sha256'])
        self.assertEqual((target['elf_machine'],target['elf_class']), (183,64))
        self.assertEqual(target['analysis_language'],'AARCH64:LE:64:v8A')
        self.assertTrue(target['arm32_excluded'])
        self.assertTrue(target['ghidra_project_opened_read_only'])
        self.assertEqual({(m['faction'],m['layer']) for m in DATA['masks']}, {(1,0),(1,3),(2,0),(2,3)})

    def test_asset_hash_mismatch_fails_before_simulation(self):
        with TemporaryDirectory() as directory:
            for record in DATA['maps']+DATA['masks']:
                (Path(directory)/record['file']).write_bytes(b'wrong build')
            with self.assertRaisesRegex(ValueError,'provenance'):
                MapperAssets(directory)

    def test_map_header_validation_and_native_border(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/'test.map'
            for raw in (b'',b'bad'*100):
                path.write_bytes(raw)
                with self.assertRaises(ValueError): MapGrid.load(path)
            header = bytearray(96)
            header[:4] = b'VANT'
            struct.pack_into('<8i',header,4,5,0,0,116,116,4,30,30)
            path.write_bytes(header+bytes(900))
            parsed = MapGrid.load(path)
            self.assertFalse(parsed.clear(1,40))
            self.assertTrue(parsed.clear(40,40))
            self.assertFalse(parsed.clear(500,40))
            self.assertEqual(parsed.search_limit,32)

    def test_native_free_space_substeps_use_float32_and_33ms(self):
        mapper = StaticMapper(grid(),40,40,36)
        self.assertEqual(mapper.step(0,66),(42.400001525878906,40.0))
        self.assertEqual(mapper.step(0,67)[0],44.836368560791016)

    def test_hard_obstacle_stops_without_tunneling(self):
        mapper = StaticMapper(grid(True),40,40,36)
        points = []
        for _ in range(60):
            mapper.reset_trace()
            points.append(mapper.step(0,67))
        self.assertTrue(all(mapper.grid.clear(*p) and p[0]<64 for p in points))
        self.assertEqual(points[-10:], [points[-1]]*10)

    def test_oblique_input_follows_a_walkable_edge(self):
        mapper = StaticMapper(grid(True),54,40,36)
        points = []
        for _ in range(15):
            mapper.reset_trace()
            points.append(mapper.step(math.pi/4,67))
        self.assertTrue(all(mapper.grid.clear(*p) and p[0]<64 for p in points))
        self.assertGreater(points[-1][1],points[0][1]+20)

    def test_layer_timer_is_one_shot_and_crossed_deadlines_are_ordered(self):
        intro = IntroLayers()
        self.assertEqual(intro.advance(999),[])
        self.assertEqual(intro.advance(1000),[3])
        self.assertEqual(intro.advance(6999),[])
        self.assertEqual(intro.advance(7000),[0])
        self.assertEqual(intro.advance(10000),[])
        self.assertEqual(IntroLayers().advance(10000),[3,0])

    def test_reparenting_uses_native_ring_order_and_clears_route(self):
        mapper = StaticMapper(grid(True),66,40,36)
        mapper.path = [(80,80)]
        mapper.set_grid(mapper.grid)
        self.assertEqual((mapper.x,mapper.z),(62.,38.))
        self.assertEqual(mapper.path,[])
        self.assertIsNone(mapper.path_angle)

    def test_mapper_setup_intro_notifications_and_teardown_stay_in_memory(self):
        _,_,startup,session,hall = pregame_session()
        session.gameplay = start = GameplayStart()
        start.release(session,hall)
        start.post_start(session,hall)
        start.loaded(session,hall)
        root = MapGrid(-600,-600,4,300,300,bytes(90000))
        well = MapGrid(-600,-600,4,300,300,bytes(90000),layer=3)
        assets = SimpleNamespace(grid=lambda faction,layer: well if layer else root)
        start.start_loop(session,hall,0,movement=True,mapper_assets=assets)
        frames = start.update(session,hall,1000)
        layers = [unpack(f) for n,f in frames if n=='NotifySetParentTile']
        self.assertEqual(len(layers),10)
        self.assertTrue(all(v[1]==3 and v[-1]==4 for v in layers))
        frames = start.update(session,hall,7000)
        self.assertEqual(sum(n=='NotifySetParentTile' for n,_ in frames),10)
        self.assertEqual(start.movement.mapper.grid.layer,0)
        movement = start.movement
        session.close()
        self.assertIsNone(movement.mapper)
        self.assertIsNone(start.intro_layers)
        self.assertEqual((movement.x,movement.z),(0,0))
