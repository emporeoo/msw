"""Pinned neutral periodic cure/DOT buff lifecycles; hero activation remains separate."""
import json
from pathlib import Path

DATA = json.loads(Path(__file__).with_name('kit_buff_callback_data.json').read_text())
DOT_DATA = json.loads(Path(__file__).with_name('kit_buff_dot_data.json').read_text())
DOT_DATA['buffs'].update(json.loads(Path(__file__).with_name('kit_buff_speed_dot_data.json').read_text())['buffs'])
# ``SlowRegionEffectType.NO_SLOW``; any other value selects the unit-bound source wait.
NO_SLOW = 2


def validate(core, hero, proto, spell, caster):
    from .combat_damage import UnsupportedCombat
    from .kit_core import Spell
    cure = proto == DATA['buffs']['100130']
    dot = proto == DOT_DATA['buffs'].get(str(proto.get('_id')))
    if (not (cure or dot) or not isinstance(spell, Spell)
            or cure and spell.spell_id != 10013 or spell.caster_guid != caster.guid):
        raise UnsupportedCombat('unrepresented periodic buff callback configuration')
    core._buff_clock(hero)
    if dot:
        core.effects.validate(hero)


def apply(core, hero, buff, spell):
    from .kit_damage import KitDamage
    cure = buff.buff_id == 100130
    data = DATA if cure else DOT_DATA
    proto = data['buffs'][str(buff.buff_id)]
    callback = data['callbacks'][proto['callback']['code']]
    interval = proto['callback']['cd']
    caster = core.combat.heroes[buff.caster]
    # ``_Yield_BuffCbEvent_TICK``: need_slow is true unless the proto is NO_SLOW, so the
    # source waits through ``unit.YieldTime(event_cd)`` (scaled + registered), not a bare int.
    need_slow = proto.get('regionslow_effect', 0) != NO_SLOW

    def wait():
        return core.coroutines.unit_wait(hero, interval) if need_slow else interval

    def periodic():
        if not callback['tick_first_frame']:
            yield wait()
        while not buff.is_released:
            core._buff_clock(hero)
            if cure:
                KitDamage(core).deal_cure(proto['damage'][0], caster, spell, [hero], pct=buff.amount)
            else:
                row = proto['damage'][0]
                KitDamage(core).deal_damage(row, caster, spell, [hero], base_ratio=buff.amount,
                    sub_type=6, is_debuff=True, show_text=row.get('is_show_text', True))
            if buff.on_tick_callback:
                buff.on_tick_callback(*(buff.on_tick_callbackargs or ()))
            # Source always waits again, including when the callback deleted its buff.
            yield wait()

    return core.coroutines.call(periodic)
