"""Freeze a held-out parent-tile matrix before any device staging."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'parent_tile_frozen_sol2.json'


def derive():
    return dict(classification='INFERRED held-out forecast from static ARM64; not acceptance criteria',
                specs=[[900001, 1, -290., -350.], [900002, 2, -290., -350.],
                       [900001, 1, 0., -10.], [900002, 2, 0., -10.]],
                repetitions=2,
                expected_tiles=dict(missing_tile=0, root_tile=0, subtile=2, restored_tile=0, removed_tile=0),
                expected_returns=dict(create=True, add=True, same_root=False, create_subtile=True,
                                      to_subtile=True, same_subtile=False, to_root=True, remove=True,
                                      set_removed=False),
                position_presence='Registered position must be a nonempty native record',
                false_explanations=dict(same_root='Existing root ID equals requested root ID',
                                        same_subtile='Existing subtile ID equals requested subtile ID',
                                        set_removed='No registered unit remains after removal'),
                inputs={name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in
                        ('parent_tile_probe_sol2.py', 'parent_tile_bindings_sol2.json', 'parent_tile_static_sol2.json')})


if __name__ == '__main__':
    data = (json.dumps(derive(), sort_keys=True, indent=2) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == data
    else:
        with TARGET.open('xb') as stream:
            stream.write(data)
    print('Frozen8 fresh-map parent-tile cases; no native contract or approval')
