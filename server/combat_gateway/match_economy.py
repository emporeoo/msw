"""Passive gold/EXP, level-up, regeneration and spell points (Phase 7G-2B).

Every value comes from ``economy_data.json``, which
``analysis/phase7g2b-economy-leveling/extract_economy_data.py`` derives from the
recovered client tables with the project's constrained AST literal reader. No
recovered module is imported and no constant is retyped here.

Ownership: one :class:`MatchEconomy` per match, created with
:class:`~server.combat_gateway.combat_damage.CombatDamage` and driven only by
:class:`~server.combat_gateway.match_runtime.MatchRuntime`. It never sends; it
appends source-shaped notifications to the combat event journal, which the
runtime copies into the match journal for the owning session to drain.
"""
import json
from pathlib import Path

from .building_entities import unit_ref
from .hero_select import notify_frame

DATA = json.loads(Path(__file__).with_name('economy_data.json').read_text())
SALARY = DATA['salary']
EXP = DATA['exp']
CODES = DATA['constants']['attr_codes']
OPCODES = DATA['opcodes']
UNIT_MAX_LEVEL = DATA['constants']['unit_max_level']
MAX_ATK_SPEED = DATA['constants']['max_atk_speed']
RES_MANA = DATA['constants']['res_types']['MANA']

# Source `InitGoldExpPerSec` reads the rate list and the change points in the
# same order and pops one of each per 1000 ms phase call.
GOLD_POINTS = tuple(SALARY['gold']['change_points_ms'])
GOLD_RATES = tuple(SALARY['gold']['val_per_sec'])
EXP_POINTS = tuple(SALARY['exp']['change_points_ms'])
EXP_RATES = tuple(SALARY['exp']['val_per_sec'])
LEVEL_DIFF = tuple(EXP['level_diff']['rows'])
LEVEL_DIFF_UNIT_TYPE = EXP['level_diff']['unit_type']
EXP_PER_LV = {int(level): value for level, value in EXP['exp_per_lv'].items()}


def level_need(level):
    """``core_env.GetLvExp`` on the map's ``exp_per_lv`` key."""
    return EXP_PER_LV.get(level)


