"""Verified assets and the source-backed intro layer transitions for this map."""
import hashlib
import json
from pathlib import Path

from .collision import MapGrid

DATA = json.loads(Path(__file__).with_name('mapper_data.json').read_text())


class MapperAssets:
    def __init__(self, directory):
        directory = Path(directory)
        self.grids = {}
        for faction in (1, 2):
            for record in DATA['maps']:
                layer = record['layer']
                mask = next(m for m in DATA['masks'] if m['faction']==faction and m['layer']==layer)
                path, mask_path = directory / record['file'], directory / mask['file']
                if (hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256'] or
                        hashlib.sha256(mask_path.read_bytes()).hexdigest()!=mask['sha256']):
                    raise ValueError('mapper asset provenance mismatch')
                grid = MapGrid.load(path, layer)
                cells = mask_path.read_bytes()
                if (len(cells)!=len(grid.cells) or set(cells)-{0,128}
                        or any(raw & 0xf0 and not baked for raw,baked in zip(grid.cells,cells))):
                    raise ValueError('invalid native collision mask')
                grid.cells = bytes(a | b for a,b in zip(grid.cells,cells))
                self.grids[faction,layer] = grid

    def grid(self, faction, layer):
        return self.grids[faction,layer]


class IntroLayers:
    def __init__(self):
        self.layer = 0
        self.entered = self.released = False

    def advance(self, elapsed_ms):
        changes = []
        if elapsed_ms >= 1000 and not self.entered:
            self.entered = True
            self.layer = 3
            changes.append(3)
        if elapsed_ms >= 7000 and not self.released:
            self.released = True
            self.layer = 0
            changes.append(0)
        return changes
