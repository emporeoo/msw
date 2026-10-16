"""Owned human steering intent and authoritative mapper movement."""
from dataclasses import dataclass
import math

import msgpack

from .pregame import client_values
from .replication import PositionSender
from .static_world import DATA


def valid_spell_data(action, data):
    def number(value):
        return type(value) in (int, float) and math.isfinite(value) and abs(value) <= 2147483647

    def token(value):
        return (type(value) is int and 0 < value <= 2147483647
                or type(value) in (str, bytes) and 0 < len(value) <= 128)

    if action == 7:
        return type(data) is int and abs(data) <= 315
    if action == 8:
        return isinstance(data, list) and len(data) == 2 and all(number(v) for v in data)
    if action == 9:
        return data is None
    if not isinstance(data, list) or not data or not token(data[0]):
        return False
    if action == 5:
        return (len(data) == 4 and token(data[1]) and type(data[2]) is int
                and data[2] in (0, 1, 2) and type(data[3]) is bool)
    if action == 6:
        return len(data) == 2 and (data[1] is None or token(data[1]))
    if action == 4 and len(data) != 4:
        return False
    if len(data) == 4:
        return (token(data[1]) and (data[3] in ('', b'') and (data[2] is None or token(data[2]))
                or number(data[2]) and number(data[3])))
    return (action == 3 and (len(data) == 1 or len(data) == 2 and (data[1] is None or token(data[1]))
            or action == 3 and len(data) == 3 and all(number(v) for v in data[1:])))


def valid_input_metadata(custom, private):
    if custom is not None:
        if not isinstance(custom, dict) or list(custom) not in (['btn_info'], [b'btn_info']):
            return False
        info = next(iter(custom.values()))
        if (not isinstance(info, dict) or len(info) != 3
                or set(info) not in ({'down_time', 'move_length', 'spell_dir_idx'},
                                     {b'down_time', b'move_length', b'spell_dir_idx'})
                or any(type(v) is not int or not -1 <= v <= 2147483647 for v in info.values())):
            return False
    return (private is None or isinstance(private, dict)
            and list(private) in (['act_gather_spl'], [b'act_gather_spl'])
            and type(next(iter(private.values()))) is bool)


@dataclass
class Movement:
    unit_guid: int
    actor_guid: int
    x: float
    z: float
    speed: float
    direction: float | None = None
    last_input_ms: int | None = None
    input_count: int = 0
    snapshots_sent: int = 0
    mapper: object = None
    sender: object = None

    @classmethod
    def create(cls, session, assets=None):
        guid = session.startup.pregame.main_unit_guid(session)
        hero = next(h for h in session.startup.world.heroes if h['guid'] == guid)
        actor = session.startup.actors[hero['actor_guid']]
        if actor.is_computer:
            raise ValueError('movement requires the active human actor')
        speed = DATA['unit_templates'][str(hero['unit_id'])]['mods']['14']
        if isinstance(speed, list):
            speed = speed[1]
        movement = cls(guid, hero['actor_guid'], hero['x'], hero['z'], speed / 1000.0)
        movement.sender = PositionSender()
        if assets is not None:
            from .collision import StaticMapper
            movement.mapper = StaticMapper(assets.grid(actor.faction, 0), movement.x, movement.z, movement.speed)
        return movement

    def receive(self, frame, now_ms):
        if frame.method_index != 7:
            return None
        values = client_values(frame)
        if values[-1] != 489:
            return None
        if (not 5 <= len(values) <= 8 or type(values[1]) is not int or values[1] not in range(1, 10)
                or values[0] is not None and values[0] != msgpack.ExtType(43, str(self.unit_guid).encode())):
            raise ValueError('invalid input shape, action or unit ownership')
        action, data = values[1:3]
        fields = values[:-1] + [None, True, None][len(values) - 5:]
        _, _, _, auto_cast, custom, rocker_state, private = fields
        if (type(auto_cast) is not bool and not (action == 9 and auto_cast is None)
                or type(rocker_state) is not bool or not valid_input_metadata(custom, private)):
            raise ValueError('invalid input flags or metadata')
        ignored = None
        if action == 1:
            if (not isinstance(data, list) or len(data) != 2 or any(type(v) is not int for v in data)
                    or abs(data[0]) > 31416 or abs(data[1]) > 62832):
                raise ValueError('invalid quantized rocker angle')
            direction = data[0] / 10000.0
            if data[1]:
                ignored = 'turn_limited_movement'
        elif action == 2:
            if data is not None:
                raise ValueError('unsupported rocker release payload')
            direction = None
        elif valid_spell_data(action, data):
            ignored = 'unsupported_action'
        else:
            raise ValueError('invalid unsupported action payload')
        if action in (1, 2) and (len(values) != 8 or values[3:] != [False, None, True, None, 489]):
            raise ValueError('unsupported movement fields')
        if values[0] is None:
            # RE_SEND_DATA repeats the request with no unit; the original returns silently.
            ignored = 'null_unit_resend'
        if ignored:
            return dict(method='NotifySetInputAction', opcode=489, unit_guid=self.unit_guid if values[0] else None,
                        actor_guid=self.actor_guid, action=action, applied=False, ignored_reason=ignored,
                        persisted=False)
        repeated = direction == self.direction
        self.direction, self.last_input_ms = direction, now_ms
        if action == 1 and self.mapper is not None:
            self.mapper.reset_trace()
        self.input_count += 1
        return dict(method='NotifySetInputAction', opcode=489, unit_guid=self.unit_guid,
                    actor_guid=self.actor_guid, action=action, direction=direction,
                    repeated_intent=repeated, input_count=self.input_count, applied=True,
                    wire_sequence=None, persisted=False)

    def update(self, delta_ms, now_ms, wall_ms):
        if self.last_input_ms is not None and now_ms - self.last_input_ms > 2000:
            self.direction = None
        if self.direction is not None:
            if self.mapper is not None:
                self.x, self.z = self.mapper.step(self.direction, delta_ms)
            else:
                distance = self.speed * delta_ms / 1000.0
                self.x += math.cos(self.direction) * distance
                self.z += math.sin(self.direction) * distance
        angle = int(self.direction * 100) if self.direction is not None else None
        if self.sender is None:
            self.sender = PositionSender()
        frame = self.sender.update(self.unit_guid, self.x, self.z, angle, wall_ms)
        self.snapshots_sent = self.sender.sent
        return frame

    def snapshot(self):
        return dict(unit_guid=self.unit_guid, actor_guid=self.actor_guid, x=self.x, z=self.z,
                    speed=self.speed, direction=self.direction, input_count=self.input_count,
                    snapshots_sent=self.snapshots_sent, collision_implemented=self.mapper is not None,
                    layer=self.mapper.grid.layer if self.mapper is not None else None, persisted=False)

    def close(self):
        self.direction = self.last_input_ms = None
        self.x = self.z = self.speed = 0
        self.mapper = None
        self.sender = None
