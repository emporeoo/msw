"""Source silence/control membership and native-independent casting immunity templates."""
from dataclasses import dataclass
import json
from pathlib import Path

from .building_entities import unit_ref

DATA = json.loads(Path(__file__).with_name('kit_effect_data.json').read_text(encoding='utf-8'))


def unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


@dataclass
class Effect:
    guid: int
    effect_name: str
    effect_value: object
    buff: object
    is_dispel_debuff: bool
    is_apply: bool = True


class KitEffects:
    def __init__(self, core):
        self.core = core

    def level(self, hero, name, minimum=1):
        kit = self.core.heroes[hero.guid]
        return any(DATA['templates'][str(template)].get(name, 0) >= minimum
                   for template in kit.immunes.values())

    def visible(self, hero, name):
        effects = self.core.heroes[hero.guid].effects.get(name, {})
        return any(not effect.is_dispel_debuff or not self.level(hero, name, 3)
                   for effect in effects.values())

    def _names(self, hero):
        return frozenset(name for name in self.core.heroes[hero.guid].effects if self.visible(hero, name))

    def validate(self, hero):
        from .kit_damage import KitDamage
        KitDamage(self.core)._hero(hero)
        raw = hero.active_combat_effects
        if (raw and not isinstance(raw, (set, frozenset, list, tuple))
                or hero.guid not in self.core.heroes or frozenset(raw or ()) != self._names(hero)):
            unsupported('control effects require their source buff owners')
        kit = self.core.heroes[hero.guid]
        if getattr(hero, 'active_effect_name', None) not in (None, 'silence'):
            unsupported('unported active control priority')
        for name, records in kit.effects.items():
            if name != 'silence':
                unsupported('unported source effect handler')
            for guid, effect in records.items():
                buff = effect.buff
                if (not effect.is_apply or effect.guid != guid or effect.effect_name != name
                        or buff is None or kit.buffs.get(buff.buff_id) is not buff
                        or effect not in buff.effects):
                    unsupported('control effect lost its source buff owner')

    def _sync(self, hero):
        hero.active_combat_effects = self._names(hero)

    def prepare(self, hero, proto, caster):
        if any(row.get('name') == 'silence' for row in proto.get('effect', ())):
            self.validate(hero)
            if (proto.get('max_amount', 1) != 1
                    or getattr(hero, 'active_effect_name', None) not in (None, 'silence')
                    or any(getattr(unit, field, None) for unit in (hero, caster)
                           for field in ('leave_combat_anim_info', 'leave_combat_anim_trigger'))):
                unsupported('control effect requires single ownership and unregistered leave-combat animations')

    def reduce_duration(self, hero, caster, spell, left, maximum, ignore):
        from .kit_damage import attribute
        if ignore or spell is not None and caster.faction == hero.faction:
            return left, maximum
        ratio = attribute(hero, 'control_reduce')
        if ratio == 1:
            return left, maximum
        return (max(left * ratio, 1) if left else left,
                max(maximum * ratio, 1) if maximum else maximum)

    def longest(self, hero, name):
        effects = self.core.heroes[hero.guid].effects.get(name, {}).values()
        longest, left = None, 0
        for effect in effects:
            if not effect.buff:
                continue
            if not effect.buff.expire:
                return effect
            remaining = effect.buff.expire - self.core.combat.tick
            if remaining > left:
                longest, left = effect, remaining
        return longest

    def retime(self, hero, old, new):
        if old == 0:
            return
        core, kit = self.core, self.core.heroes[hero.guid]
        for buff in list(kit.buffs.values()):
            if not buff.effects or buff.ignore_control_reduce:
                continue
            left = (buff.expire or 0) - core.combat.tick
            if left <= 0:
                continue
            ratio = new / old
            duration = left * ratio
            buff.max_duration *= ratio
            if duration <= 0:
                core.del_buff(hero, buff.buff_id, buff.guid)
            else:
                core._reset_buff_timers(hero, buff, duration)
                buff.max_duration = buff.max_duration_origin
                core._notify_buff_duration(hero, buff)
        name = getattr(hero, 'active_effect_name', None)
        effect = self.longest(hero, name)
        if name and effect is not None:
            buff = effect.buff
            left = (buff.expire or 0) - core.combat.tick
            core._publish_source_event(hero.guid, 'ON_MODIFY_EFFECT_DURATION',
                left_duration=left, event_effect_name=name, event_effect_val=effect.effect_value)
            core._emit('NotifyModifyEffectDuration', unit_ref(hero.guid), name, left, buff.max_duration, True)

    def can_add(self, hero, proto, spell, duration):
        if not proto.get('is_debuff'):
            return True
        proxies = []
        self.core._publish_source_event(hero.guid, 'ON_BEFORE_DEBUFF', event_spell=spell,
            event_buff_id=proto['_id'], event_effects=proto.get('effect'),
            event_proxy_list=proxies, event_proto_max_duration=duration)
        if proxies:
            return False
        if hero.is_dead and proto.get('max_duration', 0) > 0 and not proto.get('force_reserve_on_died', False):
            return False
        if hero.invincible:
            return False
        if proto.get('can_clear', True):
            for row in proto.get('effect', ()):
                if self.level(hero, row['name'], 3):
                    self.core._publish_source_event(hero.guid, 'ON_IMMUNE_EFFECT',
                        event_effect_name=row['name'], event_buff_id=proto['_id'],
                        event_duration=duration, event_spell=spell)
                    return False
        return True

    def _enter_combat(self, hero, reason):
        tick = self.core.combat.tick
        setattr(hero, 'last_%s_damage_tick' % reason, tick)
        if hero.enter_combat_status:
            return
        hero.enter_combat_status = True
        hero.last_enter_combat_tick = tick
        self.core.publish(hero.guid, 'ON_SWITCH_COMBAT_STATUS', event_is_enter=True)
        hero.combat_status_detail.append((True, tick))

    def apply(self, hero, buff, row, spell):
        core, kit = self.core, self.core.heroes[hero.guid]
        name = row['name']
        first = not self.visible(hero, name)
        proto = DATA['buffs'].get(str(buff.buff_id))
        if proto is None:
            from .kit_core import BUFFS
            proto = BUFFS[buff.buff_id]
        dispel = bool(proto.get('is_debuff') and proto.get('can_clear', True))
        effect = Effect(core.combat.guids.allocate(), name, row.get('value'), buff, dispel)
        buff.effects.append(effect)
        kit.effects.setdefault(name, {})[effect.guid] = effect
        self._sync(hero)
        core._publish_source_event(hero.guid, 'ON_APPLY_EFFECT', event_effect=effect)
        if not effect.is_apply:
            return
        if proto.get('is_debuff'):
            caster = core.combat.heroes[buff.caster]
            hero.be_controlled_time_detail[name] = hero.be_controlled_time_detail.get(name, 0) + buff.max_duration
            self._enter_combat(hero, 'take')
            caster.control_time_detail[name] = caster.control_time_detail.get(name, 0) + buff.max_duration
            self._enter_combat(caster, 'make')
        if first:
            self._add_action(hero, effect, spell)
        if kit.cur_spell is not None and (not self.level(hero, name)
                or DATA['priority'].get(name, {}).get('break_spell', False)):
            self._interrupt(hero)

    def _interrupt(self, hero):
        from .kit_core import BREAK
        core, kit = self.core, self.core.heroes[hero.guid]
        core.force_break(hero.guid, BREAK['ABNORMAL'])
        core.command_caches.pop(hero.guid, None)

    def _add_action(self, hero, effect, spell):
        core, buff = self.core, effect.buff
        if self.level(hero, effect.effect_name, 2):
            core._publish_source_event(hero.guid, 'ON_IMMUNE_EFFECT', event_buff=buff,
                event_spell=spell, event_effect_name=effect.effect_name, event_duration=buff.max_duration)
            return
        hero.active_effect_name = effect.effect_name
        core._publish_source_event(hero.guid, 'ON_ADDED_EFFECT', event_buff=buff,
            event_spell=spell, event_effect_name=effect.effect_name, event_effect_val=effect.effect_value)
        if spell is not None:
            core._publish_source_event(buff.caster, 'ON_MAKE_EFFECT', event_spell=spell,
                event_effect=effect, event_target=hero)
        core.command_caches.pop(hero.guid, None)
        from .kit_core import BUFFS
        core._emit('NotifyAddEffectAction', unit_ref(hero.guid), effect.effect_name,
            (buff.expire or 0) - core.combat.tick, buff.max_duration, effect.is_dispel_debuff,
            effect.effect_value, buff.guid, BUFFS[buff.buff_id].get('show_combat_text', True))

    def remove(self, hero, buff):
        core, kit = self.core, self.core.heroes[hero.guid]
        for effect in list(buff.effects):
            if not effect.is_apply:
                continue
            effect.is_apply = False
            records = kit.effects.get(effect.effect_name, {})
            records.pop(effect.guid, None)
            if not records:
                kit.effects.pop(effect.effect_name, None)
            self._sync(hero)
            if not self.visible(hero, effect.effect_name):
                core._emit('NotifyDelEffectAction', unit_ref(hero.guid), effect.effect_name)
                if getattr(hero, 'active_effect_name', None) == effect.effect_name:
                    hero.active_effect_name = None
                core._publish_source_event(hero.guid, 'ON_DELETED_EFFECT',
                    event_effect=effect, event_effect_name=effect.effect_name)
            effect.buff = None
        buff.effects.clear()

    def damage_supported(self, unit):
        if not unit.active_combat_effects:
            return True
        self.validate(unit)
        return True

    def add_immune(self, hero, key, template, spell=None, duration=0):
        self.validate(hero)
        if str(template) not in DATA['templates'] or getattr(hero, 'cur_force_move', None):
            unsupported('immunity template requires unported native/effect consumers')
        kit = self.core.heroes[hero.guid]
        if key in kit.immunes:
            return
        if not key:
            unsupported('immunity requires a nonzero owner key')
        before = {name: self.visible(hero, name) for name in kit.effects}
        previous = {name: self.level(hero, name, 3) for name in kit.effects}
        kit.immunes[key] = template
        self._sync(hero)
        self.core._emit('NotifyAddImmune', unit_ref(hero.guid), key, template)
        for buff in list(kit.buffs.values()):
            if any(effect.is_dispel_debuff and not previous.get(effect.effect_name, False)
                   and self.level(hero, effect.effect_name, 3) for effect in buff.effects):
                self.core.del_buff(hero, buff.buff_id, buff.guid)
        hero.active_effect_name = None
        for name, visible in before.items():
            if visible and not self.visible(hero, name):
                self.core._emit('NotifyDelEffectAction', unit_ref(hero.guid), name)

    def del_immune(self, hero, key):
        kit = self.core.heroes[hero.guid]
        if key not in kit.immunes:
            return
        before = {name: self.visible(hero, name) for name in kit.effects}
        del kit.immunes[key]
        self._sync(hero)
        self.core._emit('NotifyDelImmune', unit_ref(hero.guid), key)
        hero.active_effect_name = None
        for name, visible in before.items():
            if not visible and self.visible(hero, name):
                effect = self.longest(hero, name)
                if effect is not None:
                    self._add_action(hero, effect, effect.buff.spell)
