"""7K-1A source FastCastSpell/CastPassiveSpellInborn plus the common_lv_up and Captain passive modules.

Hand port of recovered ``spell_system.FastCastSpell``/``CastPassiveSpellInborn``/``CheckSpellCaster``,
``gcore/spells/common_lv_up.py``, ``meiguoduizhang_passive.py`` and ``meiguoduizhang_shield_util.py``.
Pinned by analysis/phase7k1a-shared-core/inborn_source_k1a.py. Inborn activation refuses unless every
inborn passive module is ported; Captain's 10018 home_speed_refresh still needs C-TRIGGER (unit trigger,
7K-1B) and damping buff 100024. Reconstructed source behaviour; original dedicated-server parity is unknown.
"""
import json
import logging
from pathlib import Path

from .building_entities import unit_ref
from .kit_core import BUFFS, E, SPELLS, Spell, _unsupported

DATA = json.loads(Path(__file__).with_name('kit_inborn_data.json').read_text(encoding='utf-8'))
INBORN_SPELLS = {int(k): v for k, v in DATA['spells'].items()}
LEVEL_UP = DATA['common_lv_up']
PASSIVE = DATA['captain_passive']
SHIELD = DATA['shield_util']
FIXED = DATA['fixed_spell_ids']
LOG = logging.getLogger(__name__)


def _range_index(rows, value):
    """``both.range_dict.RangeDict`` lookup for literal inclusive ``add(lo, hi, value)`` rows."""
    for low, high, index in rows:
        if low <= value <= high:
            return index
    _unsupported('range dictionary has no row for %s' % value)


class ShieldUtil:
    """``meiguoduizhang_shield_util``; weapon state lives here, not on the shared hero record."""

    def __init__(self, core):
        self.core = core
        self.weapon_status = {}

    def HasShield(self, unit):
        status = self.weapon_status.get((unit.guid, 0))
        return True if status is None else status

    def SetHasShield(self, unit, flag):
        if flag:
            # Refuse known shield-back preconditions before the weapon state and notify change.
            for callback in self.core.heroes[unit.guid].hooks.get(SHIELD['EVENT_ON_SHIELD_BACK'], {}).values():
                owner = getattr(getattr(callback, 'func', None), '__self__', None)
                if isinstance(owner, CaptainPassive):
                    owner.precheck_shield_back(callback.kwargs['cb_spell'])
        self.SetWeaponVisible(unit, 0, flag)
        self.core.publish(unit.guid, SHIELD['EVENT_ON_SHIELD_BACK' if flag else 'EVENT_ON_SHIELD_GO'])

    def SetWeaponVisible(self, unit, weapon_id, visible):
        """``Action_SetWeaponVisible`` -> ``SetUnitWeaponVisible`` -> ``unitSetWeaponVisible``."""
        if type(weapon_id) is not int or type(visible) is not bool:
            _unsupported('weapon visibility requires an integer id and boolean flag')
        self.weapon_status[unit.guid, weapon_id] = visible
        self.core.publish(unit.guid, 'ON_SET_WEAPON_VISIBLE', event_weapon_id=weapon_id, event_visible=visible)
        self.core._emit('NotifySetWeaponVisible', unit_ref(unit.guid), weapon_id, visible)

    def SwitchAtkByIndex(self, caster, atk_index):
        """``SwitchAtkByIndex``: switch ``atk1`` to chain index ``atk_index``."""
        if type(atk_index) is not int or atk_index < 0:
            _unsupported('atk1 switch index must be a non-negative integer')
        switch_index = self.core.inborn.switch_index(caster.guid, 'atk1')
        if switch_index == atk_index:
            return
        self.core.switching.switch_atk(caster.guid, atk_index - switch_index)


