import unittest

from server.combat_gateway.collision import MapGrid, StaticMapper, native_sincos


class CollisionPrecisionTests(unittest.TestCase):
    def test_native_float_sine_does_not_round_host_double_sine(self):
        cosine, sine = native_sincos(-.6782)
        self.assertEqual(cosine, 0.7787032723426819)
        self.assertEqual(sine, -0.6273924112319946)

    def test_short_intermediate_waypoint_consumes_distance_before_next_segment(self):
        grid = MapGrid(0, 0, 4, 30, 30, bytes(900))
        mapper = StaticMapper(grid, 46., 41.99848175048828, 34.5)
        mapper.path_angle = 0.
        mapper.path = [(46., 42.), (42., 46.)]
        mapper._step(0., 0.03484848514199257)
        self.assertEqual((mapper.x, mapper.z), (45.97643280029297, 42.02356719970703))
        self.assertEqual(mapper.path, [(42., 46.)])

    def test_reparent_without_nearby_open_cell_defers_to_movement_correction(self):
        cells = bytearray([128] * 900)
        for z in range(3, 6):
            for x in range(3, 6):
                cells[z * 30 + x] = 0
        grid = MapGrid(0, 0, 4, 30, 30, bytes(cells))
        mapper = StaticMapper(grid, 66, 66, 36)
        mapper.set_grid(grid)
        self.assertEqual((mapper.x, mapper.z), (66., 66.))
        mapper.step(0, 33)
        self.assertTrue(grid.clear(mapper.x, mapper.z))

    def test_no_walkable_movement_point_still_fails_closed(self):
        mapper = StaticMapper(MapGrid(0, 0, 4, 30, 30, bytes([128] * 900)), 66, 66, 36)
        with self.assertRaisesRegex(ValueError, 'walkable movement point'):
            mapper.step(0, 33)
