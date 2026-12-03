"""7K-1A shared spell core (default-off ``--kits``): learning, lifecycle, channel, buffs, hooks.

Hand port of recovered ``spell_comp.spellUpgrade``, ``spell_system`` (OnNotifyUpgradeSpell,
StartCastSpell, SpellEnd, EnterSpellChannel/SpellChannelEnd/BreakChannel, StartSpellCooldown),
``cmd_system._ProcSpellCommand`` break rules, ``buff_system.AddBuff``/``DelBuffFromUnit`` for
notify-only timed buffs and ``common_town_portal`` (recall). Reconstructed source behaviour;
original dedicated-server parity is unknown. Every unported branch raises UnsupportedCombat.
"""
from dataclasses import dataclass, field
import ast
import json
import logging
import math
from pathlib import Path

from .building_entities import unit_ref
from .hero_select import notify_frame
from .static_world import vector

DATA = json.loads(Path(__file__).with_name('kit_core_data.json').read_text(encoding='utf-8'))
OP = dict(DATA['opcodes'], NotifySpellDistance=109)
E = DATA['enums']
BREAK = E['ESpellBreakType']
STATUS = E['EUnitStatus']
SPELLS = {int(k): v for k, v in DATA['spells'].items()}
ROSTER_LEARNING = json.loads(Path(__file__).with_name('roster_learning_data.json').read_text())
for _sid, _proto in ROSTER_LEARNING['spells'].items():
    SPELLS.setdefault(int(_sid), dict(_proto, __learning_only=True))
BUFFS = {int(k): v for k, v in DATA['buffs'].items()}
BUFFS.update({int(k): v for k, v in json.loads(
    Path(__file__).with_name('kit_buff_callback_data.json').read_text())['buffs'].items()})
BUFFS.update({int(k): v for k, v in json.loads(
    Path(__file__).with_name('kit_shield_data.json').read_text())['buffs'].items()})
BUFFS.update({int(k): v for k, v in json.loads(
    Path(__file__).with_name('kit_buff_attribute_data.json').read_text())['buffs'].items()})
from .kit_effects import DATA as EFFECT_DATA
BUFFS.update({int(k): v for k, v in EFFECT_DATA['buffs'].items()})
DOT_BUFFS = {int(k): v for k, v in json.loads(
    Path(__file__).with_name('kit_buff_dot_data.json').read_text())['buffs'].items()}
DOT_BUFFS.update({int(k): v for k, v in json.loads(
    Path(__file__).with_name('kit_buff_speed_dot_data.json').read_text())['buffs'].items()})
BUFFS.update(DOT_BUFFS)
RECALL = E['EFixedSpellId']['BACK_HOME_SPELL_ID']
GOHOME = E['EFixedBuffId']['GOHOME']
SUPPORTED_HEROES = {1001}
# Spells whose source module is ported here; every other cast fails closed.
PORTED_CODES = {'common_town_portal'}
# Buff effects that have no server-side handler in source (state display only).
NOTIFY_ONLY_EFFECTS = {'gohome', 'guide'}
BUFF_LIFECYCLE_HOOKS = {'ON_BUFF_AMOUNT_MODYFY'}
BUFF_HOOKS = BUFF_LIFECYCLE_HOOKS | {'ON_BEFORE_MODIFY_ATTR', 'ON_AFTER_MODIFY_ATTR',
              'ON_SPECIAL_ATTR_CHANGE', 'ON_CRIT_VALUE_CHANGE', 'ON_MAX_HEALTH_CHANGE',
              'ON_MAX_MANA_CHANGE', 'ON_MOD_ATK_SPEED', 'ON_CD_REDUCE_CHANGE', 'ON_SPELL_ENTER_CD'}
# Native GetHeight at each well centre (7K-0B v12, session13; both centres not obstacles).
# Using it for ``well.position.y`` is INFERRED.
WELL_HEIGHTS = {1: 12.0, 2: 11.0}


def _unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


@dataclass
class Spell:
    spell_id: int
    slot: str
    guid: int
    target_pos: tuple | None = None
    status: int = 0
    channel: bool = False
    # ``spell.is_normal_crit`` is a tri-state in source: None (not rolled yet),
    # True (``CalcSpellCrit`` succeeded or ``force_crit``) or False.
    is_normal_crit: bool | None = None
    fx: dict = field(default_factory=dict)
    custom: dict = field(default_factory=dict)
    caster_guid: int | None = None
    parallel_type: int = 0
    spell_anim_name: str | None = None
    spell_module: object = None
    start_cast_time: int = 0
    final_charged_time: int = 0
    immune_temple_id: int | None = None
    notify_anim: bool = False
    anim_info: tuple | None = None

    @property
    def is_charge(self):
        return bool(self.proto.get('is_charge'))

    @property
    def proto(self):
        return SPELLS[self.spell_id]

    @property
    def is_qwer(self):
        return self.proto.get('spell_type') == E['ESpellType']['QWER']

    @property
    def is_normal_attack(self):
        return self.proto.get('spell_type') == E['ESpellType']['NORMAL']

    @property
    def is_passive(self):
        return not self.proto.get('active', True)


@dataclass
class Buff:
    buff_id: int
    guid: int
    caster: int
    spell_id: int | None
    expire: int | None
    max_duration: int
    amount: int = 1
    attr_changes: list = field(default_factory=list)
    attr_extra_changes: list = field(default_factory=list)
    timer: int | None = None
    each_amount_timers: dict = field(default_factory=dict)
    on_del_callback: object = None
    on_del_callbackargs: tuple = ()
    on_before_del_callback: object = None
    on_before_del_callbackargs: tuple = ()
    is_released: bool = False
    shield_effects: list = field(default_factory=list)
    on_amount_change_callback: object = None
    on_amount_change_callbackargs: tuple = ()
    amount_callback_active: bool = False
    on_tick_callback: object = None
    on_tick_callbackargs: tuple = ()
    effects: list = field(default_factory=list)
    spell: object = None
    max_duration_origin: float | None = None
    ignore_control_reduce: bool = False


@dataclass
class HeroKit:
    guid: int
    slots: dict
    switches: dict = field(default_factory=dict)
    cooldowns: dict = field(default_factory=dict)
    cooldown_starts: dict = field(default_factory=dict)
    amounts: dict = field(default_factory=dict)
    amount_locks: list = field(default_factory=list)
    amount_timer: int | None = None
    amount_start: int = 0
    cur_spell: Spell | None = None
    parallel_spell: Spell | None = None
    in_channel: bool = False
    buffs: dict = field(default_factory=dict)
    buff_groups: dict = field(default_factory=dict)
    hooks: dict = field(default_factory=dict)
    forbids: dict = field(default_factory=dict)
    costs: dict = field(default_factory=dict)
    shields: dict = field(default_factory=dict)
    shield_record: dict = field(default_factory=dict)
    effects: dict = field(default_factory=dict)
    immunes: dict = field(default_factory=dict)


