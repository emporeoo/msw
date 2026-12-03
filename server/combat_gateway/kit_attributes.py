"""Source-guided ModComplexType arithmetic and geometry-independent hero attribute triggers."""
from copy import deepcopy
from dataclasses import dataclass, field
import json
import math
from pathlib import Path

DATA = json.loads(Path(__file__).with_name('kit_core_data.json').read_text(encoding='utf-8'))
DEFAULTS = DATA['attribute_defaults']
CODES = DATA['attribute_codes']
ATTR_PROTOS = {int(k): v for k, v in DATA['attribute_protos'].items()}
SCALARS = {'org', 'val', 'pct', 'negative_reduce', 'pct_extra', 'pct_org', 'ratio'}
COLLECTIONS = {'pctr', 'max', 'min', 'lock'}
SHIELDS = ('shield', 'shield_awake', 'shield_magic', 'shield_no_against',
           'shield_physical', 'shield_shuijing', 'spell_shield')


def unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


@dataclass
class KitAttrMod:
    org: float = 0
    val_positive: float = 0
    val_negative: float = 0
    pct_positive: float = 0
    pct_negative: float = 0
    negative_reduce: float = 0
    pct_extra: float = 0
    pct_org: float = 0
    ratio: float = 1
    pctr: list = field(default_factory=list)
    max: list = field(default_factory=list)
    min: list = field(default_factory=list)
    lock: list = field(default_factory=list)
    keyed: dict = field(default_factory=dict)
    mutex: dict = field(default_factory=dict)
    # ``mod_comp.modUpdateAttr`` applies ``SpeedSpecialModify(time_rate)`` to ``speed`` only.
    speed_rate: float | None = None

    @property
    def pct(self):
        return self.pct_positive + self.pct_negative

    @property
    def val(self):
        return self.val_positive + self.val_negative

    def calculate(self, extra=0):
        result = self._calculate(extra)
        if self.speed_rate is not None:
            if result > 52.0:
                result = 52.0 + (result - 52.0) * 0.5
            elif result < 22.0:
                result = 22.0 - (22.0 - result) * 0.5
            result *= self.speed_rate
        return result

    def _calculate(self, extra):
        if self.lock:
            return self.lock[0]
        retained_negative = 1 - max(0, min(self.negative_reduce, 1))
        result = self.org + extra + self.val_positive + self.val_negative * retained_negative
        if self.pct_positive or self.pct_negative:
            result *= 1 + self.pct_positive + self.pct_negative * retained_negative
        if self.pctr:
            factor = math.prod(1 - value for value in self.pctr)
            result *= 1 - (1 - factor) * retained_negative
        if self.pct_extra:
            result += (result - self.org) * self.pct_extra
        if self.pct_org:
            result += self.org * self.pct_org
        if self.min:
            result = max(min(self.min), result)
        if self.max:
            result = min(max(self.max), result)
        result *= self.ratio
        return result

    @property
    def result(self):
        return self.calculate()

    def notify_data(self):
        org, result = int(self.org * 1000), int(self.result * 1000)
        return org if org == result else (org, result)

    def add(self, name, value):
        if not self.update(name, value):
            unsupported('invalid attribute update')

    def _part(self, values, value, is_add, key):
        if key in self.keyed:
            old = self.keyed[key]
            if old not in values:
                return False
            values.remove(old)
            new = old + (value if is_add else -value)
            if new < .0001:
                del self.keyed[key]
            else:
                self.keyed[key] = new
                values.append(new)
        elif is_add:
            self.keyed[key] = value
            values.append(value)
        return True

    def update(self, name, value, is_add=True, mutex=None, key=None):
        if name not in SCALARS | COLLECTIONS or not math.isfinite(value):
            return False
        if value == 0 and name != 'lock':
            return True
        if mutex:
            if name not in ('pctr', 'val', 'pct'):
                return False
            values = self.mutex.setdefault((mutex, name), [])
            old = max(values) if values else None
            if key is not None:
                if not self._part(values, value, is_add, key):
                    return False
            elif is_add:
                values.append(value)
            elif value in values:
                values.remove(value)
            else:
                return False
            new = max(values) if values else None
            if is_add and old is not None and new <= old or not is_add and new == old:
                return True
            if name == 'pctr':
                if old is not None and old in self.pctr:
                    self.pctr.remove(old)
                if new is not None:
                    self.pctr.append(new)
            else:
                field_name = name + ('_negative' if value < 0 else '_positive')
                delta = value - (old or 0) if is_add else (old or 0) - (new or 0)
                setattr(self, field_name, getattr(self, field_name) + (delta if is_add else -delta))
            return True
        if name in COLLECTIONS:
            values = getattr(self, name)
            if name == 'pctr' and key is not None:
                return self._part(values, value, is_add, key)
            if is_add:
                values.append(value)
            elif value in values:
                values.remove(value)
            elif name != 'lock':
                return False
            return True
        field_name = name + ('_negative' if value < 0 else '_positive') if name in ('val', 'pct') else name
        setattr(self, field_name, getattr(self, field_name) + (value if is_add else -value))
        return True


