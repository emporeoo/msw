"""7K-1A spell damage and cure pipeline (``Action_DealDamage``/``DealDamage``/``Action_DealCure``).

Hand port of recovered ``damage_system`` and ``cure_system`` in source order. Health changes
and their 252/253 replication reuse the accepted ``CombatDamage._apply_health`` path.
Branches whose inputs this project does not model (conditional shields, dodge rolls,
unported event stages and monsters without a lifecycle) raise UnsupportedCombat.
"""
import ast
import math

from .building_entities import unit_ref
from .hero_select import notify_frame

PHYSIC, MAGIC, REAL, CURE_HEALTH, CURE_MANA, DIRECT, CURE_RESOURCE = 1, 2, 3, 5, 6, 7, 8
# ``EDamageType.REDUCE_MANA`` / ``CARD_RAGE``: the two non-health damage actions.
REDUCE_MANA, CARD_RAGE = 4, 10
# ``EUnitResType.INHERENT_SHIELD`` (``both/consts.py``); the only resource type whose
# resource pool absorbs damage before health (``CalcVictimInherentShield``).
INHERENT_SHIELD = 5
# ``EUnitType.BUILDING``: ``VAMP_CONST_LIST`` in source, so a building victim is exempt.
BUILDING = 6
# ``EUnitType.HERO``: gates the source cure statistics bookkeeping.
HERO_UNIT_TYPE = 1
# ``EImproveType.HERO_CURE`` / ``EImproveType.CURE`` from pinned ``both/consts.py``.
IMPROVE_HERO_CURE, IMPROVE_CURE = 1, 2
RESIST_COEF = 500.0
# ``SOURCE_MOD_MAPPING`` by EDamageEnhanceType.
SOURCE_MOD = {1: 'abt_power', 2: 'atk_damage', 3: 'phy_armor', 4: 'mgc_resist', 8: 'max_mana', 5: 'max_health'}
# Defaults apply only when the unit has no corresponding modifier.
NEUTRAL = dict(all_damage_ratio=1.0, special_damage_ratio=1.0, qwer_spell_damage_ratio=0.0,
               atk_damage_ratio=0.0, phy_damage_ratio=0.0, magic_damage_ratio=0.0, damage_reduce=1.0,
               phy_block=0.0, spell_block=0.0, phy_damage_reduce=1.0, spell_damage_reduce=1.0,
               real_damage_reduce=1.0, pene_phy=0.0, pene_phy_percent=1.0, pene_spell=0.0,
               pene_spell_percent=1.0, pene_extra_phy_percent=0.0, phy_damage_enhance=0.0,
               spell_damage_enhance=0.0, all_damage_enhance=0.0, abt_power=0.0,
               heal_shield_enhance=1.0, heal_factor=1.0)
# Numeric producers refuse all of these; source-shaped producers admit their ported stages.
PRE_DAMAGE_EVENTS = ('ON_BEFORE_DEAL_DAMAGE', 'ON_BEFORE_MAKE_DAMAGE', 'ON_BEFORE_TAKE_DAMAGE',
                     'ON_SPL_EFFECT_DAMAGE', 'ON_DAMAGE_BEFORE_MOD_HEALTH', 'ON_FINAL_BEFORE_MAKE_DAMAGE',
                     'ON_DAMAGE_BEFORE_MOD_SHIELD', 'ON_ALL_DAMAGE_CALC_OVER', 'ON_BEFORE_CAL_HEALTH',
                     'ON_BEFORE_TAKE_FATAL_DAMAGE', 'ON_BEFORE_MAKE_CURE', 'ON_MAKE_CURE', 'ON_TAKE_CURE',
                     'ON_ATK_DAMAGE', 'ON_ATK_DAMAGE_OTHERS', 'ON_ATK_EFFECT_DAMAGE', 'ON_CALC_DAMAGE_REDUCE',
                     'ON_CAL_HEALTH', 'ON_DAMAGE_DODGE', 'ON_MAKE_CRIT',
                     'ON_TAKE_ATK_DAMAGE', 'ON_TAKE_CRIT',
                     'ON_CURE_CRIT', 'ON_VAMPIRE_CURE')
# Post-resolution observers. Source ``_OnDamage`` publishes these at the end of
# ``DoModifyHealth``, after the health reduction, so a subscriber cannot alter this hit.
POST_DAMAGE_EVENTS = ('ON_MAKE_DAMAGE', 'ON_TAKE_DAMAGE',
                      'ON_MAKE_ADDITION_DAMAGE', 'ON_TAKE_ADDITION_DAMAGE')
SOURCE_DAMAGE_EVENTS = frozenset(('ON_DAMAGE_BEFORE_MOD_HEALTH', 'ON_FINAL_BEFORE_MAKE_DAMAGE',
                                  'ON_DAMAGE_BEFORE_MOD_SHIELD', 'ON_BEFORE_DEAL_DAMAGE',
                                  'ON_ALL_DAMAGE_CALC_OVER', 'ON_BEFORE_MAKE_DAMAGE',
                                  'ON_BEFORE_TAKE_DAMAGE', 'ON_BEFORE_CAL_HEALTH',
                                  'ON_BEFORE_TAKE_FATAL_DAMAGE', 'ON_MAKE_CRIT', 'ON_TAKE_CRIT',
                                  'ON_ATK_DAMAGE', 'ON_ATK_EFFECT_DAMAGE', 'ON_ATK_DAMAGE_OTHERS',
                                  'ON_TAKE_ATK_DAMAGE', 'ON_SPL_EFFECT_DAMAGE', 'ON_CAL_HEALTH',
                                  'ON_BEFORE_MAKE_CURE', 'ON_CURE_CRIT', 'ON_MAKE_CURE',
                                  'ON_TAKE_CURE', 'ON_VAMPIRE_CURE'))
DAMAGE_EVENTS = PRE_DAMAGE_EVENTS + POST_DAMAGE_EVENTS
OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
       ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: a ** b}


def _unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


