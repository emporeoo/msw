"""Bounded source-derived buy/compose/sell on the existing match state and journal."""
from copy import deepcopy
from dataclasses import dataclass, field
import json
import logging
import math
from pathlib import Path

from .building_entities import unit_ref
from .hero_select import notify_frame
from .pregame import client_values

DATA = json.loads(Path(__file__).with_name('equipment_data.json').read_text())
ITEMS = {int(key): row for key, row in DATA['items'].items()}
LOG = logging.getLogger(__name__)


@dataclass
class Inventory:
    items: list = field(default_factory=lambda: [None] * 6)
    banned: tuple = ()
    forbid_buy: bool = False
    forbid_effect: list = field(default_factory=list)
    activated: bool = False


class Equipment:
    def __init__(self, combat):
        self.combat = combat
        self.inventories = {guid: Inventory() for guid in combat.heroes}
        self.refusals = 0

    def slots(self, guid):
        with self.combat.lock:
            return list(self.inventories[guid].items)

    def result_slots(self, guid):
        with self.combat.lock:
            state = self.inventories[guid]
            # Untouched units retain the accepted pre-equipment result representation.
            return list(state.items) if state.activated else []

    def refuse(self, opcode, reason):
        if self.refusals < 32:
            LOG.info('equipment refused opcode=%s reason=%s', opcode, reason)
            self.refusals += 1
        return dict(method='NotifyBuyEquipment' if opcode == 496 else 'NotifySellEquipment',
                    opcode=opcode, applied=False, ignored_reason=reason, persisted=False)

    def receive(self, frame, movement):
        if frame.method_index != 7:
            return None
        values = client_values(frame)
        opcode = values[-1]
        if opcode not in (496, 497):
            return None
        if len(values) != 3:
            with self.combat.lock:
                return self.refuse(opcode, 'shape')
        return self.apply(movement, opcode, values[0], values[1])

    def _compose(self, items, proto, used=None):
        used = [] if used is None else used
        missing = list(proto['sub_items'])
        for slot, item in enumerate(items):
            if slot not in used and item in missing:
                missing.remove(item)
                used.append(slot)
        for item in missing:
            self._compose(items, ITEMS[item], used)
        return used

    def apply(self, movement, opcode, ref, arg):
        combat = self.combat
        with combat.lock:
            if opcode not in (496, 497):
                return self.refuse(opcode, 'opcode')
            if combat.closed or combat.game_over:
                return self.refuse(opcode, 'closed')
            guid = getattr(movement, 'unit_guid', None)
            hero = combat.heroes.get(guid)
            if (hero is None or not hero.human or combat.attacks.owners.get(guid) is not movement
                    or movement.actor_guid != hero.actor_guid
                    or combat.hero_identities.get(guid) != (hero.unit_id, hero.actor_guid, hero.faction)
                    or ref != unit_ref(guid)):
                return self.refuse(opcode, 'owner')
            runtime = combat.runtime
            if runtime is not None and (runtime.closed or guid not in runtime.lanes
                                        or runtime.lanes[guid].movement is not movement):
                return self.refuse(opcode, 'detached_lane')
            if type(arg) is not int:
                return self.refuse(opcode, 'argument')
            state = self.inventories[guid]
            if state.forbid_effect:
                return self.refuse(opcode, 'unsupported_effect')
            items = state.items
            if len(items) != 6 or any(x is not None and (type(x) is not int or x not in ITEMS) for x in items):
                return self.refuse(opcode, 'inventory')
            if (not hero.attributes.matches(hero) or type(hero.gold) not in (int, float)
                    or not math.isfinite(hero.gold) or not 0 <= hero.gold <= 2147483647
                    or not math.isfinite(hero.health) or hero.max_health <= 0):
                return self.refuse(opcode, 'state')
            if opcode == 496:
                if state.forbid_buy:
                    return self.refuse(opcode, 'forbid_buy')
                if arg == 2000:
                    return self.refuse(opcode, 'forbidden')
                if arg not in ITEMS or ITEMS[arg]['type'] not in (1, 2, 3, 4, 5, 6):
                    return self.refuse(opcode, 'unsupported_item')
                if arg in state.banned:
                    return self.refuse(opcode, 'banned')
                proto = ITEMS[arg]
                consumed = self._compose(items, proto)
                cost = max(proto['cost'] - sum(ITEMS[items[s]]['cost'] for s in consumed), 0)
                if hero.gold < cost:
                    return self.refuse(opcode, 'gold')
                if not consumed and None not in items:
                    return self.refuse(opcode, 'capacity')
                final = list(items)
                for slot in consumed:
                    final[slot] = None
                slot = final.index(None)
                final[slot] = arg
                gold = hero.gold - cost
                changes = [(ITEMS[items[s]], -1) for s in consumed] + [(proto, 1)]
                notification = (unit_ref(guid), consumed, int(gold), arg, slot, [])
            else:
                if not 0 <= arg < 6:
                    return self.refuse(opcode, 'slot')
                item = items[arg]
                if item is None:
                    return self.refuse(opcode, 'empty_slot')
                proto = ITEMS[item]
                gold = hero.gold + int(proto['cost'] * proto['sell_ratio'])
                final = list(items)
                final[arg] = None
                changes = [(proto, -1)]
                notification = (unit_ref(guid), [arg], gold, 0, -1, [])
            # Prepare every new model value and packet before committing the transaction.
            model = deepcopy(hero.attributes)
            health = hero.health
            frames, attrs = [], []
            for proto, sign in changes:
                for attr in proto['attrs']:
                    name = attr['name']
                    old = model.effective(name)
                    model.mods[name].add('val', sign * attr['value'])
                    new = model.effective(name)
                    if name == 'max_health' and not hero.is_dead:
                        scaled = health / old * new
                        if scaled != health:
                            health = min(scaled, new - hero.death_energy)
                            frames.append(('NotifyUnitHealth', notify_frame(unit_ref(guid), max(health, 0), True, 255)))
                    attrs.append(name)
            frames.append(('NotifyModifyEquipment', notify_frame(*notification, 265)))
            hero.attributes, hero.health, hero.gold = model, health, gold
            combat.economy._sync_derived(hero)
            state.items, state.activated = final, True
            combat.events.extend(frames)
            for name in attrs:
                combat.economy.queue_mod(guid, name)
            return dict(method='NotifyBuyEquipment' if opcode == 496 else 'NotifySellEquipment',
                        opcode=opcode, unit_guid=guid, applied=True, persisted=False)

    def close(self):
        self.inventories.clear()