class KitCore:
    def __init__(self, combat, seed=None):
        self.combat = combat
        from .kit_attributes import KitAttributes
        from .kit_random import MatchRandom
        from .kit_casting import KitCasting
        self.attributes = KitAttributes(self)
        self.casting = KitCasting(self)
        from .kit_shields import KitShields
        self.shields = KitShields(self)
        from .kit_animation import KitAnimations
        self.animations = KitAnimations(self)
        from .kit_coroutines import KitCoroutines
        self.coroutines = KitCoroutines(self)
        from .kit_switching import KitSwitching
        self.switching = KitSwitching(self)
        self.random = MatchRandom(seed)
        self.heroes = {}
        from .kit_effects import KitEffects
        self.effects = KitEffects(self)
        self.command_caches = {}
        from .kit_lifecycle import KitLifecycle
        self.lifecycle = KitLifecycle(self)
        from .kit_recall import Recall
        self.modules = {'common_town_portal': Recall(self)}
        from .kit_hooks import KitHooks
        self.events = KitHooks(self)
        from .kit_inborn import KitInborn
        self.inborn = KitInborn(self)
        from .kit_speed import KitSpeed
        self.speed = KitSpeed(self)
        self.timers = []
        self.sequence = 0
        self.results = []
        for hero in combat.heroes.values():
            if hero.human and (hero.unit_id in SUPPORTED_HEROES or combat.roster_shells):
                slots = (dict(ROSTER_LEARNING['heroes'][str(hero.unit_id)]) if combat.roster_shells else
                         {slot: DATA['hero'][slot] for slot in ('spl1', 'spl2', 'spl4', 'splp')
                          if DATA['hero'].get(slot)})
                if hero.unit_id in SUPPORTED_HEROES:
                    slots['common%d' % RECALL] = RECALL
                self.heroes[hero.guid] = HeroKit(hero.guid, slots)
                if combat.roster_shells:
                    for slot, spell_id in slots.items():
                        self._learn_switches(self.heroes[hero.guid], SPELLS[spell_id], slot)

    # -- shared services ------------------------------------------------------

    def _emit(self, name, *arguments, recipient=None, faction=None):
        from .kit_notify import pack
        frame = pack(name, *arguments)
        engine = self.combat
        if recipient is not None:
            engine.event_recipients[len(engine.events)] = recipient
        if faction is not None:
            engine.event_factions[len(engine.events)] = faction
        engine.events.append((name, frame))

    def _later(self, due, callback):
        self.sequence += 1
        self.timers.append((due, self.sequence, callback))
        return self.sequence

    def _cancel_timer(self, timer):
        self.timers[:] = [row for row in self.timers if row[1] != timer]

    def subscribe(self, kit, event, key, callback):
        if event in BUFF_HOOKS and any(buff.attr_changes for buff in kit.buffs.values()):
            _unsupported('attribute buff callback interaction is not ported')
        from .kit_hooks import EventCallback
        if (isinstance(kit.hooks.get(event, {}).get(key), EventCallback)
                and not isinstance(callback, EventCallback)):
            self.events.unsubscribe(kit, event, key)
            token = kit.guid, event
            ordered = self.events.priorities.get(token)
            if ordered is not None:
                # Direct adapters cannot retain source duplicate-priority entries.
                ordered[:] = [item for item in ordered if item != key]
                if not ordered:
                    self.events.priorities.pop(token)
        kit.hooks.setdefault(event, {})[key] = callback

    def unsubscribe(self, kit, event, key):
        present = event in kit.hooks
        self.events.unsubscribe(kit, event, key)
        if present:
            kit.hooks.setdefault(event, {})

    def event_subscribe(self, guid, key, event, duration, function, **arguments):
        return self.events.subscribe(guid, key, event, duration, function, arguments)

    def event_unsubscribe(self, guid, event, key):
        self.events.unsubscribe(self.heroes[guid], self.events.name(event), key)

    def publish(self, guid, event, **arguments):
        self.events.publish(guid, event, arguments)

    def active(self, guid):
        kit = self.heroes.get(guid)
        return kit is not None and (kit.cur_spell is not None or kit.parallel_spell is not None)

    def advance(self, now):
        self.animations.advance(now)
        self.lifecycle.process_cache()
        while True:
            due = [row for row in self.timers if row[0] <= now]
            if not due:
                return
            row = min(due)
            self.timers.remove(row)
            row[2]()

    # -- learning (``OnNotifyUpgradeSpell`` / ``spellUpgrade``) --------------

    @staticmethod
    def _distance_type(proto):
        return proto.get('distance_type', 1 if proto.get('spell_type') == E['ESpellType']['NORMAL'] else 2)

    def spell_distance(self, guid, spell_id):
        kit = self.heroes.get(guid)
        if kit is None:
            _unsupported('spell distance for an unsupported caster')
        proto = self._cooldown_spell(kit, spell_id).proto
        base = proto.get('distance', 0)
        kind = self._distance_type(proto)
        if kind not in (1, 2) or 'distance' not in proto:
            return base
        hero = self.combat.heroes[guid]
        return self.attributes.model(hero, 'atk_distance' if kind == 1 else 'spell_distance').calculate(base)

    def notify_spell_distances(self, guid):
        kit = self.heroes[guid]
        spells = dict.fromkeys(list(kit.slots.values()) + list(kit.switches))
        distances = [(sid, self.spell_distance(guid, sid)) for sid in spells
                     if self._distance_type(SPELLS[sid]) == 2 and 'distance' in SPELLS[sid]]
        self._emit('NotifySpellDistance', unit_ref(guid), distances, recipient=guid)

    def _learn_switches(self, kit, proto, slot):
        switch = proto.get('switch_id')
        while switch and switch not in kit.switches and switch not in kit.slots.values():
            kit.switches[switch] = slot
            switch = SPELLS[switch].get('switch_id')

    def learn(self, guid, slot):
        hero = self.combat.heroes.get(guid)
        kit = self.heroes.get(guid)
        if hero is None or kit is None or slot not in kit.slots:
            _unsupported('unsupported spell upgrade')
        lv = hero.spell_lv_dict.get(slot)
        if (slot not in hero.spell_up_lv or hero.spell_point <= 0
                or hero.level < hero.spell_up_lv[slot]):
            return False
        proto = SPELLS[kit.slots[slot]]
        if slot == 'splp':
            _unsupported('passive upgrade is not ported')
        if lv > 0:
            next_id = proto['next_learn_spell']
            old = kit.slots[slot]
            kit.slots[slot] = next_id
            self._upgrade_cooldown(kit, old, next_id)
            switch = proto.get('switch_id')
            while switch and switch in kit.switches:
                previous = kit.switches.pop(switch)
                upgraded = SPELLS[switch].get('next_learn_spell')
                if not upgraded:
                    break
                kit.switches[upgraded] = previous
                self._upgrade_cooldown(kit, switch, upgraded)
                switch = SPELLS[switch].get('switch_id')
        else:
            # ``_spellLearnSwitchSpell``: the chain ends at an already known spell (1001 spl2
            # switches 100121 -> 100161 -> 100121).
            self._learn_switches(kit, proto, slot)
        current = SPELLS[kit.slots[slot]]
        upcoming = current.get('next_learn_spell')
        if not upcoming:
            hero.spell_up_lv.pop(slot, None)
        else:
            hero.spell_up_lv[slot] = SPELLS[upcoming].get('need_lv', 9999)
        hero.spell_lv_dict[slot] = lv + 1
        hero.spell_point -= 1
        self.combat.economy.refresh_spell_can_upgrade(hero)
        self._emit('NotifySpellLvState', unit_ref(guid), dict(hero.spell_lv_dict),
                   list(hero.spell_need_upgrade), [[slot, kit.slots[slot], self.spell_distance(guid, kit.slots[slot])]])
        self.publish(guid, 'ON_SPELL_UPGRADE', slot=slot, level=lv + 1)
        if lv + 1 == 1:
            self.touch_amount_timer(guid, kit.slots[slot])
            if current.get('cooldown_amount'):
                self.set_spell_amount(guid, slot, 1, kit.slots[slot], is_add=True)
            if slot == 'spl4' or slot.startswith('summoner'):
                self._emit('NotifyUltraSpellAdd', unit_ref(guid), slot)
        elif current.get('cooldown_amount', 0) > self.spell_amount(guid, kit.slots[slot], slot):
            self.touch_amount_timer(guid, kit.slots[slot])
        self.results.append(dict(event='learn', caster=guid, slot=slot, level=lv + 1,
                                 spell_id=kit.slots[slot], tick=self.combat.tick))
        return True

    # -- commands (``_ConvertSpell`` / ``_ProcSpellCommand``) -----------------

    def command(self, guid, slot, target_pos, *, charge_type=None, restore_cd=False,
                custom=None, is_cache=False, sent_spell_id=None):
        engine = self.combat
        hero = engine.heroes.get(guid)
        kit = self.heroes.get(guid)
        if hero is None or kit is None:
            _unsupported('kits not enabled for caster')
        if hero.is_dead:
            return 'dead_unit'
        spell_id = kit.slots.get(slot)
        if spell_id is None:
            return 'unknown_slot'
        proto = SPELLS[spell_id]
        if sent_spell_id and sent_spell_id != spell_id and proto.get('server_check_spell_id', False):
            return 'spell_id_mismatch'
        if proto.get('__learning_only'):
            _unsupported('roster spell has learning metadata only')
        if proto.get('code') not in PORTED_CODES:
            _unsupported('spell %s is not ported' % spell_id)
        if hero.spell_lv_dict.get(slot, 1) <= 0:
            return 'not_learned'
        candidate = Spell(spell_id, slot, 0, target_pos, caster_guid=guid)
        candidate.custom.update(custom or {})
        self._spell_module(candidate)
        if candidate.is_charge:
            charge_type = EFFECT_DATA['charge_types']['MAIN_CAST'] if charge_type is None else charge_type
            if (type(charge_type) is not int or charge_type not in EFFECT_DATA['charge_types'].values()
                    or type(restore_cd) is not bool):
                _unsupported('invalid charge command')
            candidate.custom.update(charge_type=charge_type, restore_cd=restore_cd)
            if charge_type != EFFECT_DATA['charge_types']['PRE_CAST'] and not is_cache:
                return self.lifecycle.charge_command(guid, slot, spell_id, charge_type, restore_cd, target_pos)
        if self.casting.is_forbidden(guid, candidate):
            return 'forbidden'
        if proto.get('cooldown_amount') and slot in kit.amounts and kit.amounts[slot] <= 0:
            return 'no_spell_amount'
        if kit.cooldowns.get(self.cooldown_key(spell_id), 0) > engine.tick:
            return 'cooldown'
        if not self.casting.check_resource(guid, candidate):
            return 'insufficient_resource'
        self.casting.prepare_cost(guid, candidate)
        self.lifecycle.prepare(hero, candidate)
        attack = engine.attacks.casts.get(guid)
        if kit.cur_spell is not None:
            current = kit.cur_spell
            if (proto.get('parallel') and current.spell_id != spell_id and not kit.in_channel
                    and (not proto.get('can_parallel_spell_ids') or current.spell_id in proto['can_parallel_spell_ids'])):
                candidate.parallel_type = (E['EParallelType']['SWITCH'] if proto.get('is_exchange_parappel')
                                           else E['EParallelType']['NORMAL'])
                if kit.parallel_spell is not None:
                    if not self.lifecycle.can_break(candidate, kit.parallel_spell):
                        return 'busy'
                    self.force_break(guid, BREAK['NEXT_SPELL'], spell=kit.parallel_spell)
                self.lifecycle.prepare(hero, candidate)
                if candidate.parallel_type == E['EParallelType']['SWITCH']:
                    self.lifecycle.exchange(guid, E['EParallelType']['SWITCH'])
            elif current.status == E['ESpellCastStatus']['POST_CAST']:
                self.force_break(guid, BREAK['NEXT_SPELL'])
            elif kit.in_channel and current.spell_id != spell_id:
                self.break_channel(guid, BREAK['NEXT_SPELL'])
            elif candidate.is_charge and self.lifecycle.can_break(candidate, current, kit.in_channel):
                self.force_break(guid, BREAK['NEXT_SPELL'])
            else:
                if candidate.is_charge and proto.get('is_allow_cache', True):
                    self.lifecycle.cache(guid, slot, spell_id, charge_type, restore_cd, target_pos, custom)
                    return 'cached_charge'
                return 'busy'
        elif attack is not None:
            if not attack.post_cast:
                # Equal default priorities: a main-cast attack is not broken and
                # recall is not cacheable (``is_allow_cache`` False), so it is dropped.
                return 'busy'
            engine.attacks._end(guid, BREAK['NEXT_SPELL'])
        candidate.guid = engine.guids.allocate()
        check = getattr(candidate.spell_module, 'SpellCheck', None)
        try:
            if check is not None and not check(candidate):
                self.publish(guid, 'ON_SPELL_CHECK_FAILED', event_spell=candidate)
                if candidate.parallel_type == E['EParallelType']['SWITCH']:
                    self.lifecycle.exchange(guid, E['EParallelType']['NONE'])
                return 'spell_check_failed'
        except Exception:
            if candidate.parallel_type == E['EParallelType']['SWITCH']:
                self.lifecycle.exchange(guid, E['EParallelType']['NONE'])
            raise
        lane = engine.runtime.lanes.get(guid) if engine.runtime else None
        if lane is not None and lane.movement.direction is not None:
            # ``not spell.can_run_cast`` -> ``StopNormalMove``.
            lane.movement.direction = None
            engine.events.append(('NotifyStopNormalMove', notify_frame(unit_ref(guid), hero.x, hero.z, 1)))
        try:
            self._start(hero, kit, candidate)
        except Exception:
            if candidate.parallel_type == E['EParallelType']['SWITCH']:
                self.lifecycle.exchange(guid, E['EParallelType']['NONE'])
            raise
        if candidate.is_charge and charge_type == EFFECT_DATA['charge_types']['MAIN_CAST']:
            self.lifecycle.main(guid, candidate, target_pos)
        return 'started'

    # -- lifecycle ------------------------------------------------------------

    def _spell_module(self, spell):
        module = spell.spell_module or self.modules.get(spell.proto.get('code'))
        if module is None or not callable(getattr(module, 'SpellStart', None)):
            _unsupported('spell module has no ported SpellStart')
        if getattr(module, 'core', None) is not self:
            _unsupported('foreign spell module')
        spell.spell_module = module
        return module

    def _module_call(self, spell, name):
        module = spell.spell_module or self.modules.get(spell.proto.get('code'))
        if module is not None and getattr(module, 'core', None) is not self:
            _unsupported('foreign spell module')
        callback = getattr(module, name, None)
        if callback is not None:
            if not callable(callback):
                _unsupported('spell module callback is not callable')
            return self.coroutines.call(callback, spell)

    def _start(self, hero, kit, spell):
        """Source StartCastSpell within the ported module and neutral native domain."""
        engine = self.combat
        if spell.proto.get('__learning_only'):
            _unsupported('roster spell has learning metadata only')
        self._spell_module(spell)
        if 'cast_ring_warning_time' in spell.proto:
            # ``ShowWarningSfx`` would run after SpellEnd; refuse before any start state.
            _unsupported('cast ring warning sfx is not ported')
        if spell.caster_guid not in (None, hero.guid):
            _unsupported('spell owner does not match caster')
        spell.caster_guid = hero.guid
        proto = spell.proto
        self.lifecycle.prepare(hero, spell)
        self.casting.prepare_cost(hero.guid, spell)
        previous_spell, previous_status = kit.cur_spell, hero.status
        previous_parallel = kit.parallel_spell
        previous_cooldowns, previous_starts = dict(kit.cooldowns), dict(kit.cooldown_starts)
        previous_forbids = {key: set(value) for key, value in kit.forbids.items()}
        if spell.parallel_type == E['EParallelType']['NORMAL']:
            kit.parallel_spell = spell
        elif spell.parallel_type != E['EParallelType']['FAST']:
            kit.cur_spell = spell
        if spell.parallel_type != E['EParallelType']['FAST']:
            hero.status = STATUS['SPELL']
        spell.status = E['ESpellCastStatus']['PRE_CAST' if spell.is_charge else 'MAIN_CAST']
        try:
            if 'forbid_icon' in proto:
                # ``StartCastSpell`` sets the icon forbids before ``SpellStart`` runs.
                self._forbid_icon_start(hero, kit, spell)
            cooldown = (self._start_cooldown(kit, spell, notify=False)
                        if not (spell.is_charge or spell.is_normal_attack or spell.is_passive) else 0)
            self.casting.prepare_cost(hero.guid, spell)
            amount = self.consume_spell_amount(hero.guid, spell)
            self.casting.consume_cost(hero.guid, spell)
            spell.start_cast_time = engine.tick
            if not spell.is_passive:
                self.publish(hero.guid, 'ON_CAST_SPELL', event_spell=spell)
        except Exception:
            # Abort our start state; callback side effects and monotonic GUIDs are retained.
            for key, tokens in list(kit.forbids.items()):
                if spell.guid in tokens:
                    self.casting.cancel_forbid(hero.guid, key, spell.guid)
            spell.status = E['ESpellCastStatus']['NONE']
            kit.cur_spell, hero.status = previous_spell, previous_status
            kit.parallel_spell = previous_parallel
            kit.cooldowns.clear()
            kit.cooldowns.update(previous_cooldowns)
            kit.cooldown_starts.clear()
            kit.cooldown_starts.update(previous_starts)
            kit.forbids.clear()
            kit.forbids.update(previous_forbids)
            raise
        if hero.is_dead:
            return
        self.lifecycle.immunity(hero, spell, pre=spell.is_charge)
        param = ({1: True} if spell.parallel_type in (E['EParallelType']['NONE'], E['EParallelType']['SWITCH'])
                 and not spell.is_passive else {})
        if amount is not None:
            param[2] = amount
        if spell.slot != 'atk1':
            param[3] = spell.slot
        self._emit('NotifySpellStart', unit_ref(hero.guid), spell.guid, spell.spell_id, cooldown,
                   int(hero.health * 100), int(hero.mana * 100), int(hero.resource * 100), param,
                   hero.orientation)
        self.results.append(dict(event='start', caster=hero.guid, spell_id=spell.spell_id,
                                 cast_guid=spell.guid, tick=engine.tick))
        self._module_call(spell, 'SpellStart')
        if spell.is_charge:
            self.lifecycle.start_charge(hero, spell)
        if spell.is_passive or spell.proto.get('anim_name') is None:
            self.end(hero.guid, spell=spell)
        self.statistic_cast(hero, spell)

    @staticmethod
    def statistic_cast(hero, spell):
        """``statisticCastSpell``: use count and the set of cast GUIDs per spell id."""
        detail = hero.spell_detail.setdefault(spell.spell_id, [0, 0, 0, set()])
        detail[0] += 1
        detail[3].add(spell.guid)

    @staticmethod
    def statistic_hero_detail(hero, spell, victim):
        return hero.spell_2_hero_detail.setdefault(spell.spell_id, {}).setdefault(
            victim.guid, {1: 0, 2: 0, 3: []})

    def statistic_hit(self, hero, spell, victim):
        if victim.unit_type == 1:
            detail = self.statistic_hero_detail(hero, spell, victim)
            if spell.guid not in detail[3]:
                detail[1] += 1
                detail[3].append(spell.guid)
                detail[3] = detail[3][-5:]
        detail = hero.spell_detail.get(spell.spell_id)
        if detail is not None and spell.guid in detail[3]:
            detail[1] += 1
            detail[3].remove(spell.guid)

    def _start_cooldown(self, kit, spell, notify=True):
        return self.start_cooldown(kit.guid, spell.spell_id, notify=notify)

    @staticmethod
    def cooldown_key(spell_id):
        proto = SPELLS.get(spell_id, {})
        if proto.get('spell_type') == E['ESpellType']['NORMAL']:
            return 'atk'
        if proto.get('spell_type') == E['ESpellType']['EQUIP']:
            return proto.get('mutex', 'equip_spell')
        return spell_id

    def current_spell_id(self, guid, spell_id):
        kit = self.heroes[guid]
        seen = set()
        while spell_id is not None and spell_id not in seen:
            if spell_id in kit.slots.values() or spell_id in kit.switches:
                return spell_id
            seen.add(spell_id)
            spell_id = SPELLS.get(spell_id, {}).get('next_learn_spell')
        return None

    def _upgrade_cooldown(self, kit, old, new):
        old_key, new_key = self.cooldown_key(old), self.cooldown_key(new)
        left = max(0, kit.cooldowns.get(old_key, 0) - self.combat.tick)
        if left:
            kit.cooldowns[new_key] = self.combat.tick + left
            kit.cooldown_starts[new_key] = self.combat.tick

    def _cooldown_spell(self, kit, spell_id):
        slot = next((slot for slot, current in kit.slots.items() if current == spell_id), None)
        slot = slot or kit.switches.get(spell_id)
        if slot is None:
            # The ordinary attack lives on ``HeroState.current_atk1``, not ``kit.slots``.
            hero = self.combat.heroes.get(kit.guid)
            if hero is not None and hero.current_atk1 == spell_id:
                slot = 'atk1'
        if slot is None:
            _unsupported('cooldown for an unlearned spell')
        return Spell(spell_id, slot, 0)

    def _notify_cooldown(self, hero, spell, cooldown, name='NotifyUISpellCooldown'):
        ultra = (spell.slot == 'spl4' or spell.slot and spell.slot.startswith('summoner')
                 or spell.proto.get('spell_type') == E['ESpellType']['SUMMONER']
                 or spell.proto.get('spell_type') == E['ESpellType']['EQUIP'] and spell.proto.get('active', True))
        if ultra:
            self._emit(name, unit_ref(hero.guid), spell.spell_id,
                       spell.slot, cooldown, faction=hero.faction)
        if hero.human:
            self._emit(name, unit_ref(hero.guid), spell.spell_id,
                       spell.slot, cooldown, recipient=hero.guid)

    def max_cooldown(self, guid, spell_id, cooldown=None):
        hero = self.combat.heroes[guid]
        spell = self._cooldown_spell(self.heroes[guid], spell_id)
        value = spell.proto.get('cooldown', 0) if cooldown is None else cooldown
        if spell.proto.get('can_cd_reduce', True):
            attribute = 'cd_reduce' if spell.is_qwer and spell.slot != 'splp' else None
            if spell.proto.get('spell_type') == E['ESpellType']['SUMMONER']:
                attribute = 'summoner_spell_cd_reduce'
            if attribute and attribute in hero.attributes.mods:
                value *= 1 - hero.attributes.effective(attribute)
        return int(max(0, value))

    def start_cooldown(self, guid, spell_id, cooldown=None, notify=True):
        """``StartSpellCooldown``; enemy-faction sharing stays gated by C-SIGHT."""
        kit, hero = self.heroes[guid], self.combat.heroes[guid]
        spell_id = self.current_spell_id(guid, spell_id)
        spell = self._cooldown_spell(kit, spell_id)
        if notify and spell.proto.get('spell_type') in (E['ESpellType']['SUMMONER'], E['ESpellType']['EQUIP']):
            _unsupported('enemy-faction cooldown sharing requires C-SIGHT')
        value = self.max_cooldown(guid, spell_id, cooldown)
        reductions = []
        self.publish(guid, 'ON_SPELL_ENTER_CD', event_spell_id=spell_id,
                     event_cooldown=value, event_reduce_list=reductions)
        value = max(0, value - sum(reductions))
        key = self.cooldown_key(spell_id)
        kit.cooldown_starts[key] = self.combat.tick
        kit.cooldowns[key] = self.combat.tick + value
        if notify:
            self._notify_cooldown(hero, spell, value)
        return value

    def reduce_cooldown(self, guid, spell_id, reduction, notify=True):
        kit, hero = self.heroes[guid], self.combat.heroes[guid]
        if spell_id not in kit.slots.values() and spell_id not in kit.switches:
            return
        spell = self._cooldown_spell(kit, spell_id)
        key = self.cooldown_key(spell_id)
        if key in kit.cooldowns:
            kit.cooldowns[key] -= reduction
        if key in kit.cooldown_starts:
            kit.cooldown_starts[key] -= reduction
        if notify:
            self._notify_cooldown(hero, spell, reduction, 'NotifySpellReduceCooldown')

    def reset_cooldown(self, guid, spell_id):
        if spell_id is None:
            _unsupported('recovered reset-all falls through to spell_id_dict[None]')
        kit = self.heroes[guid]
        if spell_id in kit.slots.values() or spell_id in kit.switches:
            kit.cooldowns[self.cooldown_key(spell_id)] = 0.0

    # -- spell amounts (one source recharge coroutine per hero) ---------------

    def spell_amount(self, guid, spell_id=None, slot=None):
        amounts = self.heroes[guid].amounts
        return amounts[spell_id] if spell_id and spell_id in amounts else amounts.get(slot, 0)

    def _set_amount(self, kit, spell_id, slot, amount):
        kit.amounts[slot if slot is not None else spell_id] = amount
        self.publish(kit.guid, 'ON_SPELL_AMOUNT_CHANGE', event_spell_slot=slot, event_amount=amount)

    def consume_spell_amount(self, guid, spell):
        if 'cooldown_amount' not in spell.proto:
            return None
        amount = self.spell_amount(guid, spell.spell_id, spell.slot)
        if amount == 0:
            amount = spell.proto.get('cooldown_amount', 0)
        if amount > 0:
            amount -= 1
            kit = self.heroes[guid]
            self._set_amount(kit, spell.spell_id, spell.slot, amount)
            self._emit('NotifySpellAmount', spell.slot, amount, spell.spell_id, False, unit_ref(guid))
            self.touch_amount_timer(guid, kit.slots.get(spell.slot, spell.spell_id))
        return amount

    def set_spell_amount(self, guid, slot, amount=None, spell_id=None, is_add=False):
        kit = self.heroes[guid]
        current = kit.slots.get(slot) or self.current_spell_id(guid, spell_id)
        if current is None:
            return
        maximum = SPELLS[current].get('cooldown_amount', 0)
        amount = maximum if amount is None else max(0, min(amount, maximum))
        self._set_amount(kit, spell_id, slot, amount)
        if self.combat.heroes[guid].human:
            self._emit('NotifySpellAmount', slot, amount, spell_id, is_add, unit_ref(guid), recipient=guid)
        return amount

    def _need_amount_timer(self, kit, spell):
        maximum = spell.proto.get('cooldown_amount', 0)
        current = self.spell_amount(kit.guid, spell.spell_id, spell.slot)
        if not maximum or current >= maximum:
            return False
        self._emit('NotifySpellAmount', spell.slot, current, spell.spell_id, True, unit_ref(kit.guid))
        key = spell.slot if spell.slot is not None else spell.spell_id
        if key in kit.amount_locks:
            return False
        kit.amount_locks.append(key)
        return spell.proto.get('amount_time', 0) > 0

    def _amount_timer(self, kit, spell, used):
        kit.amount_start = self.combat.tick - used
        kit.amount_timer = self._later(self.combat.tick + spell.proto['amount_time'] - used,
                                      lambda: self._amount_elapsed(kit, spell))

    def touch_amount_timer(self, guid, spell_id):
        kit = self.heroes[guid]
        if kit.amount_timer is not None:
            return
        spell = self._cooldown_spell(kit, spell_id)
        if not self._need_amount_timer(kit, spell):
            return
        hero = self.combat.heroes[guid]
        reduction = hero.attributes.effective('amount_cd_reduce') if 'amount_cd_reduce' in hero.attributes.mods else 0
        used = min(int(spell.proto['amount_time'] * reduction), spell.proto['amount_time'] - 1)
        self._amount_timer(kit, spell, used)

    def _amount_elapsed(self, kit, spell):
        kit.amount_timer = None
        if self.combat.runtime and self.combat.runtime.over_tick is not None:
            return
        kit.amount_locks.remove(spell.slot if spell.slot is not None else spell.spell_id)
        current = kit.slots.get(spell.slot)
        if current is None:
            return
        maximum = SPELLS[current].get('cooldown_amount', 0)
        amount = self.spell_amount(kit.guid, current, spell.slot)
        if not maximum or amount >= maximum:
            return
        amount += 1
        self._set_amount(kit, current, spell.slot, amount)
        if amount < maximum:
            self.touch_amount_timer(kit.guid, current)
        else:
            self._emit('NotifySpellAmount', spell.slot, amount, current, True, unit_ref(kit.guid))

    def set_amount_start(self, guid, slot, used, spell_id=None):
        requested = used
        kit = self.heroes[guid]
        current = kit.slots.get(slot) or spell_id
        spell = self._cooldown_spell(kit, current)
        duration = spell.proto.get('amount_time', 0)
        if not duration:
            return
        used = max(0, min(used, duration - 1))
        if kit.amount_timer is not None:
            self._cancel_timer(kit.amount_timer)
            kit.amount_timer = None
            kit.amount_locks.clear()
        if self._need_amount_timer(kit, spell):
            self._amount_timer(kit, spell, used)
        if self.combat.heroes[guid].human:
            self._emit('NotifyReduceSpellAmountCooldown', slot, requested, spell_id, recipient=guid)

    def reduce_amount_cooldown(self, guid, slot, reduction, spell_id=None):
        kit = self.heroes[guid]
        current = kit.slots.get(slot) or spell_id
        spell = self._cooldown_spell(kit, current)
        duration = spell.proto.get('amount_time', 0)
        if duration > 0 and kit.amount_timer is not None:
            used = max(0, min(self.combat.tick - kit.amount_start + reduction, duration - 1))
            self._cancel_timer(kit.amount_timer)
            self._amount_timer(kit, spell, used)
        if self.combat.heroes[guid].human:
            self._emit('NotifyReduceSpellAmountCooldown', slot, reduction, spell_id, recipient=guid)

    def _play_main_animation(self, hero, spell):
        """``Action_PlayMainAnimation`` (non-attack, NONE parallel) -> 183."""
        anim = spell.proto['anim_name']
        if anim not in DATA['animations']:
            _unsupported('missing animation %s' % anim)
        if not self.animations.play(hero, spell, anim):
            _unsupported('animation start returned False for %s' % anim)
        param = {}
        if anim != 'attack1':
            param[1] = anim
        self._emit('NotifyPlaySpellImpl', unit_ref(hero.guid), spell.guid, spell.spell_id, 0, param)
        self.publish(hero.guid, 'ON_PLAY_SPELL_ANIM', event_spell_slot=spell.slot, spell_guid=spell.guid)
        spell.spell_anim_name = anim
        return anim

    def end(self, guid, break_type=0, *, spell=None):
        """Source SpellEnd for the named foreground, parallel or fast cast."""
        engine = self.combat
        hero = engine.heroes[guid]
        kit = self.heroes[guid]
        spell = spell or kit.cur_spell
        if spell is None or spell.status == 0:
            return
        if (spell is not kit.cur_spell and spell is not kit.parallel_spell
                and spell.parallel_type != E['EParallelType']['FAST']):
            _unsupported('spell end lost its cast owner')
        if spell.spell_module is not None and getattr(spell.spell_module, 'core', None) is not self:
            _unsupported('foreign spell module')
        break_cooldown = None
        if break_type and 'break_event' in spell.proto:
            if not isinstance(spell.proto['break_event'], str):
                _unsupported('invalid break event name')
            passed = self.animations.passed(hero, spell, spell.spell_anim_name)
            event_time = self.animations.event_time(spell.spell_anim_name, spell.proto['break_event'])
            if passed is not None and passed < event_time:
                value = spell.proto.get('break_cd')
                if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                    _unsupported('invalid break cooldown')
                current = self.current_spell_id(guid, spell.spell_id)
                if current is None:
                    _unsupported('break cooldown for an unlearned spell')
                self.max_cooldown(guid, current, value)
                if SPELLS[current].get('spell_type') in (E['ESpellType']['SUMMONER'], E['ESpellType']['EQUIP']):
                    _unsupported('break cooldown sharing requires C-SIGHT')
                break_cooldown = value
        spell.status = 0
        if break_cooldown is not None:
            self.start_cooldown(guid, spell.spell_id, cooldown=break_cooldown)
        self.lifecycle.clear_immunity(hero, spell)
        foreground = spell.parallel_type in (E['EParallelType']['NONE'], E['EParallelType']['SWITCH'])
        if foreground and hero.status == STATUS['SPELL']:
            hero.status = STATUS['NORMAL']
            self._emit('NotifySpellEnd', unit_ref(guid), spell.guid, int(hero.status), break_type,
                       hero.orientation, spell.parallel_type)
        elif spell.notify_anim:
            self._emit('NotifyUnregistAnimStatus', unit_ref(guid), spell.guid)
        self._forbid_icon_end(hero, spell)
        if spell.parallel_type == E['EParallelType']['NORMAL']:
            kit.parallel_spell = None
        elif foreground:
            self._channel_end(hero, kit, spell)
            kit.cur_spell = None
        self.animations.stop(hero, spell, spell.spell_anim_name)
        if (foreground and kit.parallel_spell is not None
                and (break_type in (BREAK['NONE'], BREAK['MOVE']) or kit.parallel_spell.proto.get('is_force_exchange'))):
            self.lifecycle.promote(guid)
        try:
            self._module_call(spell, 'SpellEnd')
        except Exception as error:
            from .combat_damage import UnsupportedCombat
            if isinstance(error, UnsupportedCombat):
                raise
            logging.getLogger(__name__).exception('source SpellEnd callback failed')
        self.publish(guid, 'ON_SPELL_END', event_spell=spell, break_type=break_type)
        self.results.append(dict(event='end', caster=guid, spell_id=spell.spell_id,
                                 cast_guid=spell.guid, break_type=break_type, tick=engine.tick))

    def force_break(self, guid, break_type, *, spell=None):
        kit = self.heroes[guid]
        spell = spell or kit.cur_spell
        if spell is None:
            return True
        if kit.in_channel and spell is kit.cur_spell:
            return self.break_channel(guid, break_type)
        self.publish(guid, 'ON_SPELL_INTERRUPT', event_caster=self.combat.heroes[guid],
                     break_type=break_type, cmd_spell_id=None)
        if (spell.status == E['ESpellCastStatus']['PRE_CAST'] and break_type != BREAK['DEATH']
                and spell.proto.get('charge_interrupt_cast')):
            self.lifecycle.main(guid, spell)
            return True
        callback = getattr(self._spell_module(spell), 'SpellBreak', None)
        if callback is not None:
            callback(spell)
        if self.lifecycle.cancel(guid, spell):
            return True
        if spell.status == E['ESpellCastStatus']['MAIN_CAST']:
            self._module_call(spell, 'SpellForceBreak')
        self.end(guid, break_type, spell=spell)
        return True

    def _forbid_icon_slots(self, kit, indexes):
        """``spellGetSlotsByIndexes`` for the slots this project models."""
        slots = []
        for index in indexes:
            if index == 0:
                slots.append('atk1')
            elif index <= 4:
                slots.append('spl%d' % index)
            elif index == 7:
                slots.extend(slot for slot in kit.slots if slot.startswith('common'))
            elif index in (5, 6, 8, 9):
                _unsupported('forbid_icon index %s needs unported slot groups' % index)
            else:
                _unsupported('forbid_icon index %s' % index)
        return slots

    def _forbid_icon_start(self, hero, kit, spell):
        """``StartCastSpell``'s ``forbid_icon`` branch, before ``SpellStart``."""
        for slot in self._forbid_icon_slots(kit, spell.proto['forbid_icon']):
            self.casting.set_forbid(hero.guid, slot, token=spell.guid)

    def _forbid_icon_end(self, hero, spell):
        if 'forbid_icon' not in spell.proto:
            return
        for slot in self._forbid_icon_slots(self.heroes[hero.guid], spell.proto['forbid_icon']):
            self.casting.cancel_forbid(hero.guid, slot, spell.guid)

    def _enter_channel(self, hero, kit, spell, channel_time, prompt_id, show_ui=True):
        spell.channel = True
        kit.in_channel = True
        if not show_ui and channel_time:
            channel_time = -channel_time
        self._emit('NotifySpellChannel', unit_ref(hero.guid), channel_time, prompt_id, 0, recipient=hero.guid)

    def _channel_end(self, hero, kit, spell):
        if not kit.in_channel:
            return False
        kit.in_channel = False
        self._emit('NotifySpellChannel', unit_ref(hero.guid), 0, 0, recipient=hero.guid)
        self._module_call(spell, 'SpellChannelEnd')
        return True

    def break_channel(self, guid, break_type):
        """``BreakChannel``."""
        hero = self.combat.heroes[guid]
        kit = self.heroes[guid]
        if not kit.in_channel:
            return True
        kit.in_channel = False
        self._emit('NotifySpellChannel', unit_ref(guid), 0, 0, recipient=guid)
        spell = kit.cur_spell
        if spell is None:
            return True
        callback = getattr(self._spell_module(spell), 'SpellChannelBreak', None)
        keep = True if callback is None else callback(spell)
        self.end(guid, break_type)
        if not keep:
            return False
        self.publish(guid, 'ON_CHANNEL_BREAK', event_spell=spell)
        return True

    def move_input(self, guid):
        """``_ProcMoveCommand``: a rocker press breaks a move-breakable channel."""
        kit = self.heroes.get(guid)
        if kit is None or kit.cur_spell is None:
            return
        if kit.in_channel and kit.cur_spell.custom.get('move_breaks_channel'):
            self.break_channel(guid, BREAK['MOVE'])

    def take_damage(self, guid, addition=False, **event):
        """Source ``_OnDamage``: attacker then victim, with the ADDITION pair exclusive."""
        event_name = 'ON_TAKE_ADDITION_DAMAGE' if addition else 'ON_TAKE_DAMAGE'
        make_name = 'ON_MAKE_ADDITION_DAMAGE' if addition else 'ON_MAKE_DAMAGE'
        attacker = event.get('event_caster')
        if attacker is not None:
            self.publish(attacker.guid, make_name, **event)
        self.publish(guid, event_name, **event)

    def died(self, guid):
        kit = self.heroes.get(guid)
        if kit is None:
            return
        hero = self.combat.heroes[guid]
        self.command_caches.pop(guid, None)
        ordinary = [buff for buff in kit.buffs.values() if not BUFFS[buff.buff_id].get('force_reserve_on_died')]
        for buff in ordinary:
            self._prepare_buff_changes(hero, self._buff_changes(buff, buff.amount, True), False, buff.guid)
        if kit is not None and kit.cur_spell is not None:
            if kit.in_channel:
                self.break_channel(guid, BREAK['DEATH'])
            elif kit.cur_spell.is_charge or kit.parallel_spell is not None:
                self.force_break(guid, BREAK['DEATH'])
            else:
                self.end(guid, BREAK['DEATH'])
        if kit.parallel_spell is not None:
            self.force_break(guid, BREAK['DEATH'], spell=kit.parallel_spell)
        for buff in ordinary:
            self.del_buff(hero, buff.buff_id, buff.guid)

    # -- buffs --------------------------------------------------------------

    @staticmethod
    def _buff_level_bonus(attr, caster):
        value = 0
        for bonus in attr.get('self_bonus', ()):
            if set(bonus) != {'source', 'power'} or type(bonus['source']) is not int or bonus['source'] != 110:
                _unsupported('only constant-power caster-level attribute bonuses are ported')
            power = bonus['power']
            if isinstance(power, dict) and set(power) == {'lambda'}:
                try:
                    tree = ast.parse(power['lambda'], mode='eval').body
                    if not isinstance(tree, ast.Lambda):
                        raise ValueError()
                    power = ast.literal_eval(tree.body)
                except (SyntaxError, ValueError, TypeError):
                    _unsupported('dynamic attribute bonus powers are not ported')
            if type(power) not in (int, float) or not math.isfinite(power):
                _unsupported('attribute bonus power must be a finite constant')
            value += caster.level * power
        return value

    def _prepare_buff_changes(self, hero, changes, is_add, key=None, models=None):
        kit = self.heroes[hero.guid]
        hooks = BUFF_HOOKS if changes else BUFF_LIFECYCLE_HOOKS - {'ON_BUFF_AMOUNT_MODYFY'}
        if any(kit.hooks.get(name) for name in hooks):
            _unsupported('buff lifecycle hooks are not ported')
        models = {} if models is None else models
        for name, kind, value in changes:
            model = models.get(name, self.attributes.model(hero, name))
            models[name] = self.attributes.prepare(hero, name, kind, value, is_add, key=key, model=model)
        return models

    def add_buff(self, hero, buff_id, spell, duration, amount=1, *, ignore_control_reduce=False):
        self._buff_clock(hero)
        caster_guid = getattr(spell, 'caster_guid', None) if spell is not None else None
        if caster_guid is not None and type(caster_guid) is not int:
            _unsupported('invalid buff spell caster identity')
        caster = self.combat.heroes.get(hero.guid if caster_guid is None else caster_guid)
        from .kit_damage import KitDamage
        KitDamage(self)._hero(caster)
        if spell is not None and caster.in_different_space != hero.in_different_space:
            return None
        proto = BUFFS[buff_id]
        periodic = buff_id == 100130 or buff_id in DOT_BUFFS
        if periodic:
            from . import kit_buff_callbacks
            kit_buff_callbacks.validate(self, hero, proto, spell, caster)
        names = {effect.get('name') for effect in proto.get('effect', [])}
        codes = {'effect', 'attr', 'sfx', 'shield'} | ({'callback', 'damage'} if periodic else set())
        control = names == {'silence'}
        self.effects.prepare(hero, proto, caster)
        if (set(proto.get('buff_code_name_list', [])) - codes or names - NOTIFY_ONLY_EFFECTS - {'silence'}
                or proto.get('notify_client_type', 0) != 0
                or proto.get('callback') and not periodic
                or proto.get('is_debuff') and not control and not periodic
                or any(proto.get(name) for name in ('add_attr', 'immune_effect',
                                                    'is_damping', 'auto_increase', 'regionslow_effect'))):
            _unsupported('buff %s needs unported effects' % buff_id)
        if type(amount) is not int or amount <= 0:
            _unsupported('buff amount must be a positive integer')
        if type(duration) not in (int, float) or not math.isfinite(duration):
            _unsupported('buff duration must be finite')
        if type(ignore_control_reduce) is not bool:
            _unsupported('control reduction override must be boolean')
        self._publish_source_event(hero.guid, 'ON_BEFORE_BUFF', event_spell=spell, event_buff_id=buff_id)
        self._buff_clock(hero)
        if (not proto.get('is_debuff') and hero.is_dead and proto.get('max_duration', 0) > 0
                and not proto.get('force_reserve_on_died', False)):
            return None
        proto_max_duration = duration if duration > 0 else proto.get('max_duration', 0)
        if proto.get('is_debuff') and not self.effects.can_add(hero, proto, spell, proto_max_duration):
            return None
        extra_durations = []
        self._publish_source_event(hero.guid, 'ON_BEFORE_ADDED_BUFF', event_spell=spell,
                                   event_buff_id=buff_id, left_duration=proto_max_duration,
                                   max_duration=proto_max_duration, extra_duration_list=extra_durations)
        self._buff_clock(hero)
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in extra_durations):
            _unsupported('buff duration adjustments must be finite numbers')
        max_duration = proto_max_duration + sum(extra_durations)
        if not math.isfinite(max_duration) or max_duration < 0:
            _unsupported('negative or nonfinite adjusted buff duration is not ported')
        if control:
            max_duration, proto_max_duration = self.effects.reduce_duration(
                hero, caster, spell, max_duration, proto_max_duration, ignore_control_reduce)
        self.shields.prepare(hero, proto, caster)
        maximum = proto.get('max_amount', 1)
        if extra_durations and maximum > 1:
            _unsupported('stacked pre-add duration adjustments are not ported')
        if maximum > 1 and proto.get('amount_timer_type', 1) not in E['EBuffAmountTimerType'].values():
            _unsupported('unknown buff amount timer type')
        kit = self.heroes[hero.guid]
        forbid_slots = self._forbid_icon_slots(kit, proto.get('forbid_icon', ()))
        existing = kit.buffs.get(kit.buff_groups.get(proto.get('group_id')) or buff_id)
        from .kit_attributes import ATTR_PROTOS
        changes, extras = [], []
        for attr in proto.get('attr', []):
            if set(attr) - {'id', 'value', 'extra_value', 'self_bonus'}:
                _unsupported('buff attribute bonuses are not ported')
            row = ATTR_PROTOS[attr['id']]
            # Source caches LV in param_on_calc_mod; stored deltas retain that snapshot.
            value = attr['value'] * row['py_arg'] + self._buff_level_bonus(attr, caster)
            changes.append((row['attr_name'], row['attr_type'], value))
            extras.append(attr.get('extra_value', 0) * row['py_arg'])
        cross_caster = existing is not None and spell is not None and existing.caster != caster.guid
        if existing is not None and not cross_caster:
            # Retained buff metadata must not change before an unsupported speed consumer refuses.
            ignored_rank = existing.buff_id != buff_id and buff_id < existing.buff_id
            if not ignored_rank and any(name == 'speed' for name, _, _ in changes + existing.attr_changes):
                self.speed.validate(hero)
            existing.ignore_control_reduce = ignore_control_reduce
        replacing = existing is not None and (existing.buff_id != buff_id or cross_caster)
        if replacing:
            if not cross_caster and buff_id < existing.buff_id:
                return None
            if not cross_caster or existing.buff_id == buff_id:
                amount += existing.amount
        elif existing is not None:
            if maximum > 1:
                # ``AddBuffFromProto``: a same-id buff with ``max_amount > 1`` goes through
                # ``ModifyBuffAmount(unit, buff, add_amount, left_duration=left_duration)``.
                self.modify_buff_amount(hero, buff_id, add_amount=amount, left_duration=max_duration)
                self._publish_source_event(hero.guid, 'ON_ADDED_BUFF', event_spell=spell, event_buff_id=buff_id)
                return existing
            if proto.get('is_reset_timer', True):
                self._prepare_buff_changes(hero, changes, True)
                self._refresh_buff(hero, existing, max_duration)
                self._publish_source_event(hero.guid, 'ON_ADDED_BUFF', event_spell=spell, event_buff_id=buff_id)
                return existing
            replacing = True
        if amount != 1 and maximum <= 1 and not replacing:
            _unsupported('multi-amount add for a single-amount buff')
        amount = min(maximum, amount)
        initial = [(name, kind, value * amount + extra)
                   for (name, kind, value), extra in zip(changes, extras)]
        inherit_durations = inherit_duration = None
        models = None
        if replacing:
            models = self._prepare_buff_changes(
                hero, self._buff_changes(existing, existing.amount, True), False, existing.guid)
        self._prepare_buff_changes(hero, initial, True, models=models)
        if replacing:
            if not cross_caster and existing.buff_id != buff_id:
                inherit_duration = (existing.expire or 0) - self.combat.tick
                if self._buff_timer_type(existing) == E['EBuffAmountTimerType']['MULTI_LOOP_TIMER']:
                    inherit_durations = [due - self.combat.tick for due in existing.each_amount_timers.values()
                                         if due > self.combat.tick]
            self.del_buff(hero, existing.buff_id, existing.guid)
            if buff_id in kit.buffs or proto.get('group_id') in kit.buff_groups:
                _unsupported('buff replacement callback installed a conflicting buff')
        buff = Buff(buff_id, self.combat.guids.allocate(), caster.guid, spell.spell_id if spell else None,
                    self.combat.tick + max_duration if max_duration else None,
                    max(max_duration, proto_max_duration),
                    amount=amount)
        buff.spell = spell
        buff.max_duration_origin = buff.max_duration
        buff.ignore_control_reduce = ignore_control_reduce
        kit.buffs[buff_id] = buff
        if proto.get('group_id'):
            kit.buff_groups[proto['group_id']] = buff_id
        for slot in forbid_slots:
            self.casting.set_forbid(hero.guid, slot, token=buff.guid)
        for name, kind, value in initial:
            self.speed.buff_change(hero, name, value, amount, True)
            self.attributes.modify(hero, name, kind, value, key=buff.guid, buff_id=buff_id)
        buff.attr_changes = changes
        buff.attr_extra_changes = extras
        if periodic:
            kit_buff_callbacks.apply(self, hero, buff, spell)
            if buff.is_released:
                return None
        if buff.expire is not None:
            self._reset_buff_timers(hero, buff, max_duration, inherit_durations, inherit_duration)
        for effect in proto.get('effect', []):
            if effect['name'] == 'silence':
                self.effects.apply(hero, buff, effect, spell)
                continue
            self.combat.guids.allocate()
            if not any(effect['name'] in {e['name'] for e in BUFFS[b.buff_id].get('effect', [])}
                       for b in kit.buffs.values() if b is not buff):
                left = (buff.expire or 0) - self.combat.tick
                self._emit('NotifyAddEffectAction', unit_ref(hero.guid), effect['name'], left,
                           buff.max_duration, False, effect.get('value'), buff.guid,
                           proto.get('show_combat_text', True))
        self.shields.resize(hero, buff, 0)
        if proto.get('notify_client'):
            left = (buff.expire if buff.expire is not None else 0) - self.combat.tick
            self._emit('NotifyAddBuff', unit_ref(hero.guid), unit_ref(buff.caster), buff_id, buff.guid,
                       left, buff.max_duration, buff.amount, buff.spell_id,
                       bool(proto.get('is_debuff') and proto.get('can_clear', True)), None)
        if spell is not None:
            self._publish_source_event(caster.guid, 'ON_ADD_BUFF', event_spell=spell, event_buff_id=buff_id, event_target=hero)
        if buff.is_released:
            return None
        if proto.get('is_debuff'):
            self._publish_source_event(hero.guid, 'ON_ADDED_DEBUFF', event_spell=spell, event_buff_id=buff_id)
            if spell is not None:
                self._publish_source_event(caster.guid, 'ON_ADD_DEBUFF', event_spell=spell,
                    event_buff_id=buff_id, event_target=hero)
            if buff.is_released:
                return None
        # ``buff_system.py:172-174``: the target's take-buff statistic runs before the
        # caster's make-buff statistic, and both precede ``_OnAddedBuff``.
        # Source gates on ``spell and spell.caster.is_hero``; ``caster`` is that hero here
        # (an omitted ``caster_guid`` is the internal self-buff convention).
        if spell is not None and hero.unit_type == 1:
            self._statistic_take_buff(hero, caster, buff, proto)
        if caster.unit_type == 1:
            self._statistic_make_buff(caster, hero, buff, proto, spell)
        self._publish_source_event(hero.guid, 'ON_ADDED_BUFF', event_spell=spell, event_buff_id=buff_id)
        return buff

    def _statistic_take_buff(self, hero, caster, buff, proto):
        """``statistic_comp.statisticTakeBuff`` on the buff target.

        Records the caster's recency in the friend/enemy buff map the source assist
        resolver reads, plus the victim-side speed-down control time. The achievement
        consumers are not ported.
        """
        record = (hero.take_recent_friend_buff if hero.faction == caster.faction
                  else hero.take_recent_enemy_buff)
        record[caster.guid] = self.combat.tick
        if self._speed_buff_value(proto) < 0:
            hero.be_controlled_time_detail['speed_down'] = (
                hero.be_controlled_time_detail.get('speed_down', 0) + buff.max_duration)

    def _statistic_make_buff(self, caster, hero, buff, proto, spell):
        """``statistic_comp.statisticMakeBuff`` on the buff caster.

        The achievement consumers of ``improve_detail``/``shield_count`` are not ported;
        the source counters and the shield record they read are recorded here.
        ``Buff.IsSpeedBuff`` resolves each ``attr`` id through ``AttrProto`` and returns
        the first ``speed`` value, so only an explicit ``speed`` row counts.
        """
        if proto.get('is_debuff'):
            caster.improve_detail[3] += 1
        if self._speed_buff_value(proto) < 0:
            caster.control_time_detail['speed_down'] = (
                caster.control_time_detail.get('speed_down', 0) + buff.max_duration)
        if proto.get('shield'):
            self._statistic_shield_add(caster, hero, buff, proto, spell)

    @staticmethod
    def _speed_buff_value(proto):
        """``Buff.IsSpeedBuff``: the value of the *first* ``speed`` attribute row, else 0."""
        from .kit_attributes import ATTR_PROTOS
        for attr in proto.get('attr', ()):
            if ATTR_PROTOS[attr['id']]['attr_name'] == 'speed':
                return attr['value']
        return 0

    def _statistic_shield_add(self, caster, hero, buff, proto, spell):
        """``statistic_comp.statisticShieldAdd``; self shields are not recorded."""
        if caster is hero or not buff.shield_effects:
            return
        record = self.heroes[hero.guid].shield_record.setdefault(proto['shield']['type'], {})
        record[buff.guid] = [self.combat.tick, buff.shield_effects[0].attr_value, caster, 0, spell]

    def _publish_source_event(self, guid, event, **arguments):
        self.events.publish(guid, event, arguments, catch_direct=True)

    def _buff_clock(self, hero):
        if (self.combat.heroes.get(hero.guid) is not hero or hero.guid not in self.heroes
                or self.combat.hero_identities.get(hero.guid) != (hero.unit_id, hero.actor_guid, hero.faction)
                or not hero.attributes.matches(hero)):
            _unsupported('buff mutation requires a registered kit hero')
        if any(getattr(hero, name, 1) != 1 for name in ('time_rate', 'time_scaling', 'buff_update_scale')):
            _unsupported('buff timers require the neutral unit clock')

    @staticmethod
    def _buff_timer_type(buff):
        proto = BUFFS[buff.buff_id]
        return proto.get('amount_timer_type', 1) if proto.get('max_amount', 1) > 1 else 1

    def _clear_buff_timers(self, buff):
        self._cancel_timer(buff.timer)
        for timer in buff.each_amount_timers:
            self._cancel_timer(timer)
        buff.timer = None
        buff.each_amount_timers.clear()

    def _arm_amount_timer(self, hero, buff, duration, each=False, reuse=None):
        delay = max(int(duration), 1) if reuse is None else int(duration)
        due = self.combat.tick + delay
        def elapsed():
            if self.heroes[hero.guid].buffs.get(buff.buff_id) is buff:
                self.modify_buff_amount(hero, buff.buff_id, add_amount=-1)
        timer = reuse
        if timer is None:
            timer = self._later(due, elapsed)
        elif delay > 0:
            self.timers.append((due, timer, elapsed))
        if each:
            buff.each_amount_timers[timer] = due
            buff.expire = max(buff.each_amount_timers.values())
        else:
            buff.timer, buff.expire = timer, due

    def _reset_buff_timers(self, hero, buff, duration, inherit_durations=None, inherit_duration=None):
        self._clear_buff_timers(buff)
        mode = self._buff_timer_type(buff)
        if mode == E['EBuffAmountTimerType']['MULTI_LOOP_TIMER']:
            durations = (inherit_durations if inherit_durations and len(inherit_durations) == buff.amount
                         else [duration] * buff.amount)
            for left in durations:
                self._arm_amount_timer(hero, buff, left, each=True)
        elif mode == E['EBuffAmountTimerType']['AMOUNT_LOOP_DECREMENT_REFRESH']:
            self._arm_amount_timer(hero, buff, duration)
        else:
            if mode == E['EBuffAmountTimerType']['REMAIN_TIMER'] and inherit_duration:
                duration = inherit_duration
            buff.expire = self.combat.tick + max(int(duration), 1)
            buff.timer = self._later(buff.expire, lambda: self.del_buff(hero, buff.buff_id, buff.guid))

    def _notify_buff_duration(self, hero, buff):
        if hero.human and BUFFS[buff.buff_id].get('notify_client'):
            self._emit('NotifyModifyBuffDuration', unit_ref(hero.guid), buff.buff_id, buff.guid,
                       (buff.expire or 0) - self.combat.tick, buff.max_duration)

    def _resize_amount_timers(self, hero, buff, add_amount, duration):
        if add_amount > 0 and not duration:
            return
        difference = buff.amount - len(buff.each_amount_timers)
        if difference > 0:
            for _ in range(difference):
                self._arm_amount_timer(hero, buff, duration, each=True)
        else:
            for _ in range(-difference):
                timer = min(buff.each_amount_timers, key=lambda key: (buff.each_amount_timers[key], key))
                self._cancel_timer(timer)
                del buff.each_amount_timers[timer]
            buff.expire = max(buff.each_amount_timers.values(), default=None)

    def _refresh_buff(self, hero, buff, duration):
        if not duration:
            return buff
        self._buff_clock(hero)
        self._reset_buff_timers(hero, buff, duration)
        # ResetBuffDuration restores the original display maximum even when the lifetime changes.
        self._notify_buff_duration(hero, buff)
        return buff

    @staticmethod
    def _buff_changes(buff, amount, include_extra=False):
        extras = buff.attr_extra_changes or [0] * len(buff.attr_changes)
        return [(name, kind, value * amount + (extra if include_extra else 0))
                for (name, kind, value), extra in zip(buff.attr_changes, extras)]

    def modify_buff_amount(self, hero, buff_id, add_amount=0, amount=0,
                           refresh_timer=True, left_duration=0):
        """ModifyBuffAmount on the neutral clock, including per-amount timer shapes."""
        self._buff_clock(hero)
        buff = self.heroes[hero.guid].buffs.get(buff_id)
        if buff is None:
            return None
        if buff.amount_callback_active:
            _unsupported('reentrant amount callbacks on the same buff are not ported')
        if buff.on_amount_change_callback and buff.attr_changes:
            _unsupported('attribute buff amount callbacks are not ported')
        if type(add_amount) is not int or type(amount) is not int or add_amount and amount:
            _unsupported('ambiguous or non-integral buff amount change')
        proto = BUFFS[buff.buff_id]
        maximum = proto.get('max_amount', 1)
        timer_type = proto.get('amount_timer_type', E['EBuffAmountTimerType']['REFRESH_TIMER'])
        if maximum <= 1:
            timer_type = E['EBuffAmountTimerType']['REFRESH_TIMER']
        if timer_type not in E['EBuffAmountTimerType'].values():
            _unsupported('unknown buff amount timer type')
        amount = min(maximum, buff.amount + add_amount if add_amount else amount)
        if amount < 0:
            _unsupported('negative resulting buff amounts are not ported')
        old_amount = buff.amount
        difference = amount - old_amount
        self.shields.prepare(hero, proto, self.combat.heroes[buff.caster])
        changes = self._buff_changes(buff, abs(difference), amount == 0) if difference else []
        self._prepare_buff_changes(hero, changes, difference > 0, buff.guid)
        buff.amount = amount
        if difference and buff.on_amount_change_callback:
            buff.amount_callback_active = True
            try:
                buff.on_amount_change_callback(*buff.on_amount_change_callbackargs)
            finally:
                buff.amount_callback_active = False
            if buff.is_released:
                return None
            if self.heroes[hero.guid].buffs.get(buff_id) is not buff or buff.amount != amount:
                _unsupported('amount callback changed its owning buff')
            self.shields.prepare(hero, proto, self.combat.heroes[buff.caster])
        self.shields.resize(hero, buff, old_amount)
        for name, kind, value in changes:
            self.speed.buff_change(hero, name, value, abs(difference), difference > 0)
            self.attributes.modify(hero, name, kind, value, is_add=difference > 0,
                                   key=buff.guid, buff_id=buff.buff_id)
        if difference:
            self._buff_amount_changed(hero, buff, old_amount, amount)
        if amount == 0:
            self.del_buff(hero, buff_id, buff.guid)
            return None
        if not difference:
            duration = left_duration or buff.max_duration
            if timer_type == E['EBuffAmountTimerType']['REFRESH_TIMER']:
                return self._refresh_buff(hero, buff, duration)
            if timer_type == E['EBuffAmountTimerType']['MULTI_LOOP_TIMER']:
                for _ in range(max(add_amount, 0)):
                    if not buff.each_amount_timers:
                        break
                    timer = min(buff.each_amount_timers, key=lambda key: (buff.each_amount_timers[key], key))
                    self._cancel_timer(timer)
                    del buff.each_amount_timers[timer]
                    self._arm_amount_timer(hero, buff, duration, each=True, reuse=timer)
                if add_amount > 0:
                    self._notify_buff_duration(hero, buff)
            elif timer_type == E['EBuffAmountTimerType']['AMOUNT_LOOP_DECREMENT_REFRESH']:
                if buff.timer is not None:
                    self._cancel_timer(buff.timer)
                    self._arm_amount_timer(hero, buff, duration, reuse=buff.timer)
                self._notify_buff_duration(hero, buff)
            return buff
        if not refresh_timer:
            return buff
        if timer_type == E['EBuffAmountTimerType']['REFRESH_TIMER']:
            return self._refresh_buff(hero, buff, buff.max_duration)
        if timer_type == E['EBuffAmountTimerType']['MULTI_LOOP_TIMER']:
            self._resize_amount_timers(hero, buff, add_amount, left_duration)
        elif timer_type == E['EBuffAmountTimerType']['AMOUNT_LOOP_DECREMENT_REFRESH'] and buff.timer is not None:
            self._cancel_timer(buff.timer)
            self._arm_amount_timer(hero, buff, buff.max_duration, reuse=buff.timer)
        return buff

    def _buff_amount_changed(self, hero, buff, old_amount, new_amount):
        buff.amount_callback_active = True
        try:
            self.publish(hero.guid, 'ON_BUFF_AMOUNT_MODYFY', event_buff=buff,
                         event_old_amount=old_amount, event_new_amount=new_amount)
        finally:
            buff.amount_callback_active = False
        if buff.is_released or self.heroes[hero.guid].buffs.get(buff.buff_id) is not buff or buff.amount != new_amount:
            _unsupported('amount event changed its owning buff')
        if BUFFS[buff.buff_id].get('notify_client'):
            self._emit('NotifyModifyBuffAmount', unit_ref(hero.guid), unit_ref(buff.caster),
                       buff.buff_id, buff.guid, buff.amount)

    def del_buff(self, hero, buff_id, buff_guid=None):
        kit = self.heroes[hero.guid]
        buff = kit.buffs.get(buff_id)
        if buff is None or (buff_guid is not None and buff.guid != buff_guid):
            return
        try:
            if buff.on_before_del_callback:
                buff.on_before_del_callback(buff, *buff.on_before_del_callbackargs)
        except Exception:
            logging.getLogger(__name__).exception('buff pre-delete callback failed: %s', buff_id)
        forbid_slots = self._forbid_icon_slots(kit, BUFFS[buff_id].get('forbid_icon', ()))
        changes = self._buff_changes(buff, buff.amount, True) if buff.amount else []
        self._prepare_buff_changes(hero, changes, False, buff.guid)
        self._clear_buff_timers(buff)
        del kit.buffs[buff_id]
        if BUFFS[buff_id].get('group_id'):
            kit.buff_groups.pop(BUFFS[buff_id]['group_id'], None)
        self.effects.remove(hero, buff)
        for effect in BUFFS[buff_id].get('effect', []):
            if effect['name'] == 'silence':
                continue
            if not any(effect['name'] in {e['name'] for e in BUFFS[b.buff_id].get('effect', [])}
                       for b in kit.buffs.values()):
                self._emit('NotifyDelEffectAction', unit_ref(hero.guid), effect['name'])
        self.shields.clear(hero, buff)
        for name, kind, value in changes:
            self.speed.buff_change(hero, name, value, buff.amount, False)
            self.attributes.modify(hero, name, kind, value, is_add=False,
                                   key=buff.guid, buff_id=buff_id)
        if BUFFS[buff_id].get('notify_client'):
            self._emit('NotifyDelBuff', unit_ref(hero.guid), buff_id, buff.guid, unit_ref(buff.caster))
        for slot in forbid_slots:
            self.casting.cancel_forbid(hero.guid, slot, buff.guid)
        if buff.on_del_callback:
            buff.on_del_callback(*buff.on_del_callbackargs)
        self.publish(hero.guid, 'ON_DELETED_BUFF', event_buff_id=buff_id, event_buff=buff)
        buff.is_released = True
        buff.on_del_callback = None
        buff.on_del_callbackargs = ()
        buff.on_before_del_callback = None
        buff.on_before_del_callbackargs = ()
        buff.on_amount_change_callback = None
        buff.on_amount_change_callbackargs = ()

    # -- displacement ---------------------------------------------------------

    def teleport(self, hero, x, y, z, orientation):
        """``Action_Teleport`` to a fixed point measured clear by native IsObstacle (v12)."""
        engine = self.combat
        hero.x, hero.z = x, z
        hero.orientation = orientation
        hero.pos_snapshot.append((x, z))
        lane = engine.runtime.lanes.get(hero.guid) if engine.runtime else None
        if lane is not None:
            movement = lane.movement
            movement.x, movement.z = x, z
            movement.direction = movement.last_input_ms = None
            if movement.mapper is not None:
                movement.mapper.x, movement.mapper.z = x, z
                movement.mapper.reset_trace()
        self._emit('NotifyTeleport', unit_ref(hero.guid), vector((x, y, z)), orientation)
        self.publish(hero.guid, 'ON_TELEPORT')

    def snapshot(self):
        return dict(heroes={guid: dict(slots=dict(kit.slots), cooldowns=dict(kit.cooldowns),
                                       cooldown_starts=dict(kit.cooldown_starts), amounts=dict(kit.amounts),
                                       amount_start=kit.amount_start, amount_timer=kit.amount_timer,
                                       forbids={key: sorted(value) for key, value in kit.forbids.items()},
                                       costs=dict(kit.costs),
                                       cur_spell=kit.cur_spell.spell_id if kit.cur_spell else None,
                                       in_channel=kit.in_channel, buffs=sorted(kit.buffs))
                            for guid, kit in self.heroes.items()},
                    results=list(self.results), timers=len(self.timers), random=self.random.snapshot())

    def close(self):
        self.inborn.close()
        self.speed.close()
        self.switching.close()
        self.coroutines.close()
        self.animations.close()
        self.events.close()
        self.command_caches.clear()
        for guid, kit in self.heroes.items():
            for spell in (kit.cur_spell, kit.parallel_spell):
                if spell is not None:
                    spell.status = 0
                    spell.immune_temple_id = None
            kit.cur_spell = kit.parallel_spell = None
            kit.in_channel = False
            if kit.effects:
                self.combat.heroes[guid].active_combat_effects = frozenset()
                self.combat.heroes[guid].active_effect_name = None
            for buff in kit.buffs.values():
                for effect in buff.effects:
                    effect.is_apply = False
                    effect.buff = None
                buff.effects.clear()
            kit.effects.clear()
            kit.immunes.clear()
        self.timers.clear()
        self.heroes.clear()
