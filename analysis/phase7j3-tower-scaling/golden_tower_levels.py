"""Opt-in continuous golden successor; all historical seals remain untouched."""
from contextlib import ExitStack
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reference=load('tower_levels_continuous_reference',ROOT/'analysis/phase7j2-continuous-waves/golden_continuous.py')


def replay():
    base_fixture=reference.fixture.prior
    original=base_fixture.full_match
    original_state=reference.state

    def configured(*args,**kwargs):
        combat,runtime=original(*args,**kwargs)
        # J2 starts objectives after this call, so this is the normal creation-time flag.
        combat.tower_levels_enabled=True
        return combat,runtime

    def state(combat,runtime):
        levels=combat.towers.levels
        return {**original_state(combat,runtime),
                'tower_levels':[[guid,levels.levels[guid],
                    {key:mod.result for key,mod in levels.mods[guid].items()}]
                    for guid in sorted(levels.levels)],
                'map_unit_level':levels.current_map_level,'level_jobs':len(levels.pending)}

    with ExitStack() as stack:
        stack.enter_context(patch.object(base_fixture,'full_match',configured))
        stack.enter_context(patch.object(reference,'state',state))
        result=reference.simulate()
    return dict(phase='7J-3',tower_levels_enabled=True,
                staging='Creation-time tower-level flag set before objective startup in unchanged J2 fixture; stationary roster, natural HP, no client.',
                original_golden_tool_sha256=hashlib.sha256((ROOT/'analysis/phase7j2-continuous-waves/golden_continuous.py').read_bytes()).hexdigest(),
                result=result)


def encoded():
    return (json.dumps(replay(),indent=2,sort_keys=True)+'\n').encode()


if __name__=='__main__':
    target=HERE/'golden_tower_levels_v1.json'
    value=encoded()
    if '--record' in sys.argv:
        with target.open('xb') as stream:
            stream.write(value)
    else:
        assert target.read_bytes()==value
    print('Opt-in continuous tower-level golden verified')
