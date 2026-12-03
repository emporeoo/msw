"""Current-input provenance companions retaining historical expected golden bytes."""
import importlib.util
import json
from pathlib import Path

import successors

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCES = {
    'wave': ('phase7j1-first-wave', 'golden_wave.py', 4),
    'continuous': ('phase7j2-continuous-waves', 'golden_continuous.py', 2),
}


def load(kind):
    folder, script, _ = SOURCES[kind]
    spec = importlib.util.spec_from_file_location('assignment_golden_' + kind,
        ROOT / 'analysis' / folder / script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def companion(kind, module, *, write=False):
    _, script, version = SOURCES[kind]
    seal, replay = (module.seal_paths(version) if kind == 'wave' else module.paths(version))
    entry = json.loads((HERE / 'entry.json').read_text())['tracked']
    for path in (seal, replay, seal.parent / script):
        assert successors.sha(path) == entry[path.relative_to(ROOT).as_posix()], path
    original = json.loads(replay.read_text())
    actual = module.inputs()
    approved = successors.current()
    assert set(original['inputs']) <= set(actual), 'golden input removed'
    delta = {}
    for name in set(actual) | set(original['inputs']):
        previous = original['inputs'].get(name)
        if previous != actual[name]:
            assert name in approved and approved[name] == actual[name], name
            if previous is not None:
                assert entry[name] == previous, name
            else:
                assert name not in entry, name
            delta[name] = dict(original_sha256=previous, resulting_sha256=actual[name])
    record = dict(original, inputs=actual,
        assignment_successor=dict(original_replay_sha256=successors.sha(replay),
            original_seal_sha256=successors.sha(seal), authorized_delta=delta,
            authorization='Owner Autonomous Development Assignment 1'))
    # Checkpoint C writes a new write-once companion; the B companion stays as written.
    suffix = '_c' if successors.c_paths() else ''
    target = HERE / ('golden_' + kind + '_replay' + suffix + '.json')
    if write:
        # The C companion is re-derived whenever register_c.py re-registers production.
        with target.open('w' if suffix else 'x', encoding='utf-8') as stream:
            stream.write(json.dumps(record, indent=2, sort_keys=True) + '\n')
    assert json.loads(target.read_text()) == record, 'golden companion changed'
    return seal, target


def bind(kind, module):
    seal, replay = companion(kind, module)
    if kind == 'wave':
        assert module.SEAL == seal
        module.REPLAY = replay
    else:
        original_paths = module.paths
        version = SOURCES[kind][2]
        module.paths = lambda selected: (seal, replay) if selected == version else original_paths(selected)


if __name__ == '__main__':
    import sys
    for kind in SOURCES:
        module = load(kind)
        if '--write' in sys.argv:
            companion(kind, module, write=True)
        bind(kind, module)
        print(kind, json.dumps(module.verify(), sort_keys=True))
