"""7K-1A speed path: source ``_ModUnitAttr_Speed`` -> ``mapper.SetSpeed`` on the human lane mover.

``mapper.SetSpeed(unit.guid, max(round(unit.speed, 2), 1e-05))`` replaces the production
``StaticMapper`` speed before the next step; the native ARM64 oracle in
analysis/phase7k0b-native-contracts/speed_k1a matched that exactly on its measured fixtures.
With kits enabled the fountain's damping buff 100025 feeds the same attribute model
(``ModifyBuffAttr``: value x py_arg x ratio, removed and re-added under one key), so one
owner sets the mover speed. AI/soldier movers and non-neutral clocks stay refused.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext
import json
import math
from pathlib import Path
from types import SimpleNamespace

from .fountain import Fountain

DATA = json.loads(Path(__file__).with_name('kit_speed_data.json').read_text(encoding='utf-8'))
FOUNTAIN = DATA['fountain_buff']
FOUNTAIN_KEY = 'fountain-buff-%d' % FOUNTAIN['id']


def unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


def py2_round(value, digits):
    """Python 2 ``round``: correctly rounded decimal of the exact binary value, halves away from zero."""
    decimal = Decimal(value)
    with localcontext() as context:
        context.prec = max(28, decimal.adjusted() + digits + 2)
        return float(decimal.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def mover_speed(speed):
    if type(speed) not in (int, float) or not math.isfinite(speed):
        unsupported('nonfinite unit speed')
    return max(py2_round(speed, DATA['mover_round_digits']), DATA['mover_floor'])


class KitSpeed:
    def __init__(self, core):
        self.core = core
        self.fountain = {}

    def validate(self, hero):
        if hero.guid not in self.core.heroes:
            unsupported('speed requires a registered kit hero')
        if any(getattr(hero, name, 1) != 1 for name in ('time_rate', 'time_scaling')):
            unsupported('speed requires the neutral unit clock')
        lane = self._lane(hero.guid)
        if lane is not None:
            self.validate_lane(lane)

    def validate_lane(self, lane):
        if lane.fountain is not None and type(lane.fountain) is not Fountain:
            unsupported('unported fountain speed owner')

    def bind_lane(self, lane):
        hero = self.core.combat.heroes[lane.unit_guid]
        self.validate(hero)
        self.validate_lane(lane)
        self._set_movement(lane.movement, mover_speed(hero.attributes.effective('speed')))

    @staticmethod
    def _set_movement(movement, value):
        movement.speed = value
        if movement.mapper is not None:
            movement.mapper.speed = value

    def _lane(self, guid):
        runtime = self.core.combat.runtime
        return runtime.lanes.get(guid) if runtime is not None else None

    def set_speed(self, hero, speed):
        """``_ModUnitAttr_Speed``; a hero without a bound lane has no replacement mover to update."""
        value = mover_speed(speed)
        self.validate(hero)
        lane = self._lane(hero.guid)
        if lane is not None:
            self._set_movement(lane.movement, value)
        return value

    def update_fountain(self, lane, elapsed_ms):
        hero = self.core.combat.heroes[lane.unit_guid]
        self.validate(hero)
        self.validate_lane(lane)
        # Isolate the historical fountain's speed writes; retain its trigger/status clock.
        movement = SimpleNamespace(unit_guid=lane.unit_guid, x=lane.movement.x, z=lane.movement.z,
                                   speed=lane.movement.speed, mapper=SimpleNamespace(speed=lane.movement.speed))
        frames = lane.fountain.update(movement, elapsed_ms)
        self.fountain_ratio(lane.unit_guid, lane.fountain.ratio)
        return [(name, frame) for name, frame in frames if name != 'NotifyCombineUnitMod']

    def fountain_ratio(self, guid, ratio):
        hero = self.core.combat.heroes[guid]
        self.validate(hero)
        if type(ratio) not in (int, float) or not 0 <= ratio <= 1:
            unsupported('invalid fountain damping ratio')
        old = self.fountain.get(guid, 0)
        new = FOUNTAIN['value'] * FOUNTAIN['py_arg'] * ratio
        if new == old:
            return
        attributes = self.core.attributes
        if old:
            attributes.modify(hero, 'speed', 'pct', old, is_add=False, key=FOUNTAIN_KEY, buff_id=FOUNTAIN['id'])
        if new:
            attributes.modify(hero, 'speed', 'pct', new, key=FOUNTAIN_KEY, buff_id=FOUNTAIN['id'])
            self.fountain[guid] = new
        else:
            self.fountain.pop(guid, None)

    @staticmethod
    def buff_change(hero, name, value, amount, is_add):
        if name == 'speed' and value < 0:
            hero.buff_reduce_speed_count += amount if is_add else -amount

    def close(self):
        self.fountain.clear()
