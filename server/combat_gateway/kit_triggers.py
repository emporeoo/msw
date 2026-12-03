"""C-TRIGGER unit triggers (``GADGET_TRIGGER_UNIT``): membership and enter/leave diffing.

Replacement for the native ``mapper.AddGadgets``/``UpdateTrigger`` unit trigger, reconstructed
from the read-only ARM64 static chain in
``analysis/phase7k0b-native-contracts/trigger_k1a/STATIC_BINDING_K1B.md``:

- membership is strict ``d*d < (r + c)**2`` in float32, ``fsub``/``fmul``/``fadd`` order, where
  ``r`` is the trigger's integer radius and ``c`` the candidate's mapper radius (``+0x34``);
- the owner id is excluded; ``sub_type`` bit 8 keeps same-faction candidates, else bit 9 keeps
  other-faction ones (FRIENDLY 0x100 / HOSTILE 0x200 / BOTH 0x300 read from the ELF);
- unit candidates are scanned before building candidates, each gather capped at 128;
- ``interval`` gates the diff on ``now - last < interval``; ids enter/leave in ascending order;
- the update reports only triggers whose enter or leave list is non-empty, in storage order.

No consumer is wired: this module is the prediction side of the C-TRIGGER native oracle and
carries no GX/GB/GM approval. Statically UNKNOWN branches refuse, with two explicit INFERRED
assumptions the oracle measures: the unit grid is current when ``update`` runs, and
``remove_trigger`` of an absent id returns False.
"""
from dataclasses import dataclass, field
import math
import struct

_F32 = struct.Struct('<f')
#: ``fRam0000000001da69b0``: a building keeps ``radius`` when ``|model_radius|`` is below this.
BUILDING_RADIUS_EPSILON = 0.0010000000474974513
#: ``fRam0000000001dc8b58``: broadphase padding around the trigger radius.
BROADPHASE_PADDING = 64.0
#: ``0x7f < count`` in the gather loop: at most 128 distinct candidates per grid.
GATHER_LIMIT = 128
FRIENDLY_BIT = 1 << 8
HOSTILE_BIT = 1 << 9


class UnsupportedTrigger(Exception):
    pass


def f32(value):
    """Round to IEEE binary32, as the native ``float`` fields and arithmetic do."""
    if not math.isfinite(value):
        raise UnsupportedTrigger('non-finite trigger geometry')
    return _F32.unpack(_F32.pack(value))[0]


def unit_radius(model_radius, radius):
    """Unit ctor ``0xa65b44``: ``model_radius`` when positive, else the collision radius."""
    model = f32(model_radius)
    return model if model > 0.0 else f32(radius)


def building_radius(model_radius, radius):
    """Building ctor ``0xa367bc``: ``model_radius`` unless ``|model_radius| < 0.001``."""
    model = f32(model_radius)
    return f32(radius) if abs(model) < BUILDING_RADIUS_EPSILON else model


@dataclass(frozen=True)
class Candidate:
    id: int
    x: float
    z: float
    radius: float
    faction: int


@dataclass
class UnitTrigger:
    id: int
    owner: int
    radius: float
    sub_type: int = 0
    interval: int = 0
    last: int = 0
    members: tuple = ()


def _squared(ax, az, bx, bz):
    dx, dz = f32(ax - bx), f32(az - bz)
    return f32(f32(dx * dx) + f32(dz * dz))


def _faction_of(value):
    # ``0xa6f6a0`` clamps a faction above 3 to 0; the compare is signed, so negatives stay.
    return value if value <= 3 else 0


