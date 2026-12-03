"""Buff-owned shield effects in recovered source order, on the neutral unit clock."""
from dataclasses import dataclass
import math

from .kit_attributes import SHIELDS
from .kit_damage import attribute, KitDamage


def unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


@dataclass
class ShieldEffect:
    guid: int
    buff: object
    type: int
    attr_value: float
    check_func: object = None
    attr_type: str = 'val'


class KitShields:
    def __init__(self, core):
        from .kit_core import E
        self.core = core
        types = E['EShieldType']
        self.names = {types[key]: name for key, name in (
            ('ALL_SHIELD', 'shield'), ('MGC_SHIELD', 'shield_magic'),
            ('PHY_SHIELD', 'shield_physical'), ('NO_AGAINST_SHIELD', 'shield_no_against'),
            ('SHUIJING_SHIELD', 'shield_shuijing'))}
        self.all, self.magic, self.physical, self.crystal = (
            types[key] for key in ('ALL_SHIELD', 'MGC_SHIELD', 'PHY_SHIELD', 'SHUIJING_SHIELD'))

    def validate(self, unit):
        kit = self.core.heroes.get(unit.guid)
        totals = dict.fromkeys(SHIELDS, 0)
        if kit is not None:
            for record in kit.shield_record.values():
                if not isinstance(record, dict) or any(not isinstance(info, list) or len(info) < 4
                        or type(info[3]) not in (int, float) or not math.isfinite(info[3])
                        for info in record.values()):
                    unsupported('invalid shield statistics record')
            for kind, effects in kit.shields.items():
                if kind not in self.names:
                    unsupported('unknown owned shield type')
                for effect in effects:
                    buff = effect.buff
                    if (buff is None or kit.buffs.get(buff.buff_id) is not buff
                            or effect not in buff.shield_effects or effect.type != kind
                            or not math.isfinite(effect.attr_value) or effect.attr_value < 0):
                        unsupported('invalid shield ownership')
                    if effect.check_func is not None:
                        unsupported('conditional shield checks are not ported')
                    totals[self.names[kind]] += effect.attr_value
            for buff in kit.buffs.values():
                if buff.amount_callback_active and buff.shield_effects:
                    unsupported('shield mutation during its amount callback is not ported')
                if any(effect not in kit.shields.get(effect.type, ()) for effect in buff.shield_effects):
                    unsupported('unregistered buff shield effect')
        for name in SHIELDS:
            if getattr(unit, name, 0) or not math.isclose(attribute(unit, name), totals[name],
                                                        rel_tol=0, abs_tol=1e-9):
                unsupported('unowned or inconsistent shield attribute')
        if kit is not None and any(kit.shields.values()):
            from .kit_core import BUFF_HOOKS
            if any(kit.hooks.get(event) for event in BUFF_HOOKS - {'ON_BUFF_AMOUNT_MODYFY'}):
                unsupported('shield attribute/amount lifecycle hooks are not ported')
        return kit

    def prepare(self, hero, proto, caster=None):
        self.validate(hero)
        if not proto.get('shield'):
            return
        caster = hero if caster is None else caster
        if proto['shield'].get('type') not in self.names:
            unsupported('shield type is not ported')
        if proto.get('attr') and not {'attr', 'shield'} <= set(proto.get('buff_code_name_list', ())):
            unsupported('combined shield/attribute modules must be declared')
        # Partial stack loss changes source buff.amount without removing attribute stacks.
        if proto.get('attr') and proto.get('max_amount', 1) > 1:
            unsupported('stacked combined shield/attribute buffs are not ported')
        kit = self.core.heroes[hero.guid]
        from .kit_core import BUFF_HOOKS
        if any(kit.hooks.get(event) for event in BUFF_HOOKS - {'ON_BUFF_AMOUNT_MODYFY'}):
            unsupported('shield attribute/amount lifecycle hooks are not ported')
        value = KitDamage(self.core).total_bonus(caster, hero, proto['shield'])
        value *= attribute(caster, 'heal_shield_enhance') * attribute(hero, 'shield_enhance')
        if not math.isfinite(value) or value < 0:
            unsupported('invalid shield value')
        return value

    def _value(self, hero, buff):
        from .kit_core import BUFFS
        proto = BUFFS[buff.buff_id]
        caster = self.core.combat.heroes[buff.caster]
        KitDamage(self.core)._hero(caster)
        value = KitDamage(self.core).total_bonus(caster, hero, proto['shield'])
        ratios = []
        amount = buff.amount
        for guid, event in ((caster.guid, 'ON_BEFORE_MAKE_SHEILD'), (hero.guid, 'ON_BEFORE_TAKE_SHIELD')):
            self.core.publish(guid, event, event_buff=buff, event_target=hero,
                              event_caster=caster, event_ratio_change_list=ratios)
        if buff.is_released or self.core.heroes[hero.guid].buffs.get(buff.buff_id) is not buff or buff.amount != amount:
            unsupported('shield creation callback changed its owning buff')
        self.prepare(hero, proto, caster)
        ratio = attribute(caster, 'heal_shield_enhance') * attribute(hero, 'shield_enhance')
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in ratios):
            unsupported('invalid shield callback ratio')
        value *= ratio + sum(ratios)
        if not math.isfinite(value) or value < 0:
            unsupported('invalid shield value after callback')
        return value

    def _modify(self, hero, kind, value, is_add):
        self.core.attributes.modify(hero, self.names[kind], 'val', value, is_add=is_add,
                                    owned_shield=True)

    def resize(self, hero, buff, old_amount):
        kit = self.core.heroes[hero.guid]
        if buff.amount < old_amount:
            for effect in list(buff.shield_effects[buff.amount:]):
                self.remove(hero, effect)
                buff.shield_effects.remove(effect)
        else:
            from .kit_core import BUFFS
            proto = BUFFS[buff.buff_id]
            if not proto.get('shield'):
                return
            for _ in range(buff.amount - old_amount):
                value = self._value(hero, buff)
                effect = ShieldEffect(self.core.combat.guids.allocate(), buff, proto['shield']['type'], value)
                kit.shields.setdefault(effect.type, []).insert(0, effect)
                buff.shield_effects.append(effect)
                self._modify(hero, effect.type, value, True)

    def remove(self, hero, effect, modify=True):
        effects = self.core.heroes[hero.guid].shields[effect.type]
        effects.remove(effect)
        if modify:
            self._modify(hero, effect.type, effect.attr_value, False)
        effect.buff = None

    def clear(self, hero, buff):
        for effect in buff.shield_effects:
            self.remove(hero, effect)
        buff.shield_effects.clear()

    def absorb(self, attacker, victim, kind, damage, *, commit=False):
        kit = self.validate(victim)
        if damage <= 0 or kit is None:
            return max(damage, 0)
        kinds = ([self.physical] if kind == 1 else [self.magic] if kind == 2 else [])
        kinds += [self.all, self.crystal]
        exhausted = []
        for shield_type in kinds:
            if damage <= 0:
                break
            reduced = 0
            for effect in list(kit.shields.get(shield_type, ())):
                take = min(effect.attr_value, damage)
                damage -= take
                reduced += take
                if commit:
                    effect.attr_value -= take
                    if effect.attr_value <= 0:
                        exhausted.append(effect)
                if damage <= 0:
                    break
            if commit and reduced:
                self._modify(victim, shield_type, reduced, False)
                for record_type, record in kit.shield_record.items():
                    if shield_type == self.all or shield_type == record_type:
                        for info in record.values():
                            info[3] += reduced
        if commit:
            modified = []
            for effect in exhausted:
                buff = effect.buff
                if buff is None:
                    continue
                buff.shield_effects.remove(effect)
                self.remove(victim, effect, modify=False)
                if not buff.shield_effects:
                    self.core.publish(victim.guid, 'ON_SHIELD_BREAK', event_attacker=attacker,
                                      event_buff=buff, event_effect=effect)
                    self.core.del_buff(victim, buff.buff_id, buff.guid)
                else:
                    old = buff.amount
                    buff.amount = len(buff.shield_effects)
                    from .kit_core import BUFFS
                    if BUFFS[buff.buff_id].get('notify_client'):
                        modified.append((buff, old))
            for buff, old in modified:
                self.core._buff_amount_changed(victim, buff, old, buff.amount)
        return damage
