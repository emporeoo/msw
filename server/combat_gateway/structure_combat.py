"""Map structure dependencies and fountain healing on the existing match clock."""
import math

from .building_entities import unit_ref
from .hero_select import notify_frame
from .tower_combat import STRUCTURES

PROTECTION_BUFF = 100036
SKIPPED = (65, 67)  # ``InitTowersAttackOrder`` skips BUILDING_DOOR and BUILDING_GOD only


class StructureCombat:
    def __init__(self, towers):
        self.towers = towers
        self.combat = towers.combat
        self.buildings = towers.buildings
        self.remaining = {}
        self.dependents = {}
        self.all_pre_die = {}
        self.protected = {}
        self.dead = set()
        self.inside = {}
        self.next_check = 200
        self.closed = False
        for row in STRUCTURES['placements']:
            guid = row['guid']
            if self.buildings.catalog[guid]['sub_type'] in SKIPPED:
                continue
            prerequisites = list(row['pre_die_guids'])
            self.remaining[guid] = prerequisites
            self.all_pre_die[guid] = row['all_pre_die']
            if not prerequisites:
                continue
            key = self.buildings.guids.allocate()
            self.protected[guid] = key
            self.buildings._emit('NotifyAddImmune', notify_frame(unit_ref(guid), key, 104, 669))
            # ``notify_client`` buff, no spell: caster is the building; an untimed buff's
            # left duration is ``GetExpire() (0) - total_tick_time``; max 0, amount 1.
            self.buildings._emit('NotifyAddBuff', notify_frame(
                unit_ref(guid), unit_ref(guid), PROTECTION_BUFF, key, -self.combat.tick,
                0, 1, None, False, None, 661))
            for predecessor in prerequisites:
                self.dependents.setdefault(predecessor, []).append(guid)
        for guid in (41, 42):
            self.buildings._emit('NotifyAddImmune', notify_frame(unit_ref(guid), guid, 102, 669))
        self.buildings.on_building_die = self.on_death

    def on_death(self, guid):
        if self.closed or guid in self.dead:
            return
        self.dead.add(guid)
        for dependent in self.dependents.get(guid, ()):
            pending = self.remaining[dependent]
            if guid in pending:
                pending.remove(guid)
            if dependent in self.protected and (not pending or not self.all_pre_die[dependent]):
                key = self.protected.pop(dependent)
                self.buildings._emit('NotifyDelImmune', notify_frame(unit_ref(dependent), key, 670))
                self.buildings._emit('NotifyDelBuff', notify_frame(
                    unit_ref(dependent), PROTECTION_BUFF, key, unit_ref(dependent), 662))

    def update(self, now):
        if self.closed or self.combat.game_over:
            return
        for guid, due in list(self.inside.items()):
            hero = self.combat.heroes[guid]
            if hero.is_dead:
                self.inside.pop(guid)
                continue
            if now < due:
                continue
            self.inside[guid] = now + STRUCTURES['heal']['period_ms']
            if hero.fake_dead or getattr(hero, 'no_regen', False):
                continue
            if hero.health != hero.max_health:
                amount = min(hero.max_health * STRUCTURES['heal']['health_factor'],
                             hero.max_health - hero.health)
                self.combat.economy.modify_health(hero, amount)
                self.combat.events.append(('NotifyUnitCure',
                    notify_frame(unit_ref(guid), int(hero.health), int(amount), 259)))
            if hero.mana != hero.max_mana:
                amount = min(hero.max_mana * STRUCTURES['heal']['mana_factor'],
                             hero.max_mana - hero.mana)
                self.combat.economy.modify_mana(hero, amount)
        if now < self.next_check:
            return
        self.next_check = now + STRUCTURES['heal']['check_ms']
        for hero in self.combat.heroes.values():
            inside = not hero.is_dead and any(
                hero.faction == faction and math.hypot(hero.x-x, hero.z-z) < radius
                for x, z, radius, faction in STRUCTURES['heal']['triggers'])
            if inside == (hero.guid in self.inside):
                continue
            if inside:
                self.inside[hero.guid] = now + STRUCTURES['heal']['period_ms']
            else:
                self.inside.pop(hero.guid, None)
            self.combat.events.append(('NotifyQuanshuiStatus',
                notify_frame(unit_ref(hero.guid), inside, 408)))

    def regen(self, delta):
        if self.closed or self.combat.game_over:
            return
        for guid, record in self.buildings.units.items():
            if guid not in self.buildings.catalog or self.buildings.catalog[guid]['sub_type'] != 61:
                continue
            if record.get('is_dead'):
                continue
            row = self.towers.pinned(guid)
            amount = row['attr'].get('health_regen', 0) * delta / 5000.0
            self.buildings.hp[guid] = min(self.towers.max_hp(guid), self.buildings.hp[guid] + amount)

    def close(self):
        self.closed = True
        self.buildings.on_building_die = None
        self.remaining.clear()
        self.dependents.clear()
        self.all_pre_die.clear()
        self.protected.clear()
        self.dead.clear()
        self.inside.clear()
        self.towers = self.combat = self.buildings = None
