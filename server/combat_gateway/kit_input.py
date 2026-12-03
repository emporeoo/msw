"""7K-1A kit input: 124 ``NotifyUpgradeSpell`` and 489 action-3 spell-slot casts.

Only active when the combat state has a kit core (``--kits``). Shapes follow the
authentic 7K-0 receipts (input_contract.md); other forms fall through unchanged so the
accepted basic-attack decoder still owns ``atk1``.
"""
from .building_entities import unit_ref
from .movement import valid_input_metadata, valid_spell_data
from .pregame import client_values


def _text(value):
    if type(value) is bytes:
        value = value.decode('ascii', 'strict')
    return value if type(value) is str else None


def receive(frame, movement, combat):
    if combat is None or combat.kits is None or frame.method_index != 7:
        return None
    values = client_values(frame)
    opcode = values[-1]
    if opcode == 124:
        if not 3 <= len(values) <= 4 or values[0] != unit_ref(movement.unit_guid):
            raise ValueError('invalid spell upgrade ownership or shape')
        slot = _text(values[1])
        if slot is None or (len(values) == 4 and type(values[2]) is not bool):
            raise ValueError('invalid spell upgrade slot')
        with combat.lock:
            applied = combat.kits.learn(movement.unit_guid, slot)
        return dict(method='NotifyUpgradeSpell', opcode=124, unit_guid=movement.unit_guid,
                    slot=slot, applied=applied, persisted=False)
    if opcode != 489 or len(values) < 3 or values[1] not in (3, 5) or type(values[1]) is not int:
        return None
    action = values[1]
    data = values[2]
    if action == 5:
        if (not isinstance(data, list) or len(data) not in (2, 4)
                or not 5 <= len(values) <= 8 or values[0] not in (None, unit_ref(movement.unit_guid))):
            raise ValueError('invalid charge input ownership or shape')
        fields = values[:-1] + [None, True, None][len(values) - 5:]
        _, _, _, auto, custom, rocker, private = fields
        sent, slot, charge, restore = ((data[0], _text(data[1]), data[2], data[3])
                                       if len(data) == 4 else (None, _text(data[0]), data[1], False))
        if (slot is None or type(charge) is not int or charge not in (0, 1, 2)
                or type(restore) is not bool or type(auto) is not bool or type(rocker) is not bool
                or not valid_input_metadata(custom, private)
                or len(data) == 4 and not valid_spell_data(5, data)):
            raise ValueError('invalid charge input metadata or data')
        if values[0] is None:
            result = 'null_unit_resend'
        else:
            with combat.lock:
                result = combat.kits.command(movement.unit_guid, slot, None, charge_type=charge,
                    restore_cd=restore, sent_spell_id=sent, custom=dict(custom or {}, auto_cast=auto))
        return dict(method='NotifySetInputAction', opcode=489, unit_guid=movement.unit_guid,
            actor_guid=movement.actor_guid, action=5, slot=slot, spell_id=sent,
            applied=result in ('started', 'main_cast', 'cancelled_charge', 'cached_charge'),
            ignored_reason=None if result in ('started', 'main_cast', 'cancelled_charge', 'cached_charge') else result,
            persisted=False)
    if not isinstance(data, list) or len(data) != 4 or _text(data[1]) in (None, 'atk1'):
        return None
    if not 5 <= len(values) <= 8 or values[0] not in (None, unit_ref(movement.unit_guid)):
        raise ValueError('invalid spell input ownership or shape')
    fields = values[:-1] + [None, True, None][len(values) - 5:]
    _, _, data, auto, custom, rocker, private = fields
    if (type(auto) is not bool or type(rocker) is not bool or not valid_input_metadata(custom, private)
            or not valid_spell_data(3, data)):
        raise ValueError('invalid spell input flags, metadata or data')
    if values[0] is None:
        return dict(method='NotifySetInputAction', opcode=489, action=3, applied=False,
                    ignored_reason='null_unit_resend', persisted=False)
    target = None if data[3] in ('', b'') else (data[2] / 100.0, data[3] / 100.0)
    with combat.lock:
        result = combat.kits.command(movement.unit_guid, _text(data[1]), target, sent_spell_id=data[0],
                                    custom=dict(custom or {}, auto_cast=auto))
    return dict(method='NotifySetInputAction', opcode=489, unit_guid=movement.unit_guid,
                actor_guid=movement.actor_guid, action=3, spell_id=data[0], slot=_text(data[1]),
                applied=result in ('started', 'main_cast', 'cancelled_charge', 'cached_charge'),
                ignored_reason=None if result in ('started', 'main_cast', 'cancelled_charge', 'cached_charge') else result,
                persisted=False)