class KitAttributes:
    def __init__(self, core):
        self.core = core
        self.combat = core.combat

    def model(self, hero, name):
        if name not in DEFAULTS:
            unsupported('unknown source attribute %s' % name)
        old = hero.attributes.mods.get(name)
        if isinstance(old, KitAttrMod):
            return deepcopy(old)
        default = DEFAULTS[name]
        result = KitAttrMod(org=default[0] if default else 0)
        if default and len(default) > 1:
            result.max.append(default[1])
        if old is not None:
            result.org = old.org
            result.add('val', old.val)
            result.add('pct', old.pct)
        return result

    def prepare(self, hero, name, field_name, value, is_add=True, mutex=None, key=None, trigger=True, model=None,
                owned_shield=False):
        if name in SHIELDS and not owned_shield:
            unsupported('shield attribute lifecycle is not ported')
        if trigger and name in ('atk_distance', 'summoner_spell_cd_reduce'):
            unsupported('attribute trigger %s requires an unported consumer' % name)
        if name == 'speed':
            self.core.speed.validate(hero)
        if trigger and name == 'control_reduce':
            self.core.effects.validate(hero)
            self.core._buff_clock(hero)
        if trigger and name == 'spell_distance' and hero.guid not in self.core.heroes:
            unsupported('spell-distance consumer requires a supported hero registry')
        model = self.model(hero, name) if model is None else deepcopy(model)
        if name == 'speed':
            model.speed_rate = 1.0
        if name == 'speed' and field_name == 'pct' and value < 0:
            field_name, value, mutex = 'pctr', -value, 'speed_reduce_mutex'
        if name == 'heal_factor' and field_name == 'pctr' and value > 0:
            mutex = 'heal_factor_reduce_mutex'
        if not model.update(field_name, value, is_add, mutex, key):
            unsupported('unmodelled attribute modification')
        if (not math.isfinite(model.result) or name in ('atk_speed', 'max_health') and model.result <= 0
                or name == 'max_mana' and model.result < 0):
            unsupported('attribute value outside the supported consumer domain')
        return model

    def modify(self, hero, name, field_name, value, is_add=True, mutex=None, key=None,
               notify=True, trigger=True, equip=False, buff_id=None, owned_shield=False):
        kit = self.core.heroes.get(hero.guid)
        replacements = []
        has_before = kit is not None and bool(kit.hooks.get('ON_BEFORE_MODIFY_ATTR'))
        if has_before:
            self.core.publish(hero.guid, 'ON_BEFORE_MODIFY_ATTR', attr_name=name, attr_value=value,
                              field_name=field_name, is_add=is_add, is_equip=equip,
                              attr_list=replacements, buff_id=buff_id)
        changes = replacements or [dict(attr_name=name, attr_value=value, field_name=field_name, is_add=is_add)]
        for change in changes:
            attr, amount, field, add = (change[k] for k in ('attr_name', 'attr_value', 'field_name', 'is_add'))
            old = hero.attributes.effective(attr) if attr in hero.attributes.mods else (DEFAULTS[attr] or [0])[0]
            model = self.prepare(hero, attr, field, amount, add, mutex, key, trigger,
                                 owned_shield=owned_shield)
            hero.attributes.mods[attr] = model
            hero.attributes.codes[attr] = CODES[attr]
            self.combat.economy._sync_derived(hero)
            if trigger:
                self._trigger(hero, attr, old, model.result, equip)
            if notify:
                self.combat.economy.queue_mod(hero.guid, attr)
        if not has_before:
            self.core.publish(hero.guid, 'ON_AFTER_MODIFY_ATTR', attr_name=name, attr_value=value,
                              field_name=field_name, is_add=is_add, is_equip=equip)

    def _trigger(self, hero, name, old, new, equip):
        core, economy = self.core, self.combat.economy
        if name in ('abt_power', 'atk_damage'):
            core.publish(hero.guid, 'ON_SPECIAL_ATTR_CHANGE', event_attr=name, event_old_val=old, event_new_val=new)
        elif name == 'crit' and old != new:
            core.publish(hero.guid, 'ON_CRIT_VALUE_CHANGE', event_old_val=old, event_new_val=new)
        elif name in ('max_health', 'max_mana'):
            if old != new:
                core.publish(hero.guid, 'ON_MAX_HEALTH_CHANGE' if name == 'max_health' else 'ON_MAX_MANA_CHANGE',
                             event_old_val=old, event_new_val=new)
            value = hero.health if name == 'max_health' else hero.mana
            delta = value / old * new - value if equip else new - old if new > old else min(0, new - value)
            if delta:
                (economy.modify_health if name == 'max_health' else economy.modify_mana)(hero, delta)
        elif name == 'atk_speed':
            economy._rescale_attack_cooldown(hero, old, new)
            core.publish(hero.guid, 'ON_MOD_ATK_SPEED', event_caster=hero, event_lock_value=old, event_value=new)
        elif name == 'spell_distance':
            core.notify_spell_distances(hero.guid)
        elif name == 'speed':
            core.speed.set_speed(hero, new)
        elif name == 'control_reduce':
            core.effects.retime(hero, old, new)
        elif name == 'cd_reduce':
            kit = core.heroes.get(hero.guid)
            if kit is not None:
                for slot, spell_id in kit.slots.items():
                    if slot not in ('spl1', 'spl2', 'spl3', 'spl4', 'splp') and not slot.startswith('common'):
                        continue
                    left = max(0, kit.cooldowns.get(core.cooldown_key(spell_id), 0) - self.combat.tick)
                    if not left:
                        continue
                    base = core._cooldown_spell(kit, spell_id).proto.get('cooldown', 0)
                    reduced = core.max_cooldown(hero.guid, spell_id)
                    reduction = reduced - left * (1 - (new - old))
                    core.start_cooldown(hero.guid, spell_id, cooldown=base)
                    core.reduce_cooldown(hero.guid, spell_id, reduction)
            core.publish(hero.guid, 'ON_CD_REDUCE_CHANGE', old_val=old, new_val=new)