class CommonLevelUp:
    """``common_lv_up``: level-up buff 100130 that a non-soldier hit removes."""

    def __init__(self, core):
        self.core = core

    def SpellStart(self, spell):
        inborn = self.core.inborn
        if inborn.has_learned(spell.caster_guid, FIXED['XF_SPELL_ID']) or inborn.has_learned(
                spell.caster_guid, FIXED['BMXF_SPELL_ID']):
            return
        self.core.event_subscribe(spell.caster_guid, spell.guid, 'ON_UNIT_LV_UP', 0, self.OnLevelUp, cb_spell=spell)

    def OnLevelUp(self, cb, unit, arg_dict):
        # ``spell_comp`` initialises ``force_upgrade`` False; only xifu's combine upgrade sets it.
        if getattr(unit, 'force_upgrade', False):
            return
        spell = arg_dict['cb_spell']
        caster = self.core.combat.heroes[spell.caster_guid]
        if caster.level > LEVEL_UP['LVUP_CURE_LIMIT_LEVEL']:
            return
        buff = self.core.inborn.add_buff_by_index(caster, spell, 0)
        if not buff:
            return
        buff.on_del_callback = self.OnDelCallback
        buff.on_del_callbackargs = (buff,)
        self.core.event_subscribe(caster.guid, buff.guid, 'ON_TAKE_DAMAGE', 0, self.OnTakeDamage, cb_spell=spell)
        spell.custom[LEVEL_UP['LEVEL_UP_SPELL']] = True

    def OnDelCallback(self, buff):
        self.core.event_unsubscribe(buff.caster, 'ON_TAKE_DAMAGE', buff.guid)

    def OnTakeDamage(self, cb, target, arg_dict):
        spell = arg_dict['cb_spell']
        attacker = arg_dict['event_caster']
        if attacker.unit_type == E['EUnitType']['SOLDIER']:
            return
        self.core.inborn.del_buff_by_index(target, spell, 0)


