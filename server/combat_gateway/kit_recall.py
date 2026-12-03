"""Hand port of the existing bounded common_town_portal lifecycle."""
from .building_entities import unit_ref
from .kit_core import DATA, GOHOME, WELL_HEIGHTS, BREAK, _unsupported


class Recall:
    def __init__(self, core):
        self.core = core

    def SpellCheck(self, spell):
        hero = self.core.combat.heroes[spell.caster_guid]
        return not (getattr(hero, 'drive_move', False) or getattr(hero, 'server_model_height', 0))

    def SpellStart(self, spell):
        core = self.core
        hero, kit = core.combat.heroes[spell.caster_guid], core.heroes[spell.caster_guid]
        core._play_main_animation(hero, spell)
        sfx = spell.proto['loc_sfx'][0]
        if sfx.get('id') is None:
            _unsupported('recall sfx row')
        fx_guid = core.combat.guids.allocate()
        spell.fx[0] = fx_guid
        core._emit('NotifyCreateFxTypeBindBySpell', spell.spell_id, 0, fx_guid, unit_ref(hero.guid),
                   unit_ref(hero.guid), None, 10000, None)
        spell.custom['_recall_damage_callbacks'] = {
            event: core.event_subscribe(hero.guid, spell.guid, event, 0, self.OnTakeDamage)
            for event in ('ON_TAKE_DAMAGE', 'ON_TAKE_ADDITION_DAMAGE')}
        spell.custom['move_breaks_channel'] = True
        spell.custom['status'] = False
        channel = int(DATA['consts']['TOWN_CHANNEL_TIME'])
        core._enter_channel(hero, kit, spell, channel, 1008)
        core._emit('NotifyVisualSpellCode', unit_ref(hero.guid), spell.spell_id, spell.guid, 'InReturn',
                   True, ['is_return'], True, recipient=hero.guid)
        core.add_buff(hero, GOHOME, spell, channel)
        self._message(hero, spell, True)
        yield channel
        self._elapsed(hero, kit, spell)

    def _message(self, hero, spell, started):
        if spell.custom.get('status') == started:
            return
        spell.custom['status'] = started
        self.core._emit('NotifyTownPortalStatus', unit_ref(hero.guid), spell.guid, started, 1, None)

    def _elapsed(self, hero, kit, spell):
        self._message(hero, spell, False)
        if kit.cur_spell is spell:
            self.core.end(hero.guid, 0)
            # Captain has no return_end animation; its second-stage summon stays unported.
            if 'return_end' in DATA['animations']:
                _unsupported('return_end second stage is not ported')

    def OnTakeDamage(self, callback, target, arguments):
        core = self.core
        kit = core.heroes[target.guid]
        spell = kit.cur_spell
        if spell is None or spell.guid != callback.guid:
            return
        core.break_channel(target.guid, BREAK['ABNORMAL'])
        self._message(target, spell, False)

    def SpellChannelEnd(self, spell):
        core = self.core
        hero = core.combat.heroes[spell.caster_guid]
        if hero.is_dead:
            return
        from . import hero_lifecycle
        x, z = hero_lifecycle.well_position(hero.faction)
        core.teleport(hero, x, WELL_HEIGHTS[hero.faction], z, hero.orientation)
        core._emit('NotifyCreateFxTypeBindBySpell', spell.spell_id, 1, core.combat.guids.allocate(),
                   unit_ref(hero.guid), unit_ref(hero.guid), None, 0, None)
        self.SpellChannelBreak(spell)

    def SpellChannelBreak(self, spell):
        core = self.core
        hero = core.combat.heroes[spell.caster_guid]
        fx_guid = spell.fx.pop(0, None)
        if fx_guid is not None:
            core._emit('NotifyDestroyFxByGuid', fx_guid, False)
        self._message(hero, spell, False)
        return not hero.is_dead

    def SpellEnd(self, spell):
        core = self.core
        hero, kit = core.combat.heroes[spell.caster_guid], core.heroes[spell.caster_guid]
        core._emit('NotifyVisualSpellCode', unit_ref(hero.guid), spell.spell_id, spell.guid, 'InReturn',
                   True, ['is_return'], False, recipient=hero.guid)
        core.unsubscribe(kit, 'ON_TAKE_DAMAGE', spell.guid)
        core.unsubscribe(kit, 'ON_TAKE_ADDITION_DAMAGE', spell.guid)
        core.del_buff(hero, GOHOME)
