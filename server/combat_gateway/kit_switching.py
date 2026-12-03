"""Source default QWER switching and automatic return on the neutral unit clock."""
import json
import math
from pathlib import Path

DATA = json.loads(Path(__file__).with_name('kit_switch_data.json').read_text())


class KitSwitching:
    def __init__(self, core):
        self.core = core
        self.records = {}
        self.timers = {}
        self.locks = {}
        self.durations = {}
        self.objects = {}
        self.closed = False

    def _flag(self, sid, name, default=0):
        return DATA['spells'].get(str(sid), {}).get(name, default)

    def _owner(self, guid, slot):
        from .combat_damage import UnsupportedCombat
        hero = self.core.combat.heroes.get(guid)
        if self.closed or hero is None or slot not in ('spl1', 'spl2', 'spl3', 'spl4'):
            raise UnsupportedCombat('switching requires a registered QWER slot')
        self.core._buff_clock(hero)
        kit = self.core.heroes[guid]
        if slot not in kit.slots:
            raise UnsupportedCombat('unknown switch slot')
        return kit

    def _object(self, guid, sid, slot):
        from .kit_core import Spell
        key = guid, sid
        if key not in self.objects:
            self.objects[key] = Spell(sid, slot, self.core.combat.guids.allocate(), caster_guid=guid)
        self.objects[key].slot = slot
        return self.objects[key]

    def has_switched(self, guid, slot):
        return bool(self.records.get((guid, slot)))

    def switch(self, guid, slot):
        kit = self._owner(guid, slot)
        from .kit_core import SPELLS
        target = SPELLS[kit.slots[slot]].get('switch_id')
        if not target:
            return None
        return self._switch(guid, slot, target, True)

    def switch_index(self, guid, slot):
        """``spellGetSwitchIndex(slot)``: the length of the slot's switch record."""
        return len(self.records.get((guid, slot), ()))

    def switch_atk(self, guid, depth=1, *, switch_id=None, use_cancel=True):
        """``SwitchSpell(unit, 'atk1', ...)`` with ``spellSwitchSlot`` on the neutral clock.

        A positive ``depth`` walks the ``switch_id`` chain that many steps forward, a
        negative ``depth`` pops ``|depth|`` recorded ids, and an explicit ``switch_id``
        (the ``CancelSwitch`` return path) records the current spell and switches to it.
        ``SwitchSpell`` zeroes ``atk_index``/``last_normal_attack_time`` for ``atk1``
        (``spell_system.py:172-174``), which is the basic-attack combo state here, and
        starts the ``_WaitForCancelSwitch`` auto-return when the target pins a
        ``cancel_switch_time`` (``:218-224``). ``spellResetNormalAttack``'s max-cooldown and
        ``normal_attack_count`` writes are not modelled; the basic-attack driver accepts
        only 100101, whose three-animation count matches it.
        """
        from .building_entities import unit_ref
        from .combat_damage import UnsupportedCombat
        from .kit_core import SPELLS, E
        from .hero_select import notify_frame
        core, combat = self.core, self.core.combat
        hero = combat.heroes.get(guid)
        if self.closed or hero is None or guid not in self.core.heroes:
            raise UnsupportedCombat('atk1 switching requires a registered kit hero')
        self.core._buff_clock(hero)
        kit = self.core.heroes[guid]
        # The port tracks the ordinary attack on ``HeroState.current_atk1`` rather than
        # ``kit.slots``; source's ``spell_slot_dict['atk1']`` is the same slot.
        current = hero.current_atk1
        if current not in SPELLS:
            raise UnsupportedCombat('atk1 switching requires a learned atk1 slot')
        if switch_id is None and (type(depth) is not int or depth == 0):
            raise UnsupportedCombat('atk1 switch depth must be a nonzero integer')
        if switch_id is not None and type(switch_id) is not int:
            raise UnsupportedCombat('atk1 switch id must be an integer')
        if type(use_cancel) is not bool:
            raise UnsupportedCombat('atk1 switch cancel flag must be a boolean')
        key = guid, 'atk1'
        record = list(self.records.get(key, ()))
        initial = self._atk_id(guid, record[0]) if record else 0
        target = None
        if switch_id is not None:
            target = switch_id
            record.append(current)
        elif depth > 0:
            record.append(current)
            proto = SPELLS[current]
            for index in range(depth):
                if 'switch_id' not in proto:
                    raise UnsupportedCombat('atk1 switch chain ends before the requested depth')
                target = proto['switch_id']
                if index < depth - 1:
                    record.append(target)
                    proto = SPELLS[target]
        else:
            for _ in range(-depth):
                if not record:
                    break
                target = record.pop()
            if not target:
                raise UnsupportedCombat('atk1 switch chain has no earlier entry')
        target = self._atk_id(guid, target)
        if target not in SPELLS:
            raise UnsupportedCombat('atk1 switch target is not a loaded spell')
        if (not SPELLS[target].get('active', True)
                or SPELLS[target].get('spell_type') != E['ESpellType']['NORMAL']):
            raise UnsupportedCombat('atk1 switching only models active ordinary attacks')
        if initial == target and SPELLS[initial].get('is_reset_cd_on_switch_done'):
            raise UnsupportedCombat('atk1 switch-back cooldown reset is not ported')
        gcd = self._flag(target, 'switch_gcd') or SPELLS[target].get('switch_gcd', 0)
        cancel = self._flag(target, 'cancel_switch_time')
        if cancel is None:
            cancel = SPELLS[target].get('cancel_switch_time')
        if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0
               for value in (gcd, cancel if cancel is not None else 0)):
            raise UnsupportedCombat('unsupported atk1 switch timing')
        if gcd:
            # ``StartSpellCooldown`` on an ordinary-attack id is not ported; refuse before
            # any switch state changes (no loaded atk1 row has a ``switch_gcd``).
            raise UnsupportedCombat('atk1 switch_gcd cooldown is not ported')
        cancel = cancel or 0
        # ``SwitchSpell`` zeroes ``atk_index`` and ``last_normal_attack_time`` first.
        combat.attacks.combo[guid] = (0, 0)
        reset = False
        if initial == target:
            # ``_spellSwitchBack``: bump the cancel lock; no reset without the flag.
            self.records.pop(key, None)
            if key in self.locks:
                self.locks[key] += 1
        elif record:
            self.records[key] = record
        else:
            # ``spellSwitchSlot`` deletes ``spell_switch_record[slot]`` when the chain
            # empties, so a full walk-back leaves no record at all.
            self.records.pop(key, None)
        previous = current
        hero.current_atk1 = target
        old_key, new_key = core.cooldown_key(previous), core.cooldown_key(target)
        if SPELLS[previous].get('share_cd'):
            for mapping in (kit.cooldown_starts, kit.cooldowns):
                if mapping.get(old_key):
                    mapping[new_key] = mapping[old_key]
                else:
                    mapping.pop(new_key, None)
            reset = True
        if reset:
            cooldown = max(0, kit.cooldowns.get(new_key, 0) - combat.tick)
        else:
            # No ``switch_gcd`` (refused above) and the target is an ordinary attack, so
            # source reports the previous spell's remaining cooldown.
            cooldown = max(0, kit.cooldowns.get(old_key, 0) - combat.tick)
        if key not in self.records:
            cancel = 0
        combat.events.append(('NotifyUISwitchSpell', notify_frame(unit_ref(guid), 'atk1', target,
                              core.spell_distance(guid, target), cancel, cooldown, DATA['opcode'])))
        core.touch_amount_timer(guid, target)
        pending = self.timers.pop((guid, previous), None)
        if pending is not None:
            core._cancel_timer(pending)
        if use_cancel and cancel:
            self.locks[key] = self.locks.get(key, -1) + 1
            lock = self.locks[key]
            delay = cancel + gcd
            self.durations[guid, target] = delay, combat.tick + delay

            def elapsed():
                self.timers.pop((guid, target), None)
                if self.closed or self.locks.get(key) != lock:
                    return
                # ``CancelSwitch`` with ``use_cancel_depth`` False returns to record[0].
                back = self.records.get(key)
                if back:
                    self.switch_atk(guid, switch_id=self._atk_id(guid, back[0]), use_cancel=False)
                core._publish_source_event(guid, 'ON_AUTO_SWITCH_BACK', event_caster=combat.heroes[guid],
                                           event_spell_slot='atk1', event_pre_switch_id=target)
            self.timers[guid, target] = core._later(combat.tick + max(1, int(delay)), elapsed)
        result = self._object(guid, target, 'atk1')
        core._publish_source_event(guid, 'ON_SWITCH_SPELL', event_caster=hero,
                     event_spell_slot='atk1', event_switch_spell=result,
                     pre_spell=self._object(guid, previous, 'atk1'))
        return result

    def _atk_id(self, guid, spell_id):
        """``spellGetCurId`` for an ordinary attack: a loaded id resolves to itself.

        The ordinary-attack rows carry no ``next_learn_spell``, so ``current_spell_id``
        (which walks the learning chain) is only the fallback.
        """
        from .kit_core import SPELLS
        return spell_id if spell_id in SPELLS else self.core.current_spell_id(guid, spell_id)

    def cancel(self, guid, slot):
        self._owner(guid, slot)
        record = self.records.get((guid, slot))
        if not record:
            return False
        target = self.core.current_spell_id(guid, record[0])
        if target is None:
            from .combat_damage import UnsupportedCombat
            raise UnsupportedCombat('switch return spell is no longer registered')
        self._switch(guid, slot, target, False)

    def _switch(self, guid, slot, target, use_cancel):
        from .building_entities import unit_ref
        from .combat_damage import UnsupportedCombat
        from .kit_core import SPELLS, E
        from .hero_select import notify_frame
        core, combat = self.core, self.core.combat
        kit = self._owner(guid, slot)
        old = kit.slots[slot]
        if (target not in kit.switches or kit.switches[target] != slot
                or target in kit.slots.values()):
            raise UnsupportedCombat('switch target requires its own registered variant')
        if any(not SPELLS[sid].get('active', True) or SPELLS[sid].get('spell_type') == E['ESpellType']['NORMAL']
               for sid in (old, target)):
            raise UnsupportedCombat('passive and ordinary attack switching are not ported')
        gcd = self._flag(target, 'switch_gcd')
        duration = self._flag(target, 'cancel_switch_time')
        if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in (gcd, duration)):
            raise UnsupportedCombat('unsupported switch timing')
        key = guid, slot
        record = list(self.records.get(key, ()))
        initial = core.current_spell_id(guid, record[0]) if record else 0
        record.append(old)
        reset = False
        if initial == target:
            self.records.pop(key, None)
            if key in self.locks:
                self.locks[key] += 1
            if self._flag(initial, 'is_reset_cd_on_switch_done'):
                for sid in record:
                    current = core.current_spell_id(guid, sid)
                    if current is not None:
                        core.reset_cooldown(guid, current)
                core.start_cooldown(guid, initial, notify=False)
                reset = True
        else:
            self.records[key] = record
        kit.slots[slot] = target
        kit.switches.pop(target)
        kit.switches[old] = slot
        old_key, new_key = core.cooldown_key(old), core.cooldown_key(target)
        if self._flag(old, 'share_cd'):
            for mapping in (kit.cooldown_starts, kit.cooldowns):
                if mapping.get(old_key):
                    mapping[new_key] = mapping[old_key]
                else:
                    mapping.pop(new_key, None)
            reset = True
        if not reset and gcd:
            core.start_cooldown(guid, target, gcd, notify=False)
            cooldown = gcd
        else:
            cooldown = max(0, kit.cooldowns.get(new_key, 0) - combat.tick)
        if key not in self.records:
            duration = 0
        combat.events.append(('NotifyUISwitchSpell', notify_frame(unit_ref(guid), slot, target,
                              core.spell_distance(guid, target), duration, cooldown, DATA['opcode'])))
        core.touch_amount_timer(guid, target)
        previous = self.timers.pop((guid, old), None)
        if previous is not None:
            core._cancel_timer(previous)
        if use_cancel and duration:
            self.locks[key] = self.locks.get(key, -1) + 1
            lock = self.locks[key]
            delay = duration + gcd
            self.durations[guid, target] = delay, combat.tick + delay
            def elapsed():
                self._owner(guid, slot)
                self.timers.pop((guid, target), None)
                if self.locks[key] == lock:
                    self.cancel(guid, slot)
                    core._publish_source_event(guid, 'ON_AUTO_SWITCH_BACK', event_caster=combat.heroes[guid],
                                 event_spell_slot=slot, event_pre_switch_id=target)
            self.timers[guid, target] = core._later(combat.tick + max(1, int(delay)), elapsed)
        result = self._object(guid, target, slot)
        core._publish_source_event(guid, 'ON_SWITCH_SPELL', event_caster=combat.heroes[guid], event_spell_slot=slot,
                     event_switch_spell=result, pre_spell=self._object(guid, old, slot))
        return result

    def close(self):
        self.closed = True
        for timer in self.timers.values():
            self.core._cancel_timer(timer)
        for mapping in (self.records, self.timers, self.locks, self.durations, self.objects):
            mapping.clear()
