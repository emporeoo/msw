"""Decode the original normal-attack and leave-auto-attack notifications."""
import msgpack

from .building_entities import unit_ref
from .movement import valid_input_metadata, valid_spell_data
from .pregame import client_values


def receive(frame, movement, combat):
    if frame.method_index != 7:
        return None
    values = client_values(frame)
    opcode = values[-1]
    if opcode == 297:
        if len(values) != 2 or values[0] not in (None, unit_ref(movement.unit_guid)):
            raise ValueError('invalid auto-attack stop ownership or shape')
        if values[0] is not None:
            combat.attacks.enqueue(movement, 'stop')
        return dict(method='NotifyLeftAutoAttack', opcode=297, unit_guid=movement.unit_guid,
                    applied=values[0] is not None, persisted=False)
    if opcode == 489 and len(values) >= 2 and type(values[1]) is not int:
        raise ValueError('invalid input action')
    if opcode != 489 or len(values) < 2 or values[1] != 3:
        return None
    if not 5 <= len(values) <= 8 or type(values[1]) is not int:
        raise ValueError('invalid attack input shape')
    if values[0] not in (None, unit_ref(movement.unit_guid)):
        raise ValueError('invalid attack unit ownership')
    fields = values[:-1] + [None, True, None][len(values) - 5:]
    _, _, data, auto, custom, rocker, private = fields
    metadata_ok = valid_input_metadata(custom, private)
    if custom in ({'btn_info': {'nc': False}}, {b'btn_info': {b'nc': False}}):
        metadata_ok = valid_input_metadata(None, private)
    if type(auto) is not bool or type(rocker) is not bool or not metadata_ok:
        raise ValueError('invalid attack flags or metadata')
    if not valid_spell_data(3, data):
        raise ValueError('invalid attack data')
    reason = None
    if values[0] is None:
        reason = 'null_unit_resend'
    elif (len(data) != 2 or data[0] not in (1, 'atk1', b'atk1')
            or type(data[0]) is bool or type(data[1]) is not int or not 0 < data[1] <= 2147483647):
        reason = 'unsupported_attack_form'
    if reason is None:
        with combat.lock:
            if not combat.attacks.enqueue(movement, 'attack',
                    combat.heroes.get(data[1]) or combat.units.get(data[1])
                    or combat.tower_target(data[1])):
                reason = 'dead_unit'
    return dict(method='NotifySetInputAction', opcode=489, unit_guid=movement.unit_guid if values[0] else None,
                actor_guid=movement.actor_guid, action=3, applied=False, queued=reason is None,
                ignored_reason=reason, persisted=False)
