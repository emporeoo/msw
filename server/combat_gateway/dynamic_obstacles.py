"""Match-local obstacle instances over exact native-derived placement footprints."""
from collections import Counter
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from threading import RLock

from .collision import MapGrid
from .mapper import MapperAssets, DATA

MANIFEST = Path(__file__).with_name('dynamic_mapper_data.json')


class DynamicObstacles:
    def __init__(self, bases, footprints):
        self.lock = RLock()
        self.bases = {key: bytes(grid.cells) for key, grid in bases.items()}
        self.grids = {key: replace(grid, cells=bytearray(grid.cells), lock=self.lock)
                      for key, grid in bases.items()}
        self.footprints = footprints
        self.counts = {key: Counter() for key in bases}
        self.active = {}
        self.revision = 0

    def _footprint(self, placement):
        if placement not in self.footprints:
            raise ValueError('unverified obstacle placement')
        return self.footprints[placement]

    def _apply(self, placement, delta):
        for key, cells in self._footprint(placement).items():
            grid, counts, base = self.grids[key], self.counts[key], self.bases[key]
            for index in cells:
                counts[index] += delta
                grid.cells[index] = base[index] | (128 if counts[index] else 0)
                if not counts[index]:
                    del counts[index]
            grid.revision += 1

    def add(self, identity, placement=None):
        placement = identity if placement is None else placement
        with self.lock:
            self._footprint(placement)
            if identity in self.active:
                return False
            self._apply(placement, 1)
            self.active[identity] = placement
            self.revision += 1
            return True

    def remove(self, identity):
        with self.lock:
            if identity not in self.active:
                return False
            self._apply(self.active.pop(identity), -1)
            self.revision += 1
            return True

    def update(self, identity, placement):
        with self.lock:
            self._footprint(placement)
            if identity not in self.active:
                raise ValueError('cannot replace an absent obstacle')
            if self.active[identity] == placement:
                return False
            self._apply(self.active[identity], -1)
            self._apply(placement, 1)
            self.active[identity] = placement
            self.revision += 1
            return True

    def grid(self, faction, layer):
        return self.grids[faction, layer]

    def snapshot(self):
        with self.lock:
            return dict(revision=self.revision, active=dict(self.active), persisted=False)


class DynamicMapperAssets:
    def __init__(self, directory):
        directory = Path(directory)
        accepted = MapperAssets(directory)
        manifest = json.loads(MANIFEST.read_text())
        if manifest['native_sha256'] != DATA['native_sha256'] or manifest['radius'] != 2:
            raise ValueError('dynamic mapper target mismatch')

        def verified(record):
            raw = (directory / record['file']).read_bytes()
            if hashlib.sha256(raw).hexdigest() != record['sha256']:
                raise ValueError('dynamic mapper asset provenance mismatch')
            return raw

        catalog = json.loads(verified(manifest['catalog']))
        if catalog['native_sha256'] != DATA['native_sha256'] or catalog['radius'] != 2:
            raise ValueError('dynamic mapper catalog target mismatch')
        bases = {}
        for record in manifest['bases']:
            key = record['faction'], record['layer']
            raw = verified(record)
            if len(raw) != len(accepted.grids[key].cells) or set(raw) - {0, 128}:
                raise ValueError('invalid dynamic mapper base')
            source = next(row for row in DATA['maps'] if row['layer'] == record['layer'])
            terrain = MapGrid.load(directory / source['file'], record['layer'])
            cells = bytes(original | native for original, native in zip(terrain.cells, raw))
            bases[key] = replace(accepted.grids[key], cells=cells)
        footprints = {int(identity): {tuple(map(int, key.split(':'))): tuple(cells)
                     for key, cells in row['cells'].items()}
                     for identity, row in catalog['buildings'].items()}
        self.buildings = {int(identity): row['building'] for identity, row in catalog['buildings'].items()}
        self.world = DynamicObstacles(bases, footprints)
        for identity in footprints:
            self.world.add(identity)
        for key, grid in self.world.grids.items():
            if grid.cells != accepted.grids[key].cells:
                raise ValueError('dynamic startup differs from accepted native mask')

    def grid(self, faction, layer):
        return self.world.grid(faction, layer)
