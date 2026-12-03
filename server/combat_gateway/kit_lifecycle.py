"""Source neutral-clock charge transitions and parallel cast ownership."""
import math

from .building_entities import unit_ref
from .kit_effects import DATA as EFFECT_DATA


def unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


class KitLifecycle:
    def __init__(self, core):
        self.core = core

    def prepare(self, hero, spell):
        from .kit_core import E
        proto, kit = spell.proto, self.core.heroes[hero.guid]
        if any(getattr(hero, key, 1) != 1 for key in ('time_rate', 'time_scaling')):
            unsupported('cast lifecycle requires the neutral unit clock')
        if spell.parallel_type not in E['EParallelType'].values():
            unsupported('unknown parallel cast owner')
        if spell.parallel_type == E['EParallelType']['NORMAL'] and kit.cur_spell is None:
            unsupported('parallel cast requires its foreground owner')
        if spell.is_charge:
            if proto.get('spell_type') in (E['ESpellType']['SUMMONER'], E['ESpellType']['EQUIP']):
                unsupported('charge cooldown sharing requires C-SIGHT')
            if 'charge_speed' in proto:
                unsupported('charge speed requires the gated native variable-speed consumer')
            for key in ('charge_time', 'charge_need_time', 'charge_cancel_cd',
                        'rebuild_charge_cancel_cd', 'charge_cancel_cost'):
                value = proto.get(key, 0)
                if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                    unsupported('invalid charge timing or refund value')
            if spell.target_pos is not None:
                unsupported('charge release target geometry remains gated')
        template = self.template(spell, pre=spell.is_charge)
        if template:
            if str(template) not in EFFECT_DATA['templates'] or getattr(hero, 'cur_force_move', None):
                unsupported('casting immunity requires unported native/effect consumers')
            self.core.effects.validate(hero)

    @staticmethod
    def template(spell, pre=False):
        value = spell.proto.get('charge_immune_effect') if pre else spell.proto.get('casting_immune_effect')
        return 1 if not pre and value is None and spell.is_qwer else value

    def immunity(self, hero, spell, pre=False):
        template = self.template(spell, pre)
        if template:
            self.core.effects.add_immune(hero, spell.guid, template, spell, 100)
            spell.immune_temple_id = template

    def clear_immunity(self, hero, spell):
        if spell.immune_temple_id:
            self.core.effects.del_immune(hero, spell.guid)
            spell.immune_temple_id = None

    def start_charge(self, hero, spell):
        core, proto = self.core, spell.proto
        offset = core.combat.tick - spell.custom['first_cache_time'] if 'first_cache_time' in spell.custom else 0
        if hero.human:
            core._emit('NotifySpellChannelOffset', unit_ref(hero.guid), spell.slot, offset, recipient=hero.guid)
        duration = proto.get('charge_time', 0)
        if proto.get('charge_status'):
            from .kit_core import E
            core.add_buff(hero, E['EFixedBuffId']['GUIDE'], spell, duration)
        if duration:
            if proto.get('is_show_charge_bar', True):
                self.charge_bar(hero, duration, proto.get('charge_need_time', 0))
            core._later(core.combat.tick + duration + 300, lambda: self.end_precast(hero.guid, spell))

    def charge_bar(self, hero, duration, extra=0):
        if hero.human:
            self.core._emit('NotifySpellChannel', unit_ref(hero.guid), duration, 0, extra,
                            True, 0, recipient=hero.guid)

    def _current(self, guid):
        kit = self.core.heroes[guid]
        current = kit.cur_spell
        if (current is None or current.proto.get('is_exchange_parappel')) and kit.parallel_spell:
            current = kit.parallel_spell
        return current

    def cancel(self, guid, spell, restore_cd=False):
        from .kit_core import E, BREAK
        if spell.status != E['ESpellCastStatus']['PRE_CAST']:
            return False
        if spell.custom.get('auto_continue_charge_anim', False):
            return self.main(guid, spell)
        core, hero, proto = self.core, self.core.combat.heroes[guid], spell.proto
        if spell.start_cast_time:
            spell.final_charged_time = core.combat.tick - spell.start_cast_time
        key = 'rebuild_charge_cancel_cd' if restore_cd else 'charge_cancel_cd'
        cooldown = proto.get('cooldown', 0)
        core.start_cooldown(guid, spell.spell_id, cooldown=cooldown * (1 - proto.get(key, .5)))
        value = spell.custom.get('real_cost', 0) * proto.get('charge_cancel_cost', .5)
        _, field, _ = core.casting.cost_info(guid, spell)
        callback = {'mana': core.combat.economy.modify_mana,
                    'health': core.combat.economy.modify_health,
                    'resource': core.combat.economy.modify_resource}[field]
        callback(hero, value)
        if proto.get('is_show_charge_bar', True):
            self.charge_bar(hero, 0)
        if proto.get('charge_status'):
            core.del_buff(hero, E['EFixedBuffId']['GUIDE'])
        if hero.human:
            core._emit('NotifySpellCancelPreCast', spell.slot, recipient=guid)
        core.end(guid, BREAK['SPELL'], spell=spell)
        return True

    def main(self, guid, spell, target_pos=None):
        from .kit_core import E
        core, hero = self.core, self.core.combat.heroes[guid]
        if hero.is_dead or self._current(guid) is not spell or spell.status != E['ESpellCastStatus']['PRE_CAST']:
            return False
        if target_pos is not None or spell.proto.get('charge_add_distance'):
            unsupported('charge release target geometry remains gated')
        template = self.template(spell)
        if template:
            if str(template) not in EFFECT_DATA['templates'] or getattr(hero, 'cur_force_move', None):
                unsupported('main-cast immunity requires unported consumers')
            core.effects.validate(hero)
        if spell.proto.get('is_show_charge_bar', True):
            self.charge_bar(hero, 0)
        if spell.proto.get('charge_status'):
            core.del_buff(hero, E['EFixedBuffId']['GUIDE'])
        if spell.start_cast_time:
            spell.final_charged_time = core.combat.tick - spell.start_cast_time
        spell.status = E['ESpellCastStatus']['MAIN_CAST']
        self.clear_immunity(hero, spell)
        self.immunity(hero, spell)
        core._emit('NotifySpellMainCast', unit_ref(guid), spell.spell_id, None)
        callback = getattr(core._spell_module(spell), 'SpellMainCast', None)
        if callback is not None:
            callback(spell)
        core.start_cooldown(guid, spell.spell_id)

    def end_precast(self, guid, spell):
        from .kit_core import E
        if spell.status != E['ESpellCastStatus']['PRE_CAST']:
            return
        current = self.core.current_spell_id(guid, spell.spell_id)
        if current is None:
            unsupported('charge timeout lost its learned spell owner')
        spell.spell_id = current
        if spell.proto.get('charge_over_time_cast'):
            return self.main(guid, spell)
        return self.cancel(guid, spell)

    def charge_command(self, guid, slot, spell_id, charge_type, restore_cd, target_pos):
        from .kit_core import E
        current = self._current(guid)
        if (current is not None and current.status == E['ESpellCastStatus']['PRE_CAST']
                and self.core.current_spell_id(guid, current.spell_id) == spell_id):
            if charge_type == EFFECT_DATA['charge_types']['MAIN_CAST']:
                result = self.main(guid, current, target_pos)
                return 'main_cast' if result is not False else 'ignored_charge'
            self.cancel(guid, current, restore_cd)
            return 'cancelled_charge'
        cached = self.core.command_caches.get(guid)
        if cached is None or self.core.current_spell_id(guid, cached['spell_id']) != spell_id:
            return 'ignored_charge'
        if charge_type == EFFECT_DATA['charge_types']['CANCEL_CAST']:
            self.core.command_caches.pop(guid, None)
        else:
            self.cache(guid, slot, spell_id, charge_type, restore_cd, target_pos)
        return 'cached_charge'

    def cache(self, guid, slot, spell_id, charge_type, restore_cd, target_pos, custom=None):
        custom = dict(custom or {})
        custom.setdefault('first_cache_time', self.core.combat.tick)
        self.core.command_caches[guid] = dict(slot=slot, spell_id=spell_id,
            charge_type=charge_type, restore_cd=restore_cd, target_pos=target_pos, custom=custom)

    def can_break(self, spell, current, in_channel=False):
        from .kit_core import E
        callback = getattr(self.core._spell_module(spell), 'SpellCheckBreak', None)
        if callback is not None:
            answer = callback(spell, current, spell.target_pos is None)
            if answer is not None:
                return bool(answer)
        if current.status == E['ESpellCastStatus']['PRE_CAST']:
            return False
        if current.status == E['ESpellCastStatus']['POST_CAST']:
            return True
        if in_channel:
            return self.core.current_spell_id(current.caster_guid, current.spell_id) != spell.spell_id
        priority = lambda item: item.proto.get('cast_priority', 0 if item.is_normal_attack else 1)
        return priority(spell) > priority(current)

    def process_cache(self):
        from .kit_core import E
        for guid, command in list(self.core.command_caches.items()):
            kit, hero = self.core.heroes.get(guid), self.core.combat.heroes.get(guid)
            if hero is None or hero.is_dead:
                self.core.command_caches.pop(guid, None)
                continue
            if kit.cur_spell is not None and kit.cur_spell.status != E['ESpellCastStatus']['POST_CAST']:
                continue
            result = self.core.command(guid, command['slot'], command['target_pos'],
                charge_type=command['charge_type'], restore_cd=command['restore_cd'],
                custom=command['custom'], is_cache=True)
            if result == 'started' and self.core.command_caches.get(guid) is command:
                self.core.command_caches.pop(guid, None)

    def exchange(self, guid, mode):
        from .kit_core import E
        core, kit = self.core, self.core.heroes[guid]
        controls = core.animations.controls
        first, second = controls.pop((guid, 0), None), controls.pop((guid, 1), None)
        if first is not None:
            controls[guid, 1] = first
        if second is not None:
            controls[guid, 0] = second
        kit.cur_spell, kit.parallel_spell = kit.parallel_spell, kit.cur_spell
        if kit.parallel_spell is not None:
            kit.parallel_spell.parallel_type = E['EParallelType']['NORMAL']
        if kit.cur_spell is not None:
            kit.cur_spell.parallel_type = mode

    def promote(self, guid):
        from .kit_core import E, STATUS
        core, hero = self.core, self.core.combat.heroes[guid]
        self.exchange(guid, E['EParallelType']['NONE'])
        kit = core.heroes[guid]
        spell = kit.cur_spell
        control = core.animations.control(hero, spell)
        name, initial, rate = (control.name, control.time, control.rate)
        kit.parallel_spell = None
        old = core.animations.controls.get((guid, 1))
        if old is not None:
            old.stop()
        if name is not None:
            core.animations.play(hero, spell, name, initial, rate, release=False)
        hero.status = STATUS['SPELL']
        fusion, anim_type = spell.anim_info or (True, E['EAnimType']['FULL'])
        core._emit('NotifyPromoteParallelSpell', unit_ref(guid), spell.guid, spell.spell_id,
                   not spell.is_passive, name, initial, 1., fusion, anim_type)
