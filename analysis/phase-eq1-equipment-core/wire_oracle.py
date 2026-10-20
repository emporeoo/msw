"""Receiver-derived wire checks independent of equipment production constants."""
import ast
import json

import msgpack

from preflight import PHASE, ROOT, sha


def sources():
    roles = {}
    for name, row in json.loads((PHASE / 'source_hashes.json').read_text()).items():
        path = ROOT / name
        assert sha(path) == row['sha256'], name
        roles[row['role']] = path
    return roles


def receiver_contract():
    paths = sources()
    tree = ast.parse(paths['01913d0a'].read_text(encoding='utf-8'))
    contracts = {}
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef) and cls.name in ('NotifyModifyEquipment', 'NotifyUnitHealth', 'NotifyCombineUnitMod'):
            run = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'RunNotify')
            contracts[cls.name] = dict(args=[n.arg for n in run.args.args], defaults=[ast.literal_eval(n) for n in run.args.defaults])
    assert contracts['NotifyModifyEquipment']['args'] == ['unit', 'compose_slot_list', 'gold', 'equipment_id', 'slot', 'forbid_equip_effect']
    assert contracts['NotifyUnitHealth'] == dict(args=['unit', 'health', 'play_anim'], defaults=[True])
    assert contracts['NotifyCombineUnitMod']['args'] == ['combine_unit_mods']
    return contracts


def validate(values):
    contracts = receiver_contract()
    opcode = values[-1]
    name = {265: 'NotifyModifyEquipment', 255: 'NotifyUnitHealth', 261: 'NotifyCombineUnitMod'}[opcode]
    assert len(values) == len(contracts[name]['args']) + 1, values
    if opcode in (255, 265):
        assert isinstance(values[0], msgpack.ExtType) and values[0].code == 43
        assert values[0].data.isdigit()
    if opcode == 265:
        assert type(values[1]) is list and all(type(slot) is int and 0 <= slot < 6 for slot in values[1])
        assert type(values[2]) in (int, float) and values[2] >= 0
        assert type(values[3]) is int and type(values[4]) is int and values[5] == []
        if values[3]:
            assert type(values[2]) is int and 0 <= values[4] < 6
        else:
            assert values[4] == -1 and len(values[1]) == 1
    elif opcode == 255:
        assert type(values[1]) in (int, float) and values[2] is True
    else:
        assert type(values[0]) is list
        for guid, mods in values[0]:
            assert type(guid) is int
            for code, data in mods:
                assert code in (1, 6, 8)
                assert type(data) is int or (type(data) is list and len(data) == 2 and all(type(x) is int for x in data))
    return True
