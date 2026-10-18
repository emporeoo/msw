"""Source-derived per-hero attribute mods and level growth (Phase 7G-2B).

The model mirrors the recovered client's ``ModComplexType`` for the only fields
this milestone can change: ``org`` and ``pct``. ``val``, ``pctr``, ``min``,
``max``, ``pct_extra`` and ``ratio`` are never touched by ``HeroUnitProto.lv``
growth or by the supported salary/level-up path, so the effective value is the
source ``UpdateResult`` expression with those terms absent:

    org * (1 + pct)

Level growth adds ``c * (0.7025 + 0.0175 * (2 * level - 3))`` to ``org`` for a
plain attribute key and to ``pct`` for a ``_pct`` key, exactly as
``modParseAttrType`` and ``ModUnitAttr`` do.
"""
from dataclasses import dataclass

LEVEL_GROWTH_OFFSET = 0.7025
LEVEL_GROWTH_SLOPE = 0.0175

FIELDS = ('org', 'pct')


def growth_factor(level):
    """The accepted single level-growth shape."""
    return LEVEL_GROWTH_OFFSET + LEVEL_GROWTH_SLOPE * (2 * level - 3)


def parse_attr_type(key):
    """``modParseAttrType``: (attribute name, mod field)."""
    if key.endswith('_pct'):
        return key[:-4], 'pct'
    if key.endswith('_pctr'):
        return key[:-5], 'pctr'
    if key.endswith('_val'):
        return key[:-4], 'val'
    return key, 'org'


@dataclass
class AttrMod:
    """One attribute's supported ``ModComplexType`` fields."""
    org: float = 0.0
    pct: float = 0.0

    @property
    def result(self):
        if self.pct:
            return (self.org + 0.0) * (1 + self.pct)
        return self.org + 0.0

    def add(self, field_name, value):
        if field_name not in FIELDS:
            raise ValueError('unsupported attribute field: ' + str(field_name))
        setattr(self, field_name, getattr(self, field_name) + value)

    def notify_data(self):
        """``PackNotifyData``: ×1000 integers, or one integer when org == calc."""
        org, calc = int(self.org * 1000), int(self.result * 1000)
        return org if org == calc else (org, calc)


@dataclass
class HeroAttributes:
    """One hero's authoritative attribute mods plus its level-growth table."""
    level: int
    mods: dict
    growth: dict
    codes: dict

    def __post_init__(self):
        if type(self.level) is not int or self.level < 1:
            raise ValueError('hero attribute model requires a positive integer level')

    @classmethod
    def from_row(cls, row, level, codes):
        """Build the level-``level`` model from one ``HeroUnitProto`` row."""
        mods = {}
        for name, value in row['attr']['org'].items():
            mods.setdefault(name, AttrMod()).org = value
        for name, value in row['attr']['pct'].items():
            mods.setdefault(name, AttrMod()).pct = value
        model = cls(1, mods, dict(row['growth']), dict(codes))
        # Hero templates are authored at level 1, so growth is only applied for
        # levels above 1, exactly as the source does at unit creation.
        for next_level in range(2, level + 1):
            model.grow(next_level)
        return model

    @property
    def order(self):
        """Deterministic order for the growth keys.

        Source iterates the Python 2 ``lv`` dict, whose order is UNKNOWN. This
        project orders by the attribute notify code (then name) so the emitted
        frames are reproducible.
        """
        def key(item):
            name, _ = parse_attr_type(item[0])
            return (self.codes.get(name, 999), name, item[0])
        return [name for name, _ in sorted(self.growth.items(), key=key)]

    def effective(self, name):
        mod = self.mods.get(name)
        return mod.result if mod is not None else 0.0

    def matches(self, hero):
        """True when ``hero``'s cached values equal this authoritative model.

        This replaces the phase 7F level-1 guards: a state that was edited
        without going through level-up growth no longer matches its own model
        and stays rejected, while a genuine level 2 or 3 hero matches.
        """
        return (self.level == hero.level
                and self.effective('atk_damage') == hero.attack_damage
                and self.effective('atk_speed') == hero.attack_speed
                and self.effective('max_health') == hero.max_health
                and self.effective('max_mana') == hero.max_mana
                and self.effective('max_res') == hero.max_res)

    def grow(self, level):
        """Apply ``UnitLvlUp`` growth at ``level``; return the ordered changes."""
        self.level = level
        changes = []
        for key in self.order:
            name, field_name = parse_attr_type(key)
            before = self.effective(name)
            mod = self.mods.setdefault(name, AttrMod())
            mod.add(field_name, self.growth[key] * growth_factor(level))
            changes.append(dict(attr=name, field=field_name, code=self.codes.get(name),
                                before=before, after=self.effective(name)))
        return changes
