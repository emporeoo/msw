"""Generate server/combat_gateway/kit_core_data.json for 7K-1A from pinned source literals.

Reads recovered client Python only as text/literal data through the 7K-0 source view
(no execution of recovered code) plus the generated 7K-0 kit data for 1001.
`--check` regenerates and compares byte-for-byte.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
K0 = ROOT / 'analysis/phase7k0-kit-contract'
TARGET = ROOT / 'server/combat_gateway/kit_core_data.json'
COMMON_SPELLS = (10000, 10041, 10005, 10009, 10013, 10014)
EXTRA_BUFFS = (127,)
CONSTS2 = ('TOWN_CHANNEL_TIME', 'YARD_TO_METER', 'MAX_PROTECT_DISTANCE')
ENUMS = ('ECostType', 'ESpellType', 'EDamageType', 'EUnitType', 'EAnimType', 'ESpellBreakType', 'EUnitStatus', 'EParallelType', 'ETargetType', 'EInputAction',
         'ETeleportType', 'EFixedBuffId', 'EFixedSpellId', 'ESpellCastStatus', 'EBuffNotifyClientType', 'EBuffAmountTimerType', 'EShieldType', 'ECombatText', 'EYieldType')
NOTIFIES = ('NotifySpellStart', 'NotifyPlaySpellImpl', 'NotifySpellEnd', 'NotifySpellChannel',
            'NotifySpellLvState', 'NotifyUltraSpellAdd', 'NotifyUISpellCooldown', 'NotifySpellReduceCooldown',
            'NotifySpellAmount', 'NotifyReduceSpellAmountCooldown', 'NotifyAddBuff',
            'NotifyDelBuff', 'NotifyModifyBuffDuration', 'NotifyModifyBuffAmount', 'NotifySpellForbid', 'NotifyCancelSpellForbid', 'NotifySetSpellCost',
            'NotifyAddEffectAction', 'NotifyDelEffectAction', 'NotifyTownPortalStatus', 'NotifyTeleport', 'NotifyVisualSpellCode',
            'NotifyCreateFxTypeBindBySpell', 'NotifyDestroyFxByGuid', 'NotifySpellMainCast', 'NotifyUnitCure', 'NotifyVisionBlown', 'NotifyCombatText')
EXTRA_SOURCES = {
    'both/yield_mgr.py': '60f10a56daddf079bafec6200d560f6fdc559e9790ee1176b67e2440e2389dcd',
    'game_data/EffectNameProto.py': '3c153b2920c0b3806752d6d711449dcfd5f028bbe8aae64ea3ce2cf5e287dfee',
    'both/data/data_components/init_comp.py': '3c294ea0b4cc5e5fd916256508bd33ed86f8607de175b7201d60d6592d031ed7',
    'game_data/ImmuneTmplProto.py': 'f9bf74310b484a38d29a80a24c314e61a8fa7cea16af9df2d816d97549ff0584',
    'game_data/UserdefinedProto.py': '76ab93a9b38b0b87615fd34f4d72618546675b460e441cf7dde98e82108d38a4',
    'lib/random.py': '2d2f46bf85b4155a11189cbe6f67dcaf4cc3d79a3bbdf70b026d4932b7fa452b',
    'gcore/bases/mod_data.py': 'c341ae8e83a06a81c1f0b9bb67b2192aa74a3d3d96a562dcb30ff6232d417172',
    'gcore/events/attr_trigger.py': '4216204488469a4650b74322d364bad2b0b1897cac8cc18408937a9e00956177',
    'game_data/AttrProto.py': 'dcc5f070c8fc0dfa4f1442945abe1f6a81c1116430041a1c269f31e64777f58e',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_module():
    sys.path.insert(0, str(K0))
    spec = importlib.util.spec_from_file_location('k1a_k0_source', K0 / 'source.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def clean(value):
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()
                if not str(k).endswith(('_tips', '_desc')) and k not in ('show_name', 'tips', 'desc')
                and (k != 'name' or (isinstance(v, str) and v.isascii()))}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def literal_assignments(text, names):
    out = {}
    for name in names:
        match = re.search(r'^%s = (-?[0-9.]+)\s*$' % name, text, re.M)
        assert match, name
        value = match.group(1)
        out[name] = float(value) if '.' in value else int(value)
    return out


def enum(text, name):
    start = text.index('class %s(object):' % name)
    end = text.find('\nclass ', start + 5)
    body = text[start:end if end > 0 else None]
    return {k: int(v) for k, v in re.findall(r'^    ([A-Z_0-9]+) = (-?[0-9]+)\s*$', body, re.M)}


def effect_eligibility(s, consts):
    sys.path.insert(0, str(PHASE))
    from compressed_effect_rows import expand_rows
    path, _ = s.view.resolve('game_data/EffectNameProto.py')
    assignments = s.lit.load_consts(path)
    rows = expand_rows(s.lit.literal(assignments['DataList'], assignments))
    s.validate(rows)
    flags = {}
    for name, row in rows.items():
        for key, value in row.items():
            if key.startswith('flag_') and value is True:
                flags.setdefault(key[5:], []).append(name)
    path, _ = s.view.resolve('game_data/ImmuneTmplProto.py')
    assignments = s.lit.load_consts(path)
    templates = expand_rows(s.lit.literal(assignments['DataList'], assignments))
    s.validate(templates)
    start = consts.index('class EBuffEffect(object):')
    end = consts.index('\nclass ', start + 5)
    effects = {key: ast.literal_eval(value) for key, value in re.findall(
        r'^    ([A-Z_0-9]+) = (\x27[^\x27]*\x27|\x22[^\x22]*\x22)\s*$', consts[start:end], re.M)}
    tree = ast.parse(s.parsable(s.text('gcore/components/spell_comp.py')))
    check = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'CHECK_IMMUNE_EFFECT_LIST' for t in n.targets))
    assert isinstance(check, ast.List)
    for node in check.elts:
        assert isinstance(node, ast.Attribute) and ast.unparse(node.value) == 'both.consts.EBuffEffect'
    return dict(names=sorted(rows), flags={key: sorted(names) for key, names in sorted(flags.items())},
                check_immune_effects=[effects[node.attr] for node in check.elts],
                immune_template_effects={str(key): sorted(n for n in row if not n.startswith('_'))
                                         for key, row in templates.items()})


def derive():
    s = source_module()
    kit = json.loads((K0 / 'kit_data/1001.json').read_text(encoding='utf-8'))
    spells = s.merged('SpellProto')
    buffs = s.merged('BuffProto')
    paths = {}
    texts = {}
    for virtual in ('both/consts.py', 'both/consts2.py'):
        path, tier = s.view.resolve(virtual)
        paths[virtual] = dict(sha256=sha(path), tier=tier)
        texts[virtual] = s.lit.read_source_text(path)
    schema = json.loads((K0 / 'notify_schema_typed.json').read_text(encoding='utf-8'))['classes']
    for virtual, expected in EXTRA_SOURCES.items():
        path, tier = s.view.resolve(virtual)
        assert sha(path) == expected, virtual
        paths[virtual] = dict(sha256=expected, tier=tier)
    constants = s.lit.load_consts(s.view.resolve('both/consts.py')[0])
    defaults = s.lit.literal(constants['ATTR_DICT'], constants)
    codes_node = constants['DUAL_NOTIFY_ATTR']
    assert isinstance(codes_node, ast.Call) and len(codes_node.args) == 1 and not codes_node.keywords
    codes = s.lit.literal(codes_node.args[0], constants)
    attr_rows, _, _, _ = s.view.table('game_data/AttrProto.py')
    s.validate(attr_rows)
    user_rows, _, _, _ = s.view.table('game_data/UserdefinedProto.py')
    s.validate(user_rows)
    attenuation = user_rows['lifesteal_aoe_attenuation']['float_value']
    assert isinstance(attenuation, tuple) and len(attenuation) == 1
    data = dict(
        scope='7K-1A shared core: 1001 kit spells plus recall, return_end, Flash, Heal, level-up and home refresh',
        hero=kit['hero'],
        animations={a['name']: dict(len=a['len'], events=a['events'])
                    for a in list(kit['animation'].values())[0]['anims']},
        spells={**kit['spells'], **{str(i): clean(spells[i]) for i in COMMON_SPELLS}},
        buffs={**kit['buffs'], **{str(i): clean(buffs[i]) for i in EXTRA_BUFFS}},
        attribute_defaults=defaults, attribute_codes=codes,
        attribute_protos={str(k): {n: v[n] for n in ('attr_name', 'attr_type', 'py_arg')} for k, v in attr_rows.items()},
        consts=literal_assignments(texts['both/consts2.py'], CONSTS2),
        user_defined=dict(lifesteal_aoe_attenuation=attenuation[0]),
        effect_eligibility=effect_eligibility(s, texts['both/consts.py']),
        enums={name: enum(texts['both/consts.py'], name) for name in ENUMS},
        opcodes={name: schema[name]['opcode'] for name in NOTIFIES},
        inputs=dict(kit_data_1001=sha(K0 / 'kit_data/1001.json'),
                    compressed_effect_reader=sha(PHASE / 'compressed_effect_rows.py'),
                    notify_schema=sha(K0 / 'notify_schema_typed.json'), sources=paths))
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1) + '\n').encode('utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    value = derive()
    if args.check:
        assert TARGET.read_bytes() == value, 'kit_core_data.json is stale'
        print('kit_core_data.json matches its pinned derivation')
    else:
        TARGET.write_bytes(value)
        print('wrote', TARGET.relative_to(ROOT), hashlib.sha256(value).hexdigest())