def evaluate(value, argument):
    """``CalcValueFromLambda`` for single-argument arithmetic lambdas (no eval/compile)."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    if not isinstance(value, dict) or set(value) != {'lambda'}:
        _unsupported('unsupported lambda value')
    tree = ast.parse(value['lambda'], mode='eval').body
    if not isinstance(tree, ast.Lambda) or len(tree.args.args) != 1:
        _unsupported('unsupported lambda shape')
    name = tree.args.args[0].arg

    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name) and node.id == name:
            return argument
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](walk(node.left), walk(node.right))
        _unsupported('unsupported lambda node')
    return walk(tree.body)


def attribute(unit, name):
    model = getattr(unit, 'attributes', None)
    if model is not None and name in getattr(model, 'mods', {}):
        return model.effective(name)
    if name == 'phy_armor':
        return unit.armor
    if name in NEUTRAL:
        return NEUTRAL[name]
    from .kit_attributes import DEFAULTS
    if name in DEFAULTS:
        return (DEFAULTS[name] or [0])[0]
    _unsupported('unmodelled attribute %s' % name)


class KitDamage:
    def __init__(self, core):
        self.core = core
        self.combat = core.combat

    @staticmethod
    def _spell_owner(caster, spell):
        owner = getattr(spell, 'caster_guid', None)
        if owner is not None and (type(owner) is not int or owner != caster.guid):
            _unsupported('spell owner does not match damage/cure caster')

    def _hit_fx(self, attacker, target, spell, index):
        """``sfx_system.CombineCreateHitFx``: buffer one combined hit-FX row.

        Source returns silently when the spell proto has no ``hit_sfx`` row or the index
        is out of range. A non-coexistence row replaces the pending row for that target;
        a coexistence row appends. The buffer is published once per frame as opcode 58.
        """
        if index is None:
            return
        rows = spell.proto.get('hit_sfx')
        if not rows or len(rows) <= index:
            return
        row = rows[index]
        if type(row) is not dict or type(row.get('id')) is not int:
            _unsupported('hit FX row requires an integer id')
        if row.get('is_coexistence'):
            self.combat.hit_fx.append((attacker.guid, target.guid, spell.spell_id, index))
        else:
            self.combat.hit_fx_by_target[target.guid] = (
                attacker.guid, target.guid, spell.spell_id, index)

    def physical_attack(self, attacker, victim, base, *, building=False, pene_percent=None, defense=None):
        """Numeric NORMAL DealDamage branch shared by existing attack producers."""
        self._refuse_subscribers(attacker, victim)
        # No source ``Spell`` exists on this numeric helper, and ``CalcAttackerVamp``
        # returns immediately when ``spell`` is None, so a vamp attribute cannot be
        # consumed faithfully here; keep refusing it rather than dropping the heal.
        self._refuse_vamp(attacker)
        if not building and not getattr(victim, 'tower_target', False) and attribute(attacker, 'crit'):
            _unsupported('normal attack critical rolls are not ported')
        self.core.shields.validate(victim)
        # ``_CheckCanImmune``: a building attacker only consults TOWER_DAMAGE and returns.
        if building and getattr(victim, 'immune_tower', False):
            _unsupported('tower immunity lifecycle is not ported')
        if not building and self.can_immune(attacker, victim, PHYSIC):
            return 0
        damage = base * attribute(attacker, 'all_damage_ratio') * attribute(attacker, 'special_damage_ratio')
        damage *= 1 + attribute(attacker, 'atk_damage_ratio')
        damage *= 1 + attribute(attacker, 'phy_damage_ratio')
        if not building:
            damage *= attribute(victim, 'damage_reduce') if defense is None else defense
            damage = (damage - attribute(victim, 'atk_block')) * attribute(victim, 'atk_damage_reduce')
            damage *= attribute(victim, 'phy_damage_reduce')
        armor = attribute(victim, 'phy_armor')
        extra_pene = attribute(attacker, 'pene_extra_phy_percent')
        if extra_pene:
            model = getattr(victim, 'attributes', None)
            mod = getattr(model, 'mods', {}).get('phy_armor')
            if mod is None:
                _unsupported('extra armor penetration requires an original armor model')
            armor -= (armor - mod.org) * extra_pene
        resist = self._resist(armor, attribute(attacker, 'pene_phy'),
                              attribute(attacker, 'pene_phy_percent') if pene_percent is None else pene_percent)
        damage = max(int(max(damage, 1) * (1 - resist)), 1)
        damage *= 1 + attribute(victim, 'phy_damage_enhance') + attribute(victim, 'all_damage_enhance')
        return int(max(damage, 0))

    @staticmethod
    def can_immune(attacker, victim, kind):
        """``damage_system._CheckCanImmune`` for the represented immune levels.

        The global invincible/immune_damage gate is checked by the callers first, exactly
        as ``_CheckCanDamage`` does. A building attacker only consults TOWER_DAMAGE and
        returns, bypassing the ordinary type immunity (already handled by ``building``).
        """
        if kind == PHYSIC:
            return bool(getattr(victim, 'immune_physical', False))
        if kind == MAGIC:
            return bool(getattr(victim, 'immune_magic', False))
        if kind == REAL:
            return bool(getattr(victim, 'immune_true_damage', False))
        return False

    def calc_spell_crit(self, caster, spell, proto):
        """``damage_system.CalcSpellCrit`` (``Action_CalcSpellCrit``).

        Spell modules that call it pre-roll the action and store the result on
        ``spell.is_normal_crit``; ``DealDamage`` then reuses it without a second draw.
        """
        self._spell_owner(caster, spell)
        spell.is_normal_crit = False
        if 'can_crit' in proto and not proto['can_crit']:
            return False
        if not self.core.random.roll_chance(attribute(caster, 'crit')):
            return False
        spell.is_normal_crit = True
        return True


    @staticmethod
    def _refuse_vamp(attacker):
        if any(attribute(attacker, name) for name in ('all_vamp', 'atk_vamp', 'phy_vamp', 'spell_vamp')):
            _unsupported('vampire cure is not ported')

    # -- bonuses --------------------------------------------------------------

    def attacker_damage(self, attacker, victim, source, power):
        """``CalcAttackerDamage`` for the modelled enhance types."""
        if source == 0 or not power:
            return 0
        unit = attacker if source > 0 else victim
        source = abs(source)
        kind = source // 10
        if unit is None:
            _unsupported('target bonus without a victim')
        # ``victim.is_building and attacker.is_hero and unit is victim and type_ in
        # (CH, LH, MH)`` returns 0: a hero spell takes no health-ratio bonus from a
        # building victim. ``is_building`` is ``EUnitType.BUILDING`` here.
        if (getattr(victim, 'unit_type', None) == BUILDING and getattr(attacker, 'unit_type', None) == 1
                and unit is victim and kind in (5, 6, 7)):
            return 0
        if kind in (5, 6, 7) and getattr(unit, 'attributes', None) is not None \
                and 'sim_max_health' in getattr(unit.attributes, 'mods', {}):
            _unsupported('sim_max_health bonus')
        if kind == 6:
            return unit.health * power
        if kind == 7:
            return (unit.max_health - unit.health) * power
        if kind == 9:
            return unit.mana * power
        if kind == 10:
            return (unit.max_mana - unit.mana) * power
        if kind == 11:
            return unit.level * power
        if kind not in SOURCE_MOD:
            _unsupported('enhance type %s' % kind)
        model = getattr(unit, 'attributes', None)
        if getattr(unit, 'unit_type', None) in (4, BUILDING):
            mods = getattr(model, 'mods', {})
            mod = mods.get(SOURCE_MOD[kind])
            if mod is None:
                calc = org = self._victim_attr(unit, SOURCE_MOD[kind])
            else:
                calc, org = mod.result, mod.org
        elif model is None:
            _unsupported('bonus from a unit without attributes')
        else:
            mod = model.mods.get(SOURCE_MOD[kind])
            calc, org = (mod.result, mod.org) if mod is not None else (0.0, 0.0)
        sub = source % 10
        if sub == 0:
            return calc * power
        if sub == 1:
            return min(org, calc) * power
        if sub == 2:
            return max(calc - org, 0) * power
        _unsupported('enhance subtype %s' % sub)

    def total_bonus(self, attacker, victim, proto, calc_self=True, calc_target=True):
        damage = 0
        if calc_self:
            if 'base' in proto:
                damage += evaluate(proto['base'], attacker.level)
            key = 'self_bonus'
            if calc_target:
                damage += self.total_bonus(attacker, victim, proto, calc_self=False)
        else:
            key = 'target_bonus'
        for row in proto.get(key, ()):
            source = evaluate(row['source'], attacker.level)
            power = evaluate(row['power'], attacker.level)
            if 'src_source' in row:
                # ``CalcTotalBonus``: a self-bonus adds ``src`` when ``src_source > 0`` or a
                # victim exists; a target-bonus always adds it (the source guards only the
                # ``calc_self`` recursion path, which is the ``self_bonus`` key).
                src_source = evaluate(row['src_source'], attacker.level)
                src_power = evaluate(row['src_power'], attacker.level)
                if src_source > 0 or victim is not None:
                    power += self.attacker_damage(attacker, victim, src_source, src_power)
            damage += self.attacker_damage(attacker, victim, source, power)
        return damage

    # -- damage ---------------------------------------------------------------

    def deal_damage(self, proto, attacker, spell, targets, base_ratio=1.0, extra=0, sub_type=None,
                    force_crit=False, *, is_debuff=False, show_text=True, expose_vision=True,
                    make_death=True, extra_info=None, repeated_target_list=None,
                    extra_dont_crit_damage_proto=None, fx_proto_index=None):
        """``Action_DealDamage``; cure and resource rows retain their separate actions."""
        self._hero(attacker)
        self._spell_owner(attacker, spell)
        if any(type(value) is not bool for value in (is_debuff, show_text, expose_vision, make_death)):
            _unsupported('damage options must be booleans')
        if fx_proto_index is not None and (type(fx_proto_index) is not int or fx_proto_index < 0):
            _unsupported('hit FX index must be a non-negative integer')
        kind = proto.get('type')
        if kind in (CURE_HEALTH, CURE_MANA, CURE_RESOURCE):
            # Pinned ``Action_DealDamage`` dispatches to ``Action_DealCure`` without
            # forwarding ``extra_info`` (0e910edd.py:10), so a cure row reached through
            # damage does not inherit ``extra_crit``. Only a direct ``Action_DealCure``
            # caller supplies it (e28b19dd.py:35). ``fx_proto_index`` **is** forwarded.
            return self.deal_cure(proto, attacker, spell, targets, extra=extra, pct=base_ratio,
                                  show_text=show_text, fx_proto_index=fx_proto_index)
        if kind == REDUCE_MANA:
            return self.reduce_resource(proto, attacker, spell, targets, extra=extra,
                                        pct=base_ratio, fx_proto_index=fx_proto_index)
        if kind == CARD_RAGE:
            _unsupported('card-rage damage has no modelled match resource')
        if kind not in (PHYSIC, MAGIC, REAL, DIRECT):
            _unsupported('damage type %s' % kind)
        if repeated_target_list is not None and type(repeated_target_list) not in (list, set):
            _unsupported('repeated damage targets require a list or set of GUIDs')
        if kind == DIRECT:
            sub_type = 5
        for key in ('can_dodge', 'monster_damage_ratio'):
            if proto.get(key):
                _unsupported('damage proto key %s' % key)
        is_dot = proto.get('is_dot', False)
        if type(is_dot) is not bool:
            _unsupported('damage DOT flag must be a boolean')
        if self.combat.is_no_die:
            return 0, None
        # ``Action_DealDamage`` promotes the critical hit-FX index before the target loop.
        if fx_proto_index is not None and spell.is_normal_crit and 'crit_hit_sfx_index' in spell.proto:
            fx_proto_index = spell.proto['crit_hit_sfx_index']
        damage = self.total_bonus(attacker, None, proto, calc_target=False)
        made = origin_total = 0
        is_first = True
        for target in targets:
            if target is None:
                continue
            if repeated_target_list is not None:
                if target.guid in repeated_target_list:
                    continue
                if type(repeated_target_list) is list:
                    repeated_target_list.append(target.guid)
                else:
                    repeated_target_list.add(target.guid)
            if target.is_dead or target.invincible or target.immune_damage:
                continue
            # ``_DamageHitSfx`` runs after the dead/invincible/immune skip and before the
            # damage branch. The port's ``_victim`` fail-closed gate has no source
            # counterpart (source's ``DealDamage`` simply returns), so it runs first:
            # a refused victim must not leave a buffered FX row behind.
            self._victim(attacker, target, spell)
            self._hit_fx(attacker, target, spell, fx_proto_index)
            if kind == DIRECT:
                self._refuse_subscribers(attacker, target, modeled=SOURCE_DAMAGE_EVENTS)
                real = damage + self.total_bonus(attacker, target, proto, calc_self=False)
                origin, is_crit, touch_shield, without_shield = real, False, False, 0
            else:
                noncritical = (self.total_bonus(attacker, target, extra_dont_crit_damage_proto,
                                                calc_target=False)
                               if extra_dont_crit_damage_proto else 0)
                real, origin, _, is_crit, touch_shield, without_shield = self._deal_one(
                    attacker, target, spell, damage, base_ratio, extra, proto, force_crit, sub_type,
                    is_first=is_first, extra_info=extra_info, make_death=make_death,
                    dont_crit_extra_damage=noncritical)
                is_first = False
            # ``_CheckCanDamage`` repeats the death/invincible/immunity gates.
            if (target.is_dead or target.invincible or target.immune_damage
                    or self.can_immune(attacker, target, kind)):
                continue
            self._modify_health(attacker, target, spell, kind, real, is_crit, sub_type,
                                touch_shield, origin=origin, damage_without_shield=without_shield,
                                is_dot=is_dot, is_debuff=is_debuff, show_text=show_text,
                                expose_vision=expose_vision, make_death=make_death, extra_info=extra_info)
            self.normal_attack_magic(attacker, target, spell)
            made += real
            origin_total += origin
        return made, origin_total

    def addition_damage(self, proto, attacker, spell, victim, event_dmg_type,
                        base_ratio=1.0, extra=0, dmg_limit=None, is_force_merge=False, extra_info=None):
        """``Action_AdditionDamage``: resolve now, then merge or apply independently."""
        self._hero(attacker)
        self._spell_owner(attacker, spell)
        kind = proto.get('type')
        if kind not in (PHYSIC, MAGIC, REAL):
            _unsupported('addition damage requires a supported calculated damage type')
        if any(proto.get(key) for key in ('can_dodge', 'monster_damage_ratio')):
            _unsupported('addition damage has an unported calculation option')
        if type(is_force_merge) is not bool or type(proto.get('is_dot', False)) is not bool:
            _unsupported('addition damage flags must be booleans')
        if dmg_limit is not None and (type(dmg_limit) not in (int, float) or not math.isfinite(dmg_limit)):
            _unsupported('addition damage limit must be finite')
        merge = kind == event_dmg_type or is_force_merge
        if merge and type(getattr(victim, 'extra_damage_list', None)) is not list:
            _unsupported('addition damage merge requires its attack callback owner')
        if victim.is_dead or victim.invincible or victim.immune_damage:
            return
        self._victim(attacker, victim, spell)
        base = self.total_bonus(attacker, None, proto, calc_target=False)
        real, origin, _, critical, touch_shield, without_shield = self._deal_one(
            attacker, victim, spell, base, base_ratio, extra, proto, sub_type=5,
            preflight_health=False)
        if dmg_limit is not None:
            real = min(real, dmg_limit)
        if merge:
            victim.extra_damage_list.append(real)
        elif not (victim.is_dead or victim.invincible or victim.immune_damage
                  or self.can_immune(attacker, victim, kind)):
            self._modify_health(attacker, victim, spell, kind, real, critical, 5,
                touch_shield, origin=origin, damage_without_shield=without_shield,
                is_dot=proto.get('is_dot', False), extra_info=extra_info)

    def normal_attack_magic(self, attacker, victim, spell):
        """Source AP addition is limited to buildings and super/tank soldiers."""
        if (not spell.is_normal_attack or victim.is_dead
                or not (victim.unit_type == BUILDING
                        or victim.unit_type == 4 and victim.sub_type in (43, 44))):
            return
        power = attribute(attacker, 'abt_power')
        if power > 0:
            self.addition_damage(dict(type=MAGIC), attacker, spell, victim, None, extra=power * .4)

    def _deal_one(self, attacker, victim, spell, damage, base_ratio, extra, proto, force_crit=False,
                  sub_type=None, *, is_first=True, extra_info=None, make_death=True,
                  dont_crit_extra_damage=0, preflight_health=True):
        self._refuse_subscribers(attacker, victim, modeled=SOURCE_DAMAGE_EVENTS)
        handled = []
        self.core._publish_source_event(victim.guid, 'ON_BEFORE_DEAL_DAMAGE',
            attacker=attacker, victim=victim, event_spell=spell, hanle_result=handled)
        if handled and handled[0]:
            return 0, 0, 0, False, False, 0
        kind = proto['type']
        if self.can_immune(attacker, victim, kind):
            return 0, 0, 0, False, False, 0
        self.core.statistic_hit(attacker, spell, victim)
        damage += self.total_bonus(attacker, victim, proto, calc_self=False)
        damage = self._building_ratio(attacker, victim, spell, proto, damage)
        dont_crit_extra_damage = self._building_ratio(attacker, victim, None, proto, dont_crit_extra_damage)
        extra = self._building_ratio(attacker, victim, None, proto, extra)
        category = {1: 'hero', 4: 'soldier', 6: 'building'}[victim.unit_type]
        for key in ('max', 'min', 'max_' + category, 'min_' + category):
            if key in proto:
                limit = evaluate(proto[key], attacker.level)
                if limit > 0:
                    damage = min(damage, limit) if key.startswith('max') else max(damage, limit)
        all_ratio = attribute(attacker, 'all_damage_ratio') if kind != REAL else 1.0
        if victim.unit_type == 4:
            base_ratio *= proto.get('soldier_damage_ratio', 1)
        damage = (damage + extra) * base_ratio * all_ratio * attribute(attacker, 'special_damage_ratio')
        dont_crit_extra_damage *= base_ratio * all_ratio * attribute(attacker, 'special_damage_ratio')
        if spell.is_qwer and kind != REAL:
            damage *= 1 + attribute(attacker, 'qwer_spell_damage_ratio')
            dont_crit_extra_damage *= 1 + attribute(attacker, 'qwer_spell_damage_ratio')
        elif spell.is_normal_attack:
            damage *= 1 + attribute(attacker, 'atk_damage_ratio')
            dont_crit_extra_damage *= 1 + attribute(attacker, 'atk_damage_ratio')
        origin = damage + dont_crit_extra_damage
        # ``force_crit or spell.is_normal_crit or spell.is_normal_crit is None and
        # proto.get('can_crit', is_normal_attack) and RollChance(attacker.crit)``.
        # Source clears a pre-roll after each victim, so later victims may roll again.
        is_crit = False
        if victim.unit_type != BUILDING and (force_crit or spell.is_normal_crit or (spell.is_normal_crit is None
                                                  and proto.get('can_crit', spell.is_normal_attack)
                                                  and self.core.random.roll_chance(attribute(attacker, 'crit')))):
            is_crit = True
            damage *= attribute(attacker, 'crit_bonus') + proto.get('extra_crit_bonus', 0)
        spell.is_normal_crit = None
        damage += dont_crit_extra_damage
        addition = 0
        if sub_type != 5:
            damage = self._before_damage(attacker, victim, spell, kind, damage, origin, is_crit,
                                         is_first, extra_info)
            addition = self._trigger_damage(attacker, victim, spell, proto, kind, damage, origin,
                                            is_crit, sub_type, is_first, extra_info)
        if kind == PHYSIC:
            damage += damage * attribute(attacker, 'phy_damage_ratio')
        elif kind == MAGIC:
            damage += damage * attribute(attacker, 'magic_damage_ratio')
        if kind != REAL:
            damage *= self._victim_attr(victim, 'damage_reduce')
        if spell.is_normal_attack:
            damage -= attribute(victim, 'atk_block')
            damage *= attribute(victim, 'atk_damage_reduce')
            if kind == PHYSIC:
                damage *= attribute(victim, 'phy_damage_reduce')
        elif kind == PHYSIC:
            damage -= attribute(victim, 'phy_block')
            damage *= attribute(victim, 'phy_damage_reduce')
        elif kind == MAGIC:
            damage -= attribute(victim, 'spell_block')
            damage *= attribute(victim, 'spell_damage_reduce')
        if kind == REAL:
            damage *= self._victim_attr(victim, 'real_damage_reduce')
        damage = max(damage, 1)
        resist = 0
        if kind == PHYSIC:
            armor = self._victim_attr(victim, 'phy_armor')
            extra_pene = attribute(attacker, 'pene_extra_phy_percent')
            if extra_pene:
                model = getattr(victim, 'attributes', None)
                mod = getattr(model, 'mods', {}).get('phy_armor')
                if mod is None and victim.unit_type == 1:
                    _unsupported('extra armor penetration requires an original armor model')
                original = mod.org if mod is not None else armor
                armor -= (armor - original) * extra_pene
            resist = self._resist(armor, attribute(attacker, 'pene_phy'),
                                  attribute(attacker, 'pene_phy_percent'))
        elif kind == MAGIC:
            resist = self._resist(self._victim_attr(victim, 'mgc_resist'), attribute(attacker, 'pene_spell'),
                                  attribute(attacker, 'pene_spell_percent'))
        damage = max(int(damage * (1 - resist)), 1)
        if kind == PHYSIC:
            damage *= 1 + attribute(victim, 'phy_damage_enhance') + attribute(victim, 'all_damage_enhance')
        elif kind == MAGIC:
            damage *= 1 + attribute(victim, 'spell_damage_enhance') + attribute(victim, 'all_damage_enhance')
        damage = self._late_damage(attacker, victim, spell, kind, damage, origin,
                                   is_crit, sub_type, is_first, extra_info)
        shield_preview = self.core.shields.absorb(attacker, victim, kind, damage)
        absorbed = (max(shield_preview - victim.resource, 0)
                    if getattr(victim, 'res_type', 0) == INHERENT_SHIELD else shield_preview)
        real = int(absorbed + addition)
        if victim.unit_type == 4:
            threshold = self.combat.waves.direct_kill_damage if self.combat.waves is not None else 0
            if victim.health < victim.max_health * .2 or victim.health < threshold:
                real = victim.health
        elif victim.unit_type == BUILDING:
            share = self.combat.towers.guard_town_reduction(victim.guid, attacker)
            real = max(real - real * share, 0)
        kits = (self.core.heroes.get(unit.guid) for unit in (attacker, victim))
        callbacks = any(any(kit.hooks.values()) or any(
            buff.on_before_del_callback or buff.on_del_callback or buff.on_amount_change_callback
            for buff in kit.buffs.values()) for kit in kits if kit is not None)
        # Early refusal is safe only when later callbacks or self-vamp cannot change the outcome.
        if preflight_health and attacker is not victim and not callbacks:
            self._preflight_health(attacker, victim, real, make_death=make_death)
        self.vamp_rate(attacker, victim, spell, kind, proto, sub_type, consume=False)
        remaining = self.core.shields.absorb(attacker, victim, kind, damage, commit=True)
        remaining = self.inherent_shield(victim, remaining)
        real = int(remaining + addition)
        if victim.unit_type == 4:
            threshold = self.combat.waves.direct_kill_damage if self.combat.waves is not None else 0
            if victim.health < victim.max_health * .2 or victim.health < threshold:
                real = victim.health
        elif victim.unit_type == BUILDING:
            real = max(real - real * self.combat.towers.guard_town_reduction(victim.guid, attacker), 0)
        reductions = []
        self.core._publish_source_event(victim.guid, 'ON_ALL_DAMAGE_CALC_OVER',
            event_caster=attacker, event_target=victim, event_spell=spell,
            event_origin_damage=origin, event_damage=damage, event_dmg_type=kind,
            event_real_damage=real, event_is_crit=is_crit, event_is_first=is_first,
            event_sub_type=sub_type, event_reduce_damage_list=reductions,
            event_damage_without_shield=damage, extra_info=extra_info)
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in reductions):
            _unsupported('post-absorption reductions must be finite numbers')
        reduction = sum(reductions)
        if not math.isfinite(reduction):
            _unsupported('post-absorption reduction overflow')
        if reductions:
            real = max(real - reduction, 0)
        damage_vamp = max(damage - reduction, 0)
        if not math.isfinite(real) or not math.isfinite(damage_vamp):
            _unsupported('post-absorption damage overflow')
        vamp_rate = self.vamp_rate(attacker, victim, spell, kind, proto, sub_type)
        vamp_cure = vamp_rate * damage_vamp
        if vamp_cure:
            self.vampire_cure(attacker, vamp_cure)
        return real, origin, vamp_cure, is_crit, remaining != damage, damage

    def _before_damage(self, attacker, victim, spell, kind, damage, origin, critical, first, extra_info=None):
        params = dict(event_caster=attacker, event_target=victim, event_damage=damage,
                      event_is_crit=critical, event_spell=spell, event_dmg_type=kind,
                      event_is_first=first, extra_info=extra_info)
        ratios = []
        self.core._publish_source_event(attacker.guid, 'ON_BEFORE_MAKE_DAMAGE',
                                       damage=damage, event_ratio_change_list=ratios, **params)
        for ratio in ratios:
            if type(ratio) not in (int, float) or not math.isfinite(ratio):
                _unsupported('pre-defense damage ratios must be finite numbers')
            damage *= ratio
        if not math.isfinite(damage):
            _unsupported('pre-defense damage overflow')
        reductions = []
        self.core._publish_source_event(victim.guid, 'ON_BEFORE_TAKE_DAMAGE', damage=damage,
            event_reduce_damage_list=reductions, event_origin_damage=origin, **params)
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in reductions):
            _unsupported('pre-defense reductions must be finite numbers')
        if reductions:
            damage = max(damage - sum(reductions), 0)
        if not math.isfinite(damage):
            _unsupported('pre-defense reduction overflow')
        return damage

    def _trigger_damage(self, attacker, victim, spell, proto, kind, damage, origin,
                        critical, subtype, first, extra_info):
        trigger = proto.get('can_trigger_atk', spell.is_normal_attack)
        if trigger:
            victim.extra_damage_list = []
        publish = self.core._publish_source_event
        common = dict(event_caster=attacker, event_target=victim, event_spell=spell,
                      event_dmg_type=kind, event_is_first=first, extra_info=extra_info)
        if critical:
            params = dict(common, event_damage=damage, event_is_trigger_atk=trigger)
            publish(attacker.guid, 'ON_MAKE_CRIT', **params)
            publish(victim.guid, 'ON_TAKE_CRIT', **params)
        params = dict(common, event_origin_damage=origin, event_real_dmg=damage,
                      event_is_crit=critical)
        if trigger:
            params['ori_event_spell'] = spell
            if subtype == 7:
                publish(attacker.guid, 'ON_ATK_DAMAGE_OTHERS', **params)
            else:
                publish(attacker.guid, 'ON_ATK_DAMAGE', **params)
                publish(attacker.guid, 'ON_ATK_EFFECT_DAMAGE', **params)
            publish(victim.guid, 'ON_TAKE_ATK_DAMAGE', **params)
            if any(type(value) not in (int, float) or not math.isfinite(value)
                   for value in victim.extra_damage_list):
                _unsupported('attack damage additions must be finite numbers')
            addition = sum(victim.extra_damage_list)
            if not math.isfinite(addition):
                _unsupported('attack damage addition overflow')
            return addition
        if spell.is_qwer:
            publish(attacker.guid, 'ON_SPL_EFFECT_DAMAGE', **params)
        return 0

    def _late_damage(self, attacker, victim, spell, kind, damage, origin, critical, subtype, first,
                     extra_info=None):
        publish = self.core._publish_source_event
        common = dict(event_caster=attacker, event_target=victim, event_spell=spell,
                      event_dmg_type=kind, event_is_first=first, extra_info=extra_info)
        if subtype != 5:
            publish(victim.guid, 'ON_DAMAGE_BEFORE_MOD_HEALTH', **common,
                    event_origin_damage=origin, event_damage=damage)
        ratios = []
        publish(attacker.guid, 'ON_FINAL_BEFORE_MAKE_DAMAGE', **common,
                event_damage=damage, event_is_crit=critical, event_sub_type=subtype,
                event_ratio_change_list=ratios)
        for ratio in ratios:
            if type(ratio) not in (int, float) or not math.isfinite(ratio):
                _unsupported('final damage ratios must be finite numbers')
            damage *= ratio
        if not math.isfinite(damage):
            _unsupported('final damage overflow')
        damage = max(damage, 0)
        reductions = []
        publish(victim.guid, 'ON_DAMAGE_BEFORE_MOD_SHIELD', **common,
                event_origin_damage=origin, event_damage=damage, event_is_crit=critical,
                event_sub_type=subtype, event_reduce_damage_list=reductions)
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in reductions):
            _unsupported('damage reductions must be finite numbers')
        if reductions:
            damage = max(damage - sum(reductions), 0)
        if not math.isfinite(damage):
            _unsupported('damage reduction overflow')
        return damage

    def attack_shields(self, attacker, victim, damage, *, commit=False, addition=0):
        """Preview without spending; callers commit once after all target preflights."""
        remaining = self.core.shields.absorb(attacker, victim, PHYSIC, damage, commit=commit)
        if commit:
            remaining = self.inherent_shield(victim, remaining)
        elif getattr(victim, 'res_type', 0) == INHERENT_SHIELD:
            remaining = max(remaining - victim.resource, 0)
        return int(remaining + addition)

    def _building_ratio(self, attacker, victim, spell, proto, damage):
        if victim.unit_type != BUILDING:
            return damage
        ratio = proto.get('turret_damage_ratio', .5)
        if spell is None or not spell.is_normal_attack:
            return damage * ratio
        ad = 0
        for row in proto.get('self_bonus', ()):
            if evaluate(row['source'], attacker.level) != 20:
                continue
            power = evaluate(row['power'], attacker.level)
            if 'src_source' in row:
                source = evaluate(row['src_source'], attacker.level)
                if source > 0:
                    power += self.attacker_damage(attacker, None, source,
                                                 evaluate(row['src_power'], attacker.level))
            ad = self.attacker_damage(attacker, None, 20, power)
            break
        return ad + (damage - ad) * ratio if damage > ad else damage

    def _victim_attr(self, victim, name):
        if name == 'max_health':
            return victim.max_health
        if victim.unit_type == BUILDING:
            towers = self.combat.towers
            if name == 'damage_reduce':
                return towers.damage_reduce(victim.guid, self.combat.tick)
            if name == 'real_damage_reduce':
                state = towers.spells[victim.guid]
                return 0 if state.bd_damage_reduce and not state.weak_defense_attr else 1
            from .tower_combat import calc_lambda
            row = towers.row(victim.guid)
            if name in row.attr_lambda:
                return calc_lambda(row.attr_lambda[name], row)
            if name in row.attr:
                return row.attr[name]
            return attribute(victim, name)
        if victim.unit_type == 4 and self.combat.wave_units.get(victim.guid) is victim:
            data = self.combat.waves.data['units'][str(victim.unit_id)]
            values = (data['levels'][victim.level]['attrs']
                      if self.combat.waves.scheduler is not None else data['attrs'])
            if name in values:
                return attribute(victim, name) if name in getattr(victim.attributes, 'mods', {}) else values[name]
        return attribute(victim, name)

    def _victim(self, attacker, victim, spell):
        from .combat_damage import HeroState, SoldierState
        engine = self.combat
        if engine.closed or engine.game_over:
            _unsupported('inactive spell damage match')
        if isinstance(victim, HeroState):
            self._hero(victim)
        elif isinstance(victim, SoldierState) and victim.unit_type == 4:
            if engine.units.get(victim.guid) is not victim:
                _unsupported('unregistered spell damage soldier')
            if engine.wave_units.get(victim.guid) is victim:
                from .wave_rewards import validate
                validate(engine, attacker, victim, self._context(attacker, spell))
            elif engine.target is victim:
                if ((victim.unit_id, victim.unit_type, victim.sub_type, victim.actor_guid)
                        != (4039, 4, 42, 0) or victim.faction == attacker.faction):
                    _unsupported('unsupported spell fixture victim identity')
                engine._reward_state(attacker, victim, level_transition=True)
            else:
                _unsupported('soldier spell victim has no reward lifecycle')
        elif getattr(victim, 'tower_target', False):
            towers = engine.towers
            if (towers is None or towers.targets.get(victim.guid) is not victim
                    or towers.target(victim.guid) is not victim or victim.faction == attacker.faction
                    or towers._pre_die_list(victim.guid)):
                _unsupported('unregistered or protected spell damage building')
            record = towers.buildings.units[victim.guid]
            if (victim.unit_id, victim.faction, victim.x, victim.z) != (
                    record['unit_id'], record['faction'], record['x'], record['z']):
                _unsupported('spell building identity changed')
            if victim.sub_type == 61 and engine.match_end is None:
                _unsupported('base spell damage requires match-end ownership')
        else:
            _unsupported('non-hero spell victim has no authoritative lifecycle')
        if victim.health_callbacks or not self.core.effects.damage_supported(victim):
            _unsupported('spell victim callbacks are not ported')
        if (not math.isfinite(victim.health) or not math.isfinite(victim.max_health)
                or not math.isfinite(victim.immune_health_pct) or not 0 <= victim.immune_health_pct <= 1):
            _unsupported('invalid spell victim health state')

    @staticmethod
    def _context(attacker, spell):
        from .combat_damage import ActionContext
        return ActionContext(attacker, spell.spell_id, spell.proto['spell_type'],
                             spell.is_normal_attack, spell.is_passive, '7K-1A spell damage',
                             spell.guid, 'spell')

    def inherent_shield(self, victim, damage):
        """``CalcVictimInherentShield`` for ``EUnitResType.INHERENT_SHIELD``.

        Source spends the victim's whole resource pool, then only the overflow reaches
        health. ``ModifyUnitResource`` refuses a dead unit without ``ignore_die``, which
        the source call does not pass, so a dead victim keeps its resource untouched.
        """
        if damage <= 0 or getattr(victim, 'res_type', 0) != INHERENT_SHIELD:
            return damage
        if victim.is_dead:
            return damage
        real = 0 if victim.resource > damage else damage - victim.resource
        self.combat.economy.modify_resource(victim, -damage)
        return real

    def vamp_rate(self, attacker, victim, spell, kind, proto, sub_type=None, consume=True):
        """CalcAttackerVamp rate, including source AoE and limited-count branches."""
        if victim is None or getattr(victim, 'unit_type', None) == BUILDING:
            return 0
        if sub_type == 7:
            return 0
        if '__VAMP_COUNT_LIMIT' in spell.custom:
            count = spell.custom['__VAMP_COUNT_LIMIT']
            if type(count) is not int:
                _unsupported('vampire count limit must be an integer')
            if count <= 0:
                return 0
            if consume:
                spell.custom['__VAMP_COUNT_LIMIT'] -= 1
            return attribute(attacker, 'atk_vamp') + attribute(attacker, 'all_vamp')
        vamp_type = proto.get('vamp_type')
        if vamp_type:
            rate = attribute(attacker, vamp_type)
        elif spell.is_normal_attack:
            rate = attribute(attacker, 'atk_vamp')
        elif kind == PHYSIC:
            rate = attribute(attacker, 'phy_vamp')
        elif kind == MAGIC:
            rate = attribute(attacker, 'spell_vamp')
        else:
            rate = 0
        rate += attribute(attacker, 'all_vamp')
        if not rate:
            return 0
        if proto.get('is_aoe', True):
            from .kit_core import DATA
            rate *= DATA['user_defined']['lifesteal_aoe_attenuation']
        return rate

    def vampire_cure(self, target, cure):
        """``cure_system.DealVampireCure``."""
        if cure <= 0 or target.is_dead:
            return 0
        cure = self._cure_before_health(None, target, cure)
        real, _ = self.combat.economy.modify_health(target, cure, notify=False)
        real = max(real, 0)
        self.core._publish_source_event(target.guid, 'ON_VAMPIRE_CURE',
                                       event_org_cure=cure, event_real_cure=real)
        self.core._emit('NotifyUnitCure', unit_ref(target.guid), int(target.health), int(real),
                        real >= 10, False)
        return cure


    def _refuse_subscribers(self, *units, modeled=()):
        """Refuse stages the calling producer cannot publish with source context."""
        for unit in units:
            kit = self.core.heroes.get(unit.guid)
            if kit is None:
                continue
            if any(kit.hooks.get(name) for name in PRE_DAMAGE_EVENTS if name not in modeled):
                _unsupported('damage event subscribers are not ported')
            # The recall channel-break handler is load-bearing: a subscriber must not be
            # able to occupy its key and silently stop the channel from breaking.
            spell = kit.cur_spell
            recall_key = (spell.guid if spell is not None and spell.spell_id == 10000
                          and kit.in_channel else None)
            if recall_key is not None:
                expected = spell.custom.get('_recall_damage_callbacks', {})
                for event in ('ON_TAKE_DAMAGE', 'ON_TAKE_ADDITION_DAMAGE'):
                    callback = kit.hooks.get(event, {}).get(recall_key)
                    if callback is None or callback is not expected.get(event):
                        _unsupported('recall channel handler was replaced or removed')
            # Post-damage observers run after the hit resolves, so they cannot alter it.
            # Their argument contract is owned by ``kit_core.take_damage``.

    def _hero(self, unit):
        from .combat_damage import HeroState
        if (not isinstance(unit, HeroState) or self.combat.heroes.get(unit.guid) is not unit
                or unit.unit_type != 1 or unit.is_tower
                or self.combat.hero_identities.get(unit.guid) != (unit.unit_id, unit.actor_guid, unit.faction)
                or unit.attributes is None or not unit.attributes.matches(unit)):
            _unsupported('spell damage/cure requires a registered match hero')

    @staticmethod
    def _resist(resist, pene, pene_percent):
        active = max(0, (resist - pene) * pene_percent) if resist >= 0 else resist
        if active >= 0:
            return active / (RESIST_COEF + active)
        return active / (RESIST_COEF - active)

    def _modify_health(self, attacker, victim, spell, kind, real, is_crit=False, sub_type=None,
                       touch_shield=False, origin=None, *, damage_without_shield,
                       is_dot=False, is_debuff=False, show_text=True, expose_vision=True,
                       make_death=True, extra_info=None):
        """Apply source HP reduction, statistics, structure death and vision."""
        engine = self.combat
        if attacker.in_different_space != victim.in_different_space:
            return
        context = self._context(attacker, spell)
        engine.contexts[spell.guid] = context
        result = engine._apply_health(context, victim, real, kind, sub_type not in (5, 6) and not is_dot,
                                      make_death,
                                      is_crit=is_crit, damage_sub_type=sub_type, touch_shield=touch_shield,
                                      origin=real if origin is None else origin,
                                      source_spell=spell, damage_without_shield=damage_without_shield,
                                      is_dot=is_dot, is_debuff=is_debuff, show_text=show_text,
                                      extra_info=extra_info)
        if result.get('source_suppressed'):
            return
        self._statistics(attacker, victim, spell, kind, result['real_reduce'])
        if getattr(victim, 'tower_target', False):
            engine.towers.after_tower_hit(victim, attacker.guid)
        if (attacker.faction != victim.faction and not spell.is_passive
                and not is_debuff and not is_dot and expose_vision):
            sight_guid = engine.guids.allocate()
            engine.event_factions[len(engine.events)] = victim.faction
            engine.events.append(('NotifyVisionBlown', notify_frame(unit_ref(attacker.guid),
                victim.faction, sight_guid, 2000, 238)))

    def _preflight_health(self, attacker, victim, real, *, make_death=True):
        if attacker.in_different_space != victim.in_different_space:
            return
        reduction = min(real, max(victim.health - victim.max_health * victim.immune_health_pct, 0)) \
            if victim.immune_health_pct else real
        if not make_death and reduction >= victim.health:
            reduction = victim.health - 1
        self._preflight_reduction(attacker, victim, reduction)

    def _preflight_reduction(self, attacker, victim, reduction):
        from .combat_damage import HeroState
        if reduction >= victim.health and (victim.fatal_proxy or victim.before_kill_proxy):
            _unsupported('fatal spell damage callbacks are not ported')
        if isinstance(victim, HeroState) and reduction >= victim.health:
            self.combat._hero_death_state(attacker, victim)

    def _statistics(self, attacker, victim, spell, kind, removed):
        """``statisticMakeDamage`` on the attacker, then ``statisticTakeDamage`` on the victim."""
        if attacker is victim:
            return
        from .combat_damage import MAKE_DAMAGE_EFFECT_DURATION
        # ``DoModifyHealth`` (damage_system.py:416-426) stamps the tick on every victim but
        # calls ``statisticTakeDamage`` only for a hero, building or boss victim.
        records_take = victim.unit_type in (HERO_UNIT_TYPE, BUILDING)
        record = victim.guid if victim.unit_type == HERO_UNIT_TYPE else 'T%d' % victim.unit_type
        # ``statisticMakeDamage``: totals, burst, per-record detail and spell damage.
        attacker.make_total_damage += removed
        attacker.burst_damage = max(attacker.burst_damage, removed)
        attacker.last_make_damage_tick = self.combat.tick
        attacker.make_damage_detail[record] = attacker.make_damage_detail.get(record, 0) + removed
        if victim.unit_type == HERO_UNIT_TYPE:
            attacker.make_hero_total_damage += removed
        if victim.unit_type == BUILDING:
            attacker.make_building_total_damage += removed
        detail = attacker.spell_detail.setdefault(spell.spell_id, [0, 0, 0, set()])
        detail[2] += removed
        if victim.unit_type == HERO_UNIT_TYPE:
            self.core.statistic_hero_detail(attacker, spell, victim)[2] += removed
        # ``statisticTakeDamage``: totals, recent-damage window and attacker recency.
        victim.last_take_damage_tick = self.combat.tick
        if not records_take:
            return
        victim.take_total_damage += removed
        recent = victim.take_damage_recent
        while recent and recent[0][0] + MAKE_DAMAGE_EFFECT_DURATION < self.combat.tick:
            recent.popleft()
        recent.append((self.combat.tick, attacker.guid, spell.spell_id, kind, removed))
        take_record = attacker.guid if attacker.unit_type == HERO_UNIT_TYPE else 'T%d' % attacker.unit_type
        victim.take_damage_detail[take_record] = victim.take_damage_detail.get(take_record, 0) + removed
        victim.be_attacked[attacker.guid] = self.combat.tick
        if attacker.unit_type == HERO_UNIT_TYPE:
            victim.take_hero_total_damage += removed

    # -- cure -----------------------------------------------------------------

    def deal_cure(self, proto, caster, spell, targets, extra=0, pct=1, show_text=True,
                  extra_info=None, fx_proto_index=None):
        """``Action_DealCure`` health/mana/resource branches and action-wide critical roll."""
        self._hero(caster)
        self._spell_owner(caster, spell)
        if fx_proto_index is not None and (type(fx_proto_index) is not int or fx_proto_index < 0):
            _unsupported('hit FX index must be a non-negative integer')
        kind = proto.get('type')
        if kind not in (CURE_HEALTH, CURE_MANA, CURE_RESOURCE):
            _unsupported('unported cure row')
        targets = list(targets)
        if not targets:
            return 0, 0
        for target in targets:
            self._hero(target)
            self._refuse_subscribers(caster, target, modeled=SOURCE_DAMAGE_EVENTS)
        maximum = evaluate(proto['max'], caster.level) if proto.get('max') is not None else None
        extra_crit = extra_info.get('extra_crit', 0) if extra_info else 0
        is_crit = self.core.random.roll_chance(attribute(caster, 'crit') + extra_crit) \
            if proto.get('cure_can_crit') else False
        made = origin_total = 0
        for target in targets:
            cure = self.total_bonus(caster, target, proto)
            if maximum:
                cure = min(cure, maximum)
            cure = (cure + extra) * pct
            origin_total += cure
            if not cure:
                continue
            # ``Action_DealCure`` emits the hit FX after the zero-cure skip.
            self._hit_fx(caster, target, spell, fx_proto_index)
            if kind == CURE_HEALTH:
                made += self._health_cure(target, caster, spell, cure, is_crit, show_text)
            elif kind == CURE_MANA:
                made += self._mana_cure(target, caster, spell, cure)
            else:
                made += self.combat.economy.modify_resource(target, cure, ignore_die=True)
        return made, origin_total

    def reduce_resource(self, proto, caster, spell, targets, extra=0, pct=1, fx_proto_index=None):
        """``Action_ReduceResource`` for ``EDamageType.REDUCE_MANA``."""
        self._hero(caster)
        self._spell_owner(caster, spell)
        if fx_proto_index is not None and (type(fx_proto_index) is not int or fx_proto_index < 0):
            _unsupported('hit FX index must be a non-negative integer')
        targets = list(targets)
        if not targets:
            return 0, 0
        for target in targets:
            self._hero(target)
        maximum = evaluate(proto['max'], caster.level) if proto.get('max') is not None else None
        made = origin_total = 0
        for target in targets:
            reduce = self.total_bonus(caster, target, proto)
            if maximum:
                reduce = min(reduce, maximum)
            reduce = (reduce + extra) * pct
            origin_total += reduce
            if not reduce:
                continue
            # ``Action_ReduceResource`` emits the hit FX after the zero-reduction skip.
            self._hit_fx(caster, target, spell, fx_proto_index)
            # ``ModifyUnitMana(target, -real_reduce)`` clamps at zero and publishes
            # ``ON_MANA_ZERO`` inside the economy helper.
            self.combat.economy.modify_mana(target, -reduce)
            made += reduce
        return made, origin_total

    def _mana_cure(self, target, caster, spell, cure):
        """``cure_system.DealManaCure``: hero caster hit statistic, then mana."""
        if cure <= 0 or target.is_dead:
            return 0
        # Source counts the mana cure as a spell hit before the mana math; unlike the
        # health branch it has no cross-space gate and no make/take cure statistics.
        if caster is not None and caster.unit_type == HERO_UNIT_TYPE:
            self.core.statistic_hit(caster, spell, target)
        cure *= attribute(target, 'mana_heal_factor')
        if target.mana + cure > target.max_mana:
            cure = target.max_mana - target.mana
        if cure:
            self.combat.economy.modify_mana(target, cure)
        return cure

    def _cure_before_health(self, caster, target, cure):
        """``CalcCureBeforeModifyHealth``: caster enhance, then the target's heal factor."""
        modified = cure
        if caster is not None:
            ratios = []
            self.core._publish_source_event(caster.guid, 'ON_BEFORE_MAKE_CURE',
                event_caster=caster, event_target=target, event_org_cure=cure,
                event_ratio_change_list=ratios)
            if any(type(ratio) not in (int, float) or not math.isfinite(ratio) for ratio in ratios):
                _unsupported('cure ratios must be finite numbers')
            modified *= attribute(caster, 'heal_shield_enhance') + sum(ratios)
        if target is not None:
            modified *= attribute(target, 'heal_factor')
        if not math.isfinite(modified):
            _unsupported('cure calculation overflow')
        return max(modified, 1)

    def _health_cure(self, target, caster, spell, cure, is_crit=False, show_text=True):
        if cure <= 0 or target.is_dead or target.in_different_space != caster.in_different_space:
            return 0
        self._refuse_subscribers(caster, target, modeled=SOURCE_DAMAGE_EVENTS)
        if is_crit:
            self.core._publish_source_event(caster.guid, 'ON_CURE_CRIT', event_caster=caster,
                event_target=target, event_spell=spell, event_crit_ratio=attribute(caster, 'crit_bonus'),
                event_cure_before=cure)
            cure *= attribute(caster, 'crit_bonus')
        # ``DealHealthCure`` counts the hero caster's spell hit before the health math.
        if caster.unit_type == HERO_UNIT_TYPE:
            self.core.statistic_hit(caster, spell, target)
        modified = self._cure_before_health(caster, target, cure)
        real, _ = self.combat.economy.modify_health(target, modified, notify=False)
        real = max(real, 0)
        params = dict(event_caster=caster, event_target=target, event_spell=spell,
                      event_org_cure=cure, event_real_cure=real)
        self.core._publish_source_event(caster.guid, 'ON_MAKE_CURE', **params)
        self.core._publish_source_event(target.guid, 'ON_TAKE_CURE', **params)
        self.core._emit('NotifyUnitCure', unit_ref(target.guid), int(target.health), int(real), show_text and cure >= 10, is_crit)
        if caster.unit_type == HERO_UNIT_TYPE:
            self._make_cure(caster, target, spell, real)
        if target.unit_type == HERO_UNIT_TYPE:
            self._take_cure(caster, target, spell)
        return real

    def _make_cure(self, caster, target, spell, make_cure):
        """``statistic_comp.statisticMakeCure`` on the caster."""
        caster.make_total_cure += make_cure
        if not spell:
            return
        spell_id = spell.spell_id
        caster.make_cure_detail[spell_id] = caster.make_cure_detail.get(spell_id, 0) + make_cure
        if target is not None and target.unit_type == HERO_UNIT_TYPE:
            caster.make_hero_total_cure += make_cure
            caster.improve_detail[IMPROVE_HERO_CURE] += 1
        else:
            caster.improve_detail[IMPROVE_CURE] += 1

    def _take_cure(self, caster, target, spell):
        """``statistic_comp.statisticTakeCure``: support recency only.

        The ``e_cure`` achievement bookkeeping is not ported: it needs
        ``HeroAchievementParametersProto`` and ``statisticECureAdd/Update``.
        """
        if caster is None:
            return
        target.be_supported_dict[caster.guid] = self.combat.tick