class CaptainPassive:
    """``meiguoduizhang_passive``: shield go/back buffs and the powered spl2 switch."""

    def __init__(self, core):
        self.core = core

    def SpellStart(self, spell):
        core = self.core
        core.event_subscribe(spell.caster_guid, spell.guid, SHIELD['EVENT_ON_SHIELD_GO'], 0,
                             self._OnSheildGo, cb_spell=spell)
        core.event_subscribe(spell.caster_guid, spell.guid, SHIELD['EVENT_ON_SHIELD_BACK'], 0,
                             self._OnShieldBack, cb_spell=spell)

    def SpellClear(self, spell):
        self.core.event_unsubscribe(spell.caster_guid, SHIELD['EVENT_ON_SHIELD_GO'], spell.guid)
        self.core.event_unsubscribe(spell.caster_guid, SHIELD['EVENT_ON_SHIELD_BACK'], spell.guid)

    def _OnSheildGo(self, ecb, _, arg_dict):
        core = self.core
        spell = arg_dict['cb_spell']
        caster = core.combat.heroes[spell.caster_guid]
        # SetHasShield refuses first: the atk1 switch below is not ported.
        core.inborn.add_buff_by_index(caster, spell, PASSIVE['INDEX_SPEED_BUFF'])
        core.inborn.add_buff_by_index(caster, spell, PASSIVE['INDEX_EFFECT_BUFF'])
        core.inborn.add_buff_by_index(caster, spell, PASSIVE['INDEX_SHIELD_GO_BUFF'])
        if core.inborn.switch_index(caster.guid, 'atk1') != SHIELD['SPECIAL_ATI_INDEX']:
            core.inborn.shield.SwitchAtkByIndex(caster, SHIELD['SPECIAL_ATI_INDEX'])
            core.event_subscribe(caster.guid, spell.guid, 'ON_SWITCH_SPELL', 0, self._OnSwitchSpell, cb_spell=spell)

    def _OnSwitchSpell(self, ecb, _, arg_dict):
        core = self.core
        spell = arg_dict['cb_spell']
        if arg_dict['event_spell_slot'] != 'atk1':
            return
        caster = core.combat.heroes[spell.caster_guid]
        if core.inborn.switch_index(caster.guid, 'atk1') == SHIELD['SPECIAL_ATI_INDEX']:
            return
        core.event_unsubscribe(caster.guid, 'ON_SWITCH_SPELL', spell.guid)
        core.inborn.del_buff_by_index(caster, spell, PASSIVE['INDEX_SPEED_BUFF'])
        core.inborn.del_buff_by_index(caster, spell, PASSIVE['INDEX_EFFECT_BUFF'])

    def precheck_shield_back(self, spell):
        """Side-effect-free refusals that ``_OnShieldBack`` would otherwise raise after state changes."""
        core = self.core
        caster = core.combat.heroes[spell.caster_guid]
        core._buff_clock(caster)
        index = _range_index(PASSIVE['INDEX_SHIELD_BUFF_DICT'], caster.level)
        if not 0 <= index < len(spell.proto['buff_id']):
            _unsupported('shield buff index %s is outside the spell proto' % index)
        buff_id = spell.proto['buff_id'][index]
        if buff_id not in BUFFS:
            _unsupported('buff %s has no pinned proto' % buff_id)
        if core.inborn.has_learned_slot(caster, 'spl2'):
            core.switching._owner(caster.guid, 'spl2')

    def _OnShieldBack(self, ecb, _, arg_dict):
        core = self.core
        spell = arg_dict['cb_spell']
        caster = core.combat.heroes[spell.caster_guid]
        index = _range_index(PASSIVE['INDEX_SHIELD_BUFF_DICT'], caster.level)
        core.inborn.add_buff_by_index(caster, spell, index)
        self._SwitchSpel2(spell)

    def _SwitchSpel2(self, spell):
        core = self.core
        caster = core.combat.heroes[spell.caster_guid]
        if not core.inborn.has_learned_slot(caster, 'spl2'):
            return
        if core.switching.has_switched(caster.guid, 'spl2'):
            core.switching.switch(caster.guid, 'spl2')
        if core.switching.has_switched(caster.guid, 'spl2'):
            LOG.error('switch spell fail unit=%s', caster.guid)
            return
        if not core.switching.switch(caster.guid, 'spl2'):
            return
        core.inborn.set_ui_spell_powered(caster, 'spl2', True, PASSIVE['UI_SFX_INDEX'])
        core.event_subscribe(caster.guid, PASSIVE['EVENT_ID_SPL2'], 'ON_SWITCH_SPELL', 0,
                             self._OnSwitchSpl2Back, cb_spell=spell)

    def _OnSwitchSpl2Back(self, ecb, _, arg_dict):
        core = self.core
        spell = arg_dict['cb_spell']
        caster = core.combat.heroes[spell.caster_guid]
        if core.switching.has_switched(caster.guid, 'spl2'):
            return
        core.inborn.set_ui_spell_powered(caster, 'spl2', False, PASSIVE['UI_SFX_INDEX'])
        core.event_unsubscribe(caster.guid, 'ON_SWITCH_SPELL', PASSIVE['EVENT_ID_SPL2'])


