"""Source spell forbid tokens and resource-cost services for the shared cast entry."""
import math

from .building_entities import unit_ref
from .hero_select import notify_frame
from .kit_core import DATA, E, _unsupported
from .match_economy import OPCODES


class KitCasting:
    def __init__(self, core):
        self.core = core
        self.combat = core.combat

    def set_forbid(self, guid, key, duration=None, token=None, notify=True):
        hero, kit = self.combat.heroes[guid], self.core.heroes[guid]
        if duration:
            if (type(duration) not in (int, float) or not math.isfinite(duration) or duration < 0
                    or getattr(hero, 'time_scaling', 1) != 1 or getattr(hero, 'time_rate', 1) != 1):
                _unsupported('spell forbid timer requires the neutral unit clock')
        token = token or self.combat.guids.allocate()
        kit.forbids.setdefault(key, set()).add(token)
        if hero.human and notify:
            self.core._emit('NotifySpellForbid', unit_ref(guid), key, token, recipient=guid)
        if duration:
            self.core._later(self.combat.tick + duration, lambda: self.cancel_forbid(guid, key, token))
        return token

    def cancel_forbid(self, guid, key, token=None):
        kit = self.core.heroes[guid]
        if not token:
            kit.forbids.pop(key, None)
        else:
            tokens = kit.forbids.get(key)
            if tokens is not None:
                tokens.discard(token)
                if not tokens:
                    kit.forbids.pop(key, None)
        if self.combat.heroes[guid].human:
            self.core._emit('NotifyCancelSpellForbid', unit_ref(guid), key, token, recipient=guid)

    def is_forbidden(self, guid, spell):
        forbidden = self.core.heroes[guid].forbids
        if None in forbidden:
            return True
        proto = spell.proto
        if proto.get('cannot_forbid'):
            # ``GetParentTileId(guid) == 0`` returns False. The getter is a pure read, so its
            # value is unobservable whenever the non-root path also returns False.
            if self._forbidden_after_exemption(guid, spell):
                _unsupported('cannot_forbid exemption requires parent-tile evidence')
            return False
        return self._forbidden_after_exemption(guid, spell)

    def _forbidden_after_exemption(self, guid, spell):
        forbidden = self.core.heroes[guid].forbids
        proto = spell.proto
        if 'cannot_forbid2' in proto:
            return False
        if ('extra' in forbidden and spell.slot and spell.slot.startswith('extra')
                or 'equip' in forbidden and proto.get('spell_type') == E['ESpellType']['EQUIP'] and proto.get('active', True)
                or 'summoner' in forbidden and spell.slot and spell.slot.startswith('summoner')):
            return True
        if spell.slot in forbidden or spell.spell_id in forbidden:
            return True
        return not self.check_buff(guid, spell)

    def check_buff(self, guid, spell):
        """spellCheckBuff and source buffCanNormalAttack/buffCanCastSpell eligibility."""
        hero, kit = self.combat.heroes[guid], self.core.heroes[guid]
        proto = spell.proto
        if ('charge_immune_effect' in proto and kit.cur_spell is not None
                and kit.cur_spell.spell_id == spell.spell_id):
            return True
        if proto.get('cannot_forbid'):
            return True
        data = DATA['effect_eligibility']
        effects = hero.active_combat_effects
        if not effects:
            effects = frozenset()
        elif (not isinstance(effects, (set, frozenset, tuple, list))
                or any(not isinstance(name, str) or name not in data['names'] for name in effects)):
            _unsupported('casting needs named source buff effects')
        else:
            effects = frozenset(effects)
        if spell.is_normal_attack:
            if 'no_attack' in effects:
                return False
            if getattr(hero, 'active_effect_name', None) == 'taunt':
                return True
            return not effects.intersection(data['flags']['cannot_normal_attack'])
        if proto.get('is_spell_check_immune', False):
            template_id = proto.get('casting_immune_effect')
            if not template_id:
                return True
            template = data['immune_template_effects'].get(str(template_id))
            if template is None:
                _unsupported('unmodelled cast immunity template')
            return all(name not in effects or name in template for name in data['check_immune_effects'])
        return not effects.intersection(data['flags']['cannot_cast_spell'])

    def cost_info(self, guid, spell):
        cost = self.core.heroes[guid].costs.get(spell.spell_id, spell.proto.get('cost_value', 0))
        if type(cost) not in (int, float) or not math.isfinite(cost):
            _unsupported('nonfinite spell cost')
        kind = spell.proto.get('cost_type', E['ECostType']['MANA'])
        field = 'mana' if kind == E['ECostType']['MANA'] else 'health' if kind == E['ECostType']['HEALTH'] else 'resource'
        return cost, field, 0 < cost < 1

    def set_cost(self, guid, spell_id, cost):
        if type(cost) not in (int, float) or not math.isfinite(cost):
            _unsupported('nonfinite spell cost')
        kit = self.core.heroes[guid]
        if spell_id in kit.slots.values() or spell_id in kit.switches:
            kit.costs[spell_id] = cost
        if self.combat.heroes[guid].human:
            self.core._emit('NotifySetSpellCost', unit_ref(guid), spell_id, cost, recipient=guid)

    def check_resource(self, guid, spell):
        hero = self.combat.heroes[guid]
        cost, field, percentage = self.cost_info(guid, spell)
        if percentage or getattr(hero, 'spell_non_cost', False):
            return True
        return cost < hero.health if field == 'health' else cost <= getattr(hero, field)

    def prepare_cost(self, guid, spell):
        self.cost_info(guid, spell)

    def consume_cost(self, guid, spell, cost=None, notify=False):
        self.prepare_cost(guid, spell)
        hero = self.combat.heroes[guid]
        if (getattr(self.combat, 'is_wtf', False) or getattr(hero, 'spell_non_cost', False)
                or getattr(hero, 'debug_spell_wtf', False)):
            return 0
        value, field, percentage = self.cost_info(guid, spell)
        if cost is None:
            value = getattr(hero, field) * value if percentage else value
            spell.custom['real_cost'] = value
        else:
            if type(cost) not in (int, float) or not math.isfinite(cost):
                _unsupported('nonfinite spell cost')
            value = cost
        setattr(hero, field, getattr(hero, field) - value)
        arguments = (dict(event_cost_spell=spell, event_cost_value=value) if field == 'mana'
                     else dict(cost_spell=spell, cost_value=value))
        self.core.publish(guid, 'ON_SPELL_COST_RESOURCE', **arguments)
        if notify:
            name = {'mana': 'NotifyUnitMana', 'health': 'NotifyUnitHealth', 'resource': 'NotifyUnitResource'}[field]
            self.combat.economy._emit(name, notify_frame(unit_ref(guid), getattr(hero, field), OPCODES[name]))
        return value