class MatchEconomy:
    """Match-owned passive economy state, copy-on-create per match."""

    def __init__(self, combat):
        self.combat = combat
        self.gold_points = list(GOLD_POINTS)
        self.gold_rates = list(GOLD_RATES)
        self.exp_points = list(EXP_POINTS)
        self.exp_rates = list(EXP_RATES)
        self.gold_per_msec = 0.0
        self.exp_per_msec = 0.0
        self.newbie_gold_ratio = SALARY['newbie_ratio']
        self.newbie_exp_ratio = SALARY['newbie_ratio']
        self.gold_change_points_consumed = 0
        self.exp_change_points_consumed = 0
        self.salary_phases = 0
        self.salary_exp_phases = 0
        self.regen_phases = 0
        self.level_ups = 0
        self.mod_queue = {}
        self.mod_frames = 0
        self.hero_average_level = 1.0
        self.hero_average_level_f1 = 1.0
        self.hero_average_level_f2 = 1.0

    # -- helpers -----------------------------------------------------------

    def heroes(self):
        """``GetAllHeroes``: every hero, in match creation order."""
        return list(self.combat.heroes.values())

    def _emit(self, name, frame, recipient=None):
        events = self.combat.events
        if recipient is not None:
            self.combat.event_recipients[len(events)] = recipient
        events.append((name, frame))

    def _sync_derived(self, hero):
        model = hero.attributes
        hero.max_health = model.effective('max_health')
        hero.max_mana = model.effective('max_mana')
        hero.max_res = model.effective('max_res')
        hero.attack_damage = model.effective('atk_damage')
        hero.attack_speed = model.effective('atk_speed')

    # -- source modify helpers ---------------------------------------------

    def modify_health(self, hero, amount, notify=True):
        """``mod_system.ModifyUnitHealth`` with the source clamps."""
        if hero.is_dead:
            return 0
        previous = hero.health
        hero.health = previous + amount
        below_zero = previous < 0
        if below_zero:
            previous = 0
        current = hero.health
        if hero.health > hero.max_health - hero.death_energy:
            hero.health = hero.max_health - hero.death_energy
            current = hero.health
        elif hero.health < 0:
            current = 0
        real = current - previous
        if notify:
            # play_anim defaults to True, so Notify.NewPackParams trims it.
            self._emit('NotifyUnitHealth', notify_frame(unit_ref(hero.guid), current,
                                                        OPCODES['NotifyUnitHealth']))
        return real, below_zero

    def modify_mana(self, hero, amount, notify=True):
        """``mod_system.ModifyUnitMana``."""
        if hero is None or hero.is_dead:
            return
        hero.mana = max(min(hero.mana + amount, hero.max_mana), 0)
        core = getattr(self.combat, 'kits', None)
        if hero.mana <= 0 and core is not None:
            core.publish(hero.guid, 'ON_MANA_ZERO')
        if notify:
            self._emit('NotifyUnitMana', notify_frame(unit_ref(hero.guid), hero.mana,
                                                      OPCODES['NotifyUnitMana']))

    def modify_resource(self, hero, amount, notify=True, ignore_die=False):
        """``mod_system.ModifyUnitResource``."""
        if hero is None or hero.is_dead and not ignore_die:
            return 0
        previous = hero.resource
        hero.resource = max(min(hero.resource + amount, hero.max_res), 0)
        current = hero.resource
        real = current - previous
        core = getattr(self.combat, 'kits', None)
        if core is not None:
            if previous != current:
                core.publish(hero.guid, 'ON_RESOURCE_CHANGE', old_value=previous, new_value=current)
            # Source tests the captured value even if the change callback modifies resource.
            if current == hero.max_res:
                core.publish(hero.guid, 'ON_MAX_RESOURCE')
        if notify:
            self._emit('NotifyUnitResource', notify_frame(unit_ref(hero.guid), hero.resource,
                                                          OPCODES['NotifyUnitResource']))
        return real

    # -- salary ------------------------------------------------------------

    def _calc_rates(self, total_tick):
        """``_CalcAddExpAndGoldPerSec``: one change point per call, strict ``>``."""
        if self.gold_points and total_tick > self.gold_points[0]:
            self.gold_points.pop(0)
            self.gold_per_msec = self.gold_rates.pop(0) / 1000.0
            self.gold_change_points_consumed += 1
        if self.exp_points and total_tick > self.exp_points[0]:
            self.exp_points.pop(0)
            self.exp_per_msec = self.exp_rates.pop(0) / 1000.0
            self.exp_change_points_consumed += 1

    def salary(self, delta_ms, total_tick):
        """``UpdateFrame_HeroSalary`` for one 1000 ms phase with its delta."""
        self._calc_rates(total_tick)
        if self.exp_per_msec == 0 and self.gold_per_msec == 0:
            return False
        self.salary_phases += 1
        gold = self.gold_per_msec * delta_ms * self.newbie_gold_ratio
        exp = self.exp_per_msec * delta_ms * self.newbie_exp_ratio
        heroes = self.heroes()
        # `val_per_sec_dis` is absent from both rows, so there is no distance
        # branch: every hero is paid the same flat amount, dead or offline.
        for hero in heroes:
            hero.gold += gold
            hero.total_gold += gold
        self.add_units_salary_exp(heroes, exp)
        return True

    def add_units_salary_exp(self, heroes, amount):
        """``AddUnitsSalaryExp``: no 258 per hero, one 366 for the whole list."""
        self.salary_exp_phases += 1
        current, totals = [], []
        for hero in heroes:
            self.add_unit_exp(hero, amount, is_salary_exp=True)
            current.append(hero.exp)
            totals.append(hero.total_exp)
        self._emit('NotifyAllUnitSalaryExp', notify_frame(
            [unit_ref(hero.guid) for hero in heroes], current, totals,
            OPCODES['NotifyAllUnitSalaryExp']))

    # -- experience and level-up -------------------------------------------

    def add_unit_exp(self, hero, add_exp, *, is_salary_exp=False, force_notify=False):
        """``exp_system.AddUnitExp`` including its max-level quirk."""
        if add_exp <= 0 or hero.level >= UNIT_MAX_LEVEL or hero.lock_exp:
            return
        # The newbie ratio is 1.0 on this map; skipping the multiplication keeps
        # the accepted level-1 kill reward's integer wire type, and the value is
        # identical either way.
        if self.newbie_exp_ratio != 1.0:
            add_exp *= self.newbie_exp_ratio
        hero.exp += add_exp
        hero.total_exp += add_exp
        need = level_need(hero.level)
        previous_level = hero.level
        if need:
            while hero.exp >= need:
                hero.exp -= need
                hero.level += 1
                need = level_need(hero.level)
                if hero.level >= UNIT_MAX_LEVEL:
                    hero.total_exp -= hero.exp
                    hero.exp = need
                    self.unit_level_up(hero)
                    break
                self.unit_level_up(hero)
                if not need or hero.exp < need:
                    break
        if force_notify or (previous_level == hero.level and not is_salary_exp):
            self._emit('NotifyUnitExp', notify_frame(unit_ref(hero.guid), hero.exp,
                                                    hero.total_exp, OPCODES['NotifyUnitExp']))

    def unit_level_up(self, hero):
        """``exp_system.UnitLvlUp`` for a hero, including its notify chain."""
        self.level_ups += 1
        changes = hero.attributes.grow(hero.level)
        self._sync_derived(hero)
        for change in changes:
            if change['code'] is None:
                continue
            if change['attr'] == 'max_health':
                if change['after'] > change['before']:
                    self.modify_health(hero, change['after'] - change['before'])
            elif change['attr'] == 'max_mana':
                if change['after'] > change['before']:
                    self.modify_mana(hero, change['after'] - change['before'])
            elif change['attr'] == 'atk_speed':
                self._rescale_attack_cooldown(hero, change['before'], change['after'])
            self.queue_mod(hero.guid, change['attr'])
        self._emit('NotifyUnitLevel', notify_frame(
            hero.guid, hero.level, hero.fake_level, hero.exp, hero.health, hero.max_health,
            hero.mana, OPCODES['NotifyUnitLevel']))
        core = getattr(self.combat, 'kits', None)
        if core is not None:
            core.publish(hero.guid, 'ON_UNIT_LV_UP')
        self.add_spell_point(hero)
        self.calc_average_level()

    def _rescale_attack_cooldown(self, hero, old_speed, new_speed):
        """``attr_trigger._ModUnitAttr_AtkSpeed`` cooldown rescale."""
        attacks = self.combat.attacks
        left = attacks.left_cooldown(hero.guid)
        if not left:
            return
        old_cooldown = 1000.0 / min(old_speed, MAX_ATK_SPEED)
        cooldown = 1000.0 / min(new_speed, MAX_ATK_SPEED)
        attacks.rescale_cooldown(hero.guid, left * cooldown / old_cooldown)

    def queue_mod(self, guid, attr):
        """``CombineModifyUnitMod``: one combined 261 per frame."""
        queued = self.mod_queue.setdefault(guid, [])
        if attr not in queued:
            queued.append(attr)

    def flush_mods(self):
        """``UpdateFrame_NotifyUnitMod``: one combined 261 for queued living units."""
        if not self.mod_queue:
            return
        rows = []
        for guid in sorted(self.mod_queue):
            hero = self.combat.heroes.get(guid)
            building_mods = None
            if hero is None:
                hero = self.combat.wave_units.get(guid)
                if hero is not None and (hero.is_dead or hero.health <= 0):
                    continue
            if hero is None:
                towers = self.combat.towers
                if towers is not None and towers.levels is not None:
                    unit = towers.buildings.units.get(guid)
                    if unit is not None and not unit['is_dead']:
                        building_mods = towers.levels.mods.get(guid)
                if building_mods is None:
                    continue
            mods = []
            for attr in self.mod_queue[guid]:
                code = CODES.get(attr)
                if code is None and self.combat.kits is not None:
                    from .kit_attributes import CODES as KIT_CODES
                    code = KIT_CODES.get(attr)
                if code is None:
                    continue
                attributes = hero.attributes.mods if hero is not None else building_mods
                mods.append([code, attributes[attr].notify_data()])
            if mods:
                rows.append([guid, mods])
        self.mod_queue.clear()
        if rows:
            self.mod_frames += 1
            self._emit('NotifyCombineUnitMod', notify_frame(rows, OPCODES['NotifyCombineUnitMod']))

    # -- spell points ------------------------------------------------------

    def init_spells(self, hero, row):
        """``spell_comp.spellLearnFromProto`` at unit creation."""
        for slot in ('atk1', 'spl1', 'spl2', 'spl3', 'spl4', 'splp'):
            spell = row['spells'].get(slot)
            if spell is None:
                continue
            need = spell['need_lv']
            if need is None:
                continue
            hero.spell_up_lv[slot] = need
            hero.spell_lv_dict[slot] = 0
            if need == 0:
                if spell['next_learn_spell'] is None:
                    hero.spell_up_lv.pop(slot, None)
                else:
                    hero.spell_up_lv[slot] = (spell['next_need_lv']
                                              if spell['next_need_lv'] is not None else 9999)
                hero.spell_lv_dict[slot] += 1
        hero.spell_point = hero.level
        self.refresh_spell_can_upgrade(hero)

    def refresh_spell_can_upgrade(self, hero):
        """``spell_comp.spellRefreshCanUpgrade``."""
        need = []
        if hero.spell_point > 0:
            for slot in hero.spell_lv_dict:
                if hero.spell_up_lv.get(slot, 9999) <= hero.level:
                    need.append(slot)
        hero.spell_need_upgrade = need

    def add_spell_point(self, hero):
        """``exp_system.AddSpellPoint``; computer auto-learning is 7M."""
        hero.spell_point += 1
        self.refresh_spell_can_upgrade(hero)
        if hero.human:
            self._emit('NotifySpellLvState', notify_frame(
                unit_ref(hero.guid), dict(hero.spell_lv_dict), list(hero.spell_need_upgrade),
                OPCODES['NotifySpellLvState']), recipient=hero.guid)

    # -- averages ----------------------------------------------------------

    def calc_average_level(self):
        """``unit_system.CalcAverageLevel``."""
        heroes = self.heroes()
        if not heroes:
            return
        total = sum(hero.level for hero in heroes)
        total_f1 = total_f2 = count_f1 = count_f2 = 0
        for hero in heroes:
            if hero.faction == 1:
                total_f1 += hero.level
                count_f1 += 1
            elif hero.faction == 2:
                total_f2 += hero.level
                count_f2 += 1
        self.hero_average_level = round(total * 1.0 / len(heroes), 1)
        if count_f1:
            self.hero_average_level_f1 = round(total_f1 * 1.0 / count_f1, 1)
        if count_f2:
            self.hero_average_level_f2 = round(total_f2 * 1.0 / count_f2, 1)

    # -- reward ratios -----------------------------------------------------

    def level_diff_exp_ratio(self, victim, unit):
        """``unit_system.GetLevelDiffExpRatio`` for a non-hero victim."""
        if victim.unit_type == 1:
            # Hero victims use HeroLevelDiffExpProto, which is out of scope here.
            return 1.0
        if victim.unit_type != LEVEL_DIFF_UNIT_TYPE:
            return 1.0
        enemy_count = enemy_level = level_max = 0
        for hero in self.heroes():
            if hero.faction != unit.faction:
                enemy_count += 1
                enemy_level += hero.level
            level_max = max(hero.level, level_max)
        enemy_count = max(enemy_count, 1)
        # Python 2 integer division on two ints, kept as the source computes it.
        enemy_avg_diff_lv = int(unit.level - enemy_level // enemy_count)
        max_diff_lv = level_max - unit.level
        proto = None
        for row in LEVEL_DIFF:
            if enemy_avg_diff_lv <= row['enemy_avg_lv']:
                proto = row
                break
        if proto is None:
            proto = LEVEL_DIFF[-1]
        lv_max = proto['lv_max']
        if not lv_max:
            return 1.0
        for item in lv_max:
            if max_diff_lv <= item['diff']:
                return item['ratio']
        return lv_max[-1]['ratio']

    def exp_pool_bonus(self, hero, amount):
        """``_CalcGoldAndExp._GetExpPoolBonus``; the pool is empty on this path."""
        diff = hero.level - self.hero_average_level
        if diff > -1:
            return 0
        if diff > -2:
            ratio = 0.75
        elif diff > -3:
            ratio = 1
        elif diff > -4:
            ratio = 1.5
        elif diff > -5:
            ratio = 2
        else:
            ratio = 3
        surplus = self.combat.exp_soldier_pool[hero.faction]
        bonus = min(surplus, amount * ratio)
        self.combat.exp_soldier_pool[hero.faction] -= bonus
        return bonus

    # -- regeneration ------------------------------------------------------

    def regen(self, delta_ms):
        """``UpdateFrame_UnitHealthRegen`` then ``UpdateFrame_HeroResourceRegen``."""
        self.regen_phases += 1
        coefficient = delta_ms / 5000.0
        for hero in self.heroes():
            if hero.is_dead:
                continue
            regen = hero.attributes.effective('health_regen')
            if not regen or hero.health >= hero.max_health - hero.death_energy:
                continue
            amount = regen * coefficient
            if not amount:
                continue
            # NO_REGEN is a buff effect; the buff system does not exist here.
            amount = min(amount, hero.max_health - hero.death_energy - hero.health)
            self.modify_health(hero, amount, notify=False)
        for hero in self.heroes():
            if hero.is_dead or not hero.res_type:
                continue
            if hero.res_type == RES_MANA:
                resource, maximum = hero.mana, hero.max_mana
                regen = hero.attributes.effective('mana_regen')
                modify = self.modify_mana
            else:
                resource, maximum = hero.resource, hero.max_res
                regen = hero.attributes.effective('res_regen')
                modify = self.modify_resource
            if resource >= maximum or not regen:
                continue
            amount = min(regen * coefficient, maximum - resource)
            modify(hero, amount, notify=False)

    # -- introspection -----------------------------------------------------

    def snapshot(self):
        return dict(gold_per_msec=self.gold_per_msec, exp_per_msec=self.exp_per_msec,
                    gold_points=list(self.gold_points), exp_points=list(self.exp_points),
                    gold_change_points_consumed=self.gold_change_points_consumed,
                    exp_change_points_consumed=self.exp_change_points_consumed,
                    salary_phases=self.salary_phases, salary_exp_phases=self.salary_exp_phases,
                    regen_phases=self.regen_phases, level_ups=self.level_ups,
                    mod_frames=self.mod_frames,
                    hero_average_level=self.hero_average_level,
                    hero_average_level_f1=self.hero_average_level_f1,
                    hero_average_level_f2=self.hero_average_level_f2,
                    persisted=False)