@dataclass
class TriggerMapper:
    """The unit and building registries one trigger update reads, plus the trigger vector."""
    units: dict = field(default_factory=dict)
    buildings: dict = field(default_factory=dict)
    triggers: list = field(default_factory=list)

    @staticmethod
    def _int32(*values):
        if any(type(v) is not int or not -2 ** 31 <= v < 2 ** 31 for v in values):
            raise UnsupportedTrigger('ids and factions are int32 integers')

    def add_unit(self, guid, x, z, model_radius, radius, faction):
        self._int32(guid, faction)
        self.units[guid] = Candidate(guid, f32(x), f32(z), unit_radius(model_radius, radius),
                                     _faction_of(faction))

    def add_building(self, guid, x, z, model_radius, radius, faction):
        self._int32(guid, faction)
        self.buildings[guid] = Candidate(guid, f32(x), f32(z), building_radius(model_radius, radius),
                                         _faction_of(faction))

    def move_unit(self, guid, x, z):
        row = self.units[guid]
        self.units[guid] = Candidate(guid, f32(x), f32(z), row.radius, row.faction)

    def remove_unit(self, guid):
        del self.units[guid]

    def remove_trigger(self, trigger_id):
        """``RemoveGadgets``: order-preserving erase; True when the trigger existed."""
        kept = [trigger for trigger in self.triggers if trigger.id != trigger_id]
        found = len(kept) != len(self.triggers)
        self.triggers[:] = kept
        return found

    def add_unit_trigger(self, trigger_id, owner, radius, sub_type=0, interval=0):
        """``AddGadgets({'type': GADGET_TRIGGER_UNIT, 'r': int, 'int_param': owner, ...})``.

        Returns False without creating anything for a duplicate id, as ``0xa4ace8`` does.
        """
        for value in (trigger_id, owner, radius, sub_type, interval):
            if type(value) is not int or not -2 ** 31 <= value < 2 ** 31:
                raise UnsupportedTrigger('trigger arguments are int32 integers (PyInt_AsLong)')
        if radius < 0:
            # A negative radius empties the native broadphase range; not measured.
            raise UnsupportedTrigger('negative trigger radius')
        if sub_type & ~(FRIENDLY_BIT | HOSTILE_BIT):
            raise UnsupportedTrigger('unknown trigger sub_type bits')
        if interval:
            # ``now(+0x98)`` has an UNKNOWN clock source, so only every-update triggers run.
            raise UnsupportedTrigger('interval-gated unit triggers are not measured')
        if any(trigger.id == trigger_id for trigger in self.triggers):
            return False
        self.triggers.append(UnitTrigger(trigger_id, owner, f32(float(radius)), sub_type, interval))
        return True

    def _members(self, trigger):
        owner = self.units.get(trigger.owner) or self.buildings.get(trigger.owner)
        if owner is None:
            return ()
        found = set()
        for grid in (self.units, self.buildings):
            gathered = 0
            for candidate in grid.values():
                reach = f32(trigger.radius + candidate.radius)
                distance = _squared(owner.x, owner.z, candidate.x, candidate.z)
                if distance > f32(reach * reach):
                    continue
                span = trigger.radius + BROADPHASE_PADDING
                if (candidate.radius > BROADPHASE_PADDING
                        and max(abs(candidate.x - owner.x), abs(candidate.z - owner.z)) > span):
                    # The broadphase scans owner +/- (r + 64); whether a wider candidate is
                    # indexed beyond its own cell is UNKNOWN.
                    raise UnsupportedTrigger('candidate outside the measured broadphase span')
                gathered += 1
                if gathered > GATHER_LIMIT:
                    raise UnsupportedTrigger('trigger gather exceeds the native 128-candidate cap')
                if candidate.id == owner.id or not distance < f32(reach * reach):
                    continue
                # Bit 8 is tested first, so ``AGGREGATE_FACTION_BOTH`` (0x300) is friendly.
                if trigger.sub_type & FRIENDLY_BIT:
                    if candidate.faction != owner.faction:
                        continue
                elif trigger.sub_type & HOSTILE_BIT and candidate.faction == owner.faction:
                    continue
                found.add(candidate.id)
        return tuple(sorted(found))

    def update(self, now):
        """``UpdateTrigger``: ``[(trigger_id, enter, leave)]`` for triggers that changed."""
        if type(now) is not int:
            raise UnsupportedTrigger('trigger clock is an integer')
        rows = []
        for trigger in self.triggers:
            # ``now - last < interval`` never holds for interval 0.
            trigger.last = now
            members = self._members(trigger)
            previous = set(trigger.members)
            enter = [guid for guid in members if guid not in previous]
            leave = [guid for guid in trigger.members if guid not in set(members)]
            trigger.members = members
            if enter or leave:
                rows.append((trigger.id, enter, leave))
        return rows