class KitInborn:
    """Learned inborn passive spells and the source ``FastCastSpell`` entry."""

    def __init__(self, core):
        self.core = core
        self.shield = ShieldUtil(core)
        self.modules = {'common_lv_up': CommonLevelUp(core), 'meiguoduizhang_passive': CaptainPassive(core)}
        self.spells = {}
        self.slot_power = {}

    # -- learned spell registry ----------------------------------------------

    def _learned(self, guid):
        hero = self.core.combat.heroes.get(guid)
        if hero is None or guid not in self.core.heroes:
            _unsupported('inborn passives require a registered kit hero')
        row = DATA['heroes'].get(str(hero.unit_id))
        if row is None:
            _unsupported('hero %s has no pinned learned-spell sequence' % hero.unit_id)
        return hero, row

    def has_learned(self, guid, spell_id):
        """``spellHasLearnSpellId`` over the pinned source learning sequence."""
        _, row = self._learned(guid)
        return any(entry[0] == spell_id for entry in row['learned'])

    def has_learned_slot(self, hero, slot):
        """``spellHasLearnSpellSlot``; this unit is never 1057 and summoner slots are not asked."""
        if slot.startswith('summoner'):
            _unsupported('summoner slot learning query is not ported')
        return hero.spell_lv_dict.get(slot, 0) > 0

    def switch_index(self, guid, slot):
        """``spellGetSwitchIndex(slot)``: the length of the slot's switch record.

        ``atk1`` records now exist because ``KitSwitching.switch_atk`` maintains them, so
        this reports the real chain depth for both QWER slots and ``atk1``.
        """
        return len(self.core.switching.records.get((guid, slot), ()))

    def learned_spell(self, guid, spell_id):
        """The persistent learned ``Spell`` for one pinned inborn-capable row."""
        _, row = self._learned(guid)
        entry = next((entry for entry in row['learned'] if entry[0] == spell_id), None)
        if entry is None:
            _unsupported('spell %s is not learned by this hero' % spell_id)
        key = guid, spell_id
        if key not in self.spells:
            if spell_id not in SPELLS or SPELLS[spell_id].get('code') != INBORN_SPELLS[spell_id]['code']:
                _unsupported('learned spell %s has no pinned source row' % spell_id)
            # Source allocates learned GUIDs during InitUnitSpellComp; no allocation-order claim.
            self.spells[key] = Spell(spell_id, entry[1], self.core.combat.guids.allocate(), caster_guid=guid)
        return self.spells[key]

    # -- actions ----------------------------------------------------------------

    def add_buff_by_index(self, unit, spell, index, duration=0, amount=1):
        """``Action_AddBuffByIndex`` with the proto's ordered ``buff_id`` list."""
        if not spell or not unit:
            return None
        buff_id = spell.proto['buff_id'][index]
        if buff_id not in BUFFS:
            _unsupported('buff %s has no pinned proto' % buff_id)
        return self.core.add_buff(unit, buff_id, spell, duration, amount)

    def del_buff_by_index(self, unit, spell, index):
        """``Action_DelBuffByIndex`` -> ``DelBuffById``."""
        if not spell or not unit or not spell.proto:
            return
        self.core.del_buff(unit, spell.proto['buff_id'][index])

    def set_ui_spell_powered(self, hero, slot, is_powered, fx_type=0, force_add=False):
        """``Action_SetUISpellPowered``: private slot state plus a NotifyOne to the actor."""
        if not hero.human:
            return
        self.slot_power.setdefault(hero.guid, {})[slot] = (is_powered, fx_type, force_add)
        self.core._emit('NotifyUISpellPowered', slot, is_powered, fx_type, force_add, recipient=hero.guid)

    # -- casting ----------------------------------------------------------------

    def _module(self, spell):
        module = self.modules.get(INBORN_SPELLS[spell.spell_id]['code'])
        if module is None:
            _unsupported('inborn passive %s module is not ported' % spell.spell_id)
        spell.spell_module = module
        return module

    def check_caster(self, spell, ignore_death=False, check_cur_spell=True, check_forbid=True):
        """``CheckSpellCaster`` for the zero-cost inborn rows (no autocard, cooldown or SpellCheck)."""
        core = self.core
        hero, kit = core.combat.heroes[spell.caster_guid], core.heroes[spell.caster_guid]
        if not ignore_death and hero.is_dead:
            return False
        current = kit.cur_spell
        if (check_cur_spell and not spell.proto.get('parallel') and current is not None
                and current.status != E['ESpellCastStatus']['POST_CAST']):
            if current.is_charge and current.spell_id == spell.spell_id:
                _unsupported('charged PRE_CAST command recheck is not ported')
            return False
        if check_forbid and core.casting.is_forbidden(hero.guid, spell):
            return False
        if spell.slot in kit.amounts and 'cooldown_amount' in spell.proto and kit.amounts[spell.slot] <= 0:
            return False
        if kit.cooldowns.get(core.cooldown_key(spell.spell_id), 0) > core.combat.tick:
            return False
        if 'cost_value' in spell.proto:
            _unsupported('inborn spell cost is not ported')
        if getattr(spell.spell_module, 'SpellCheck', None) is not None:
            _unsupported('inborn SpellCheck is not ported')
        return True

    def fast_cast(self, spell, ignore_death=False, check_cur_spell=True, ignore_check=False, ignore_forbid=False):
        """``FastCastSpell`` for a learned passive spell."""
        core = self.core
        self._module(spell)
        hero = core.combat.heroes[spell.caster_guid]
        proto = spell.proto
        if not spell.is_passive:
            _unsupported('active FastCastSpell is not ported')
        if proto.get('is_visual_spell') or proto.get('casting_immune_effect'):
            _unsupported('visual or casting-immune FastCastSpell is not ported')
        if not ignore_check and not self.check_caster(spell, ignore_death=ignore_death,
                                                      check_cur_spell=check_cur_spell,
                                                      check_forbid=not ignore_forbid):
            return False
        spell.start_cast_time = core.combat.tick
        core.coroutines.call(spell.spell_module.SpellStart, spell)
        core.publish(hero.guid, 'ON_SPELL_END', event_spell=spell)
        core.statistic_cast(hero, spell)
        # Source then calls ``aiProcessGoal`` for AI casters; kit heroes are human only.
        return True

    def cast_inborn(self, guid, check_cur_spell=True):
        """``CastPassiveSpellInborn`` over the pinned learned sequence; every module must be ported."""
        from .combat_damage import UnsupportedCombat
        hero, row = self._learned(guid)
        for entry in row['learned']:
            levelable = entry[1] in hero.spell_lv_dict
            if levelable != entry[2]:
                _unsupported('learned slot levelability differs from the pinned source sequence')
        inborn = [entry for entry in row['learned']
                  if INBORN_SPELLS[entry[0]]['passive'] and entry[1] not in hero.spell_lv_dict]
        if [entry[0] for entry in inborn] != row['inborn']:
            _unsupported('inborn passive set differs from the pinned source sequence')
        missing = [entry[0] for entry in inborn if INBORN_SPELLS[entry[0]]['code'] not in self.modules]
        if missing:
            _unsupported('inborn passives %s are not ported' % missing)
        for entry in inborn:
            if entry[0] not in SPELLS or SPELLS[entry[0]].get('code') != INBORN_SPELLS[entry[0]]['code']:
                _unsupported('learned spell %s has no pinned source row' % entry[0])
            # ``is_forbidden`` is pure; a tile-dependent refusal must precede every start.
            self.core.casting.is_forbidden(guid, Spell(entry[0], entry[1], 0, caster_guid=guid))
        results = {}
        for entry in inborn:
            spell = self.learned_spell(guid, entry[0])
            try:
                results[entry[0]] = self.fast_cast(spell, check_cur_spell=check_cur_spell)
            except UnsupportedCombat:
                raise
            except Exception:
                LOG.exception('[FastCastSpell]cast passive spell failed! spell: %s', entry[0])
                results[entry[0]] = None
        return results

    def clear(self, guid, spell_id):
        """``SpellClear`` for a learned passive (the source calls it when the spell is released)."""
        spell = self.spells.pop((guid, spell_id), None)
        if spell is None:
            return
        callback = getattr(self._module(spell), 'SpellClear', None)
        if callback is not None:
            callback(spell)

    def close(self):
        self.spells.clear()
        self.slot_power.clear()
        self.shield.weapon_status.clear()
