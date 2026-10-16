"""Temporary online loading progress and completion before server game startup."""
from dataclasses import dataclass, field
import math

import msgpack

from server.dev_gateway.protocol import decode
from server.dev_gateway.player import PLAYER_ENTITY_ID
from .battle_bootstrap import MAP_NAME
from .hero_select import notify_frame


@dataclass
class Loading:
    started_ms: int
    progress: dict = field(default_factory=dict)
    first_request: dict | None = None
    completion: dict | None = None
    created_players: set = field(default_factory=set)

    @classmethod
    def start(cls, session, hall, now_ms):
        selection = session.selection
        selection.check_owner(session, hall)
        if session.state != 'SELECTING' or selection.state != 'END' or not selection.all_confirmed():
            raise ValueError('loading requires completed authoritative selection')
        if session.loading is not None:
            raise ValueError('loading already started')
        loading = cls(now_ms, {g: 100 if m[4] == 2 else 0 for g, m in selection.members.items()})
        session.loading = loading
        session.state = 'LOADING'
        session.bootstrap.game_info[b'stat'] = 3
        human = selection.members[PLAYER_ENTITY_ID.hex().encode()]
        return loading, notify_frame(MAP_NAME, False, human[11], 225)

    def capture(self, frame, session, hall):
        request = self.request(frame, session, hall)
        if request is None:
            return None
        if self.first_request is not None:
            raise ValueError('loading request outside its capture boundary')
        self.first_request = request
        return request

    def request(self, frame, session, hall):
        if frame.method_index != 7:
            return None
        try:
            values = msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'],
                                     raw=False, strict_map_key=False)
        except (ValueError, TypeError, msgpack.UnpackException) as error:
            raise ValueError('malformed loading notification') from error
        if not isinstance(values, list) or not values or type(values[-1]) is not int:
            raise ValueError('invalid loading wrapper')
        opcode = values[-1]
        if opcode not in (486, 487):
            return None
        session.selection.check_owner(session, hall)
        if (session.loading is not self or session.state != 'LOADING'
                or session.bootstrap.game_info[b'stat'] != 3):
            raise ValueError('loading request outside the active loading session')
        if (len(values) != (3 if opcode == 486 else 2) or type(values[0]) is not bytes
                or values[0] != PLAYER_ENTITY_ID.hex().encode()):
            raise ValueError('invalid loading member')
        member = session.selection.members.get(values[0])
        if (member is None or member.get(4) != 1 or member.get(28) != session.player.role_guid
                or not any(m is member for m in session.bootstrap.game_info[b'mem'])
                or values[0] not in self.progress):
            raise ValueError('loading member is not the current roster human')
        if opcode == 486 and (type(values[1]) not in (int, float)
                             or not math.isfinite(values[1]) or not 0 <= values[1] <= 100):
            raise ValueError('invalid loading percentage')
        return dict(direction='C->S', gate_index=7, opcode=opcode,
            route='IGateSvr.notify_message', automatic=True, per_player=True,
            method='NotifyPlayerLoadingPercent' if opcode == 486 else 'NotifyPlayerFinishLoading',
            parameters=[values[0].decode(), *values[1:-1]], acknowledged=False)

    def receive(self, frame, session, hall, complete=False):
        request = self.request(frame, session, hall)
        if request is None:
            return None, None
        guid = request['parameters'][0].encode()
        if self.completion is not None:
            raise ValueError('loading already completed or captured')
        if request['opcode'] == 486:
            reported = request['parameters'][1]
            # The original stores min(99, pct) but broadcasts the unclamped report.
            self.progress[guid] = min(99, reported)
            request['acknowledged'] = True
            return request, notify_frame(guid, reported, 227)
        self.completion = request
        if complete:
            self.progress[guid] = 100
            self.created_players.add(guid)
            request['acknowledged'] = True
        return request, None

    def all_loaded(self, session, hall):
        session.selection.check_owner(session, hall)
        if session.loading is not self or session.state != 'LOADING' or session.bootstrap.game_info[b'stat'] != 3:
            raise ValueError('readiness outside the active loading session')
        return all(self.progress.get(guid, 0) >= 100
                   for guid, member in session.selection.members.items() if member[4] == 1)

    def snapshot(self):
        return dict(started_ms=self.started_ms, progress={g.decode(): p for g, p in self.progress.items()},
                    first_request=self.first_request, completion=self.completion,
                    created_players=sorted(g.decode() for g in self.created_players), persisted=False)

    def close(self):
        self.progress.clear()
        self.first_request = None
        self.completion = None
        self.created_players.clear()
