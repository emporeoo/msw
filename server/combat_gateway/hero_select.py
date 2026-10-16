"""Temporary aitrain selection, authoritative locks and bounded period completion."""
from dataclasses import dataclass, field
import json
from pathlib import Path

import msgpack

from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import bytes_field, decode
from server.dev_gateway.player import PLAYER_ENTITY_ID
from server.dev_gateway.matchmaking import plain
from .battle_bootstrap import MAP_NAME
from .roster import validate_roster

START_OPCODE = 1400
PERIOD_OPCODE = 1402
SELECT_OPCODE = 1405
CONFIRM_OPCODE = 1406
SELECT_DURATION_MS = 45000
FINAL_PREPARE_MS = 20000
CATALOGUE = json.loads(Path(__file__).with_name('hero_catalogue.json').read_text())
HERO_LINES = {int(h): lines for h, lines in json.loads(
    Path(__file__).with_name('hero_lines.json').read_text()).items()}


def notify_frame(*arguments):
    return Frame(8, bytes_field(1, msgpack.packb(list(arguments), use_bin_type=True, use_single_float=True)))


@dataclass
class HeroSelection:
    info: dict
    state: str = 'PREPARED'
    first_request: dict | None = None
    members: dict = field(default_factory=dict, repr=False)
    active_players: set = field(default_factory=set, repr=False)
    banned_heroes: set = field(default_factory=set, repr=False)
    deadline_ms: int | None = None
    confirmation: dict | None = None
    owner: object = field(default=None, repr=False, compare=False)
    ai_due: dict = field(default_factory=dict, repr=False)

    @classmethod
    def create(cls, session, hall):
        battle = session.bootstrap
        if (session.state != 'BOOTSTRAP_SENT' or battle is None or battle.state != 'SENT'
                or session.selection is not None or hall.allocations.current is not session.allocation
                or hall.player is not session.player or session.allocation.state != 'HANDED_OFF'
                or session.allocation.match_id != 6 or session.allocation.humans != session.expected_humans(hall)
                or battle.game_info[b'guid'] != session.allocation.map_guid.encode()
                or battle.game_info[b'map'] != MAP_NAME or battle.game_info[b'match_id'] != 6):
            raise ValueError('selection requires the current initialized PvE player and map')
        validate_roster(battle.game_info[b'mem'], [m for m in battle.game_info[b'mem'] if m[4]==1])
        info = {b'select_id': b'aitrain', b'select_type': 1, b'select_period': 0,
                b'can_cancel_confirm': False, b'can_exchange_hero': False,
                b'can_hero_repeat_in_game': True, b'can_hero_repeat_in_faction': False,
                b'ban_hero_pool': [], b'select_hero_pool': list(CATALOGUE['select_hero_pool']),
                b'own_hero_dict': {int(h): kind for h, kind in CATALOGUE['own_hero_dict'].items()}}
        selection = cls(info, members={m[0]: m for m in battle.game_info[b'mem']}, owner=session)
        session.selection = selection
        return selection

    def frame(self):
        return notify_frame(self.info, START_OPCODE)

    def sent(self, session):
        if self.state != 'PREPARED' or session.state != 'BOOTSTRAP_SENT' or session.selection is not self:
            raise ValueError('duplicate or unassociated StartHeroSelect')
        self.state = 'SENT'
        session.state = 'SELECTHERO_SENT'

    def check_owner(self, session, hall):
        if (session is not self.owner or session.selection is not self or session.bootstrap is None
                or hall.player is not session.player or hall.allocations.current is not session.allocation
                or session.allocation.state != 'HANDED_OFF'
                or session.allocation.humans != session.expected_humans(hall)
                or session.bootstrap.game_info[b'guid'] != session.allocation.map_guid.encode()
                or session.bootstrap.game_info[b'map'] != MAP_NAME
                or session.bootstrap.game_info[b'match_id'] != session.allocation.match_id):
            raise ValueError('selection is not owned by the active player session')

    def enter_waiting(self, session, hall):
        self.check_owner(session, hall)
        if self.state != 'SENT' or session.state != 'SELECTHERO_SENT':
            raise ValueError('waiting requires a fresh StartHeroSelect')
        self.info[b'select_period'] = 1
        self.state = 'WAITING'
        session.bootstrap.game_info[b'stat'] = 2
        return notify_frame(1, {b'left_duration': 0}, PERIOD_OPCODE)

    def start_select(self, session, hall, now_ms):
        self.check_owner(session, hall)
        if self.state != 'WAITING' or self.info[b'select_period'] != 1:
            raise ValueError('selection must follow the zero-duration waiting period')
        self.info[b'select_period'] = 3
        self.deadline_ms = now_ms + SELECT_DURATION_MS
        self.active_players = set(self.members)
        for member in self.members.values():
            member[6], member[7] = 1, 0
        self.state = 'ACTIVE'
        session.state = 'SELECTING'
        return notify_frame(3, {b'left_duration': SELECT_DURATION_MS,
                               b'active_player_list': list(self.members)}, PERIOD_OPCODE)

    def expired(self, now_ms):
        return self.deadline_ms is not None and now_ms >= self.deadline_ms

    def receive(self, frame, session, hall, now_ms, accept, confirm=False):
        if frame.method_index != 7:
            return None, None
        try:
            values = msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'],
                                     raw=False, strict_map_key=False)
        except (ValueError, TypeError, msgpack.UnpackException) as error:
            raise ValueError('malformed selection notification') from error
        if not isinstance(values, list) or not values or type(values[-1]) is not int:
            raise ValueError('invalid client notification wrapper')
        opcode = values[-1]
        if opcode not in (1452, 1453):
            return None, None
        self.check_owner(session, hall)
        if (self.state not in ('ACTIVE', 'SELECTED') or session.state != 'SELECTING'
                or session.bootstrap.game_info[b'stat'] != 2
                or self.info[b'select_period'] != 3 or self.expired(now_ms)):
            raise ValueError('request outside the active selection period')
        if (len(values) != 4 or type(values[0]) is not bytes
                or values[0] != session.member_guid
                or type(values[1]) is not int or type(values[2]) is not bool):
            raise ValueError('invalid human selection parameters')
        guid, hero, flag, _ = values
        member = self.members.get(guid)
        if (member is None or member.get(4) != 1 or member.get(28) != session.player.role_guid
                or guid not in self.active_players or member.get(6) != 1
                or not any(m is member for m in session.bootstrap.game_info[b'mem'])):
            raise ValueError('member is not an active selectable human in this roster')
        request = dict(direction='C->S', gate_index=7, route='IGateSvr.notify_message',
                       opcode=opcode, method='NotifyPlayerSelectHero' if opcode == 1452
                       else 'NotifyPlayerConfirmSelectHero', parameters=[guid.decode(), hero, flag],
                       understood=True, acknowledged=False)
        if opcode == 1453:
            if not accept or self.state != 'SELECTED' or not flag or not hero or member.get(7) != hero:
                raise ValueError('confirmation does not match the accepted human pick')
            self.confirmation = request
            if confirm:
                member[6] = 2
                request['acknowledged'] = True
                self.state = 'LOCKED'
                return request, self.member_update(member, CONFIRM_OPCODE)
            self.state = 'CONFIRM_CAPTURED'
            session.state = 'CONFIRM_CAPTURED'
            return request, None
        if flag:
            raise ValueError('auto-confirm is outside this capture boundary')
        if (hero not in self.info[b'select_hero_pool'] or hero not in self.info[b'own_hero_dict']
                or hero in self.banned_heroes):
            raise ValueError('hero is unavailable or banned')
        for other_guid, other in self.members.items():
            if other_guid == guid or other.get(7, 0) != hero:
                continue
            if (not self.info[b'can_hero_repeat_in_game'] or
                    not self.info[b'can_hero_repeat_in_faction'] and other[11] == member[11]):
                raise ValueError('duplicate hero is forbidden in this faction/game')
        if member.get(7) == hero:
            return None, None
        self.first_request = self.first_request or request
        if not accept:
            self.state = 'FIRST_REQUEST_CAPTURED'
            session.state = 'SELECTION_CAPTURED'
            return request, None
        member[7] = hero
        member[12] = {}
        self.state = 'SELECTED'
        request['acknowledged'] = True
        # ProtoEncoder resolves CombatMember references through MessagePack extension 47.
        update = notify_frame(msgpack.ExtType(47, guid),
                              {b'select_hero': hero, b'select_status': member[6], b'hero_info': {}},
                              SELECT_OPCODE)
        return request, update

    def member_update(self, member, opcode):
        return notify_frame(msgpack.ExtType(47, member[0]),
                            {b'select_hero': member[7], b'select_status': member[6],
                             b'hero_info': member.get(12, {})}, opcode)

    def choose_ai_hero(self, member):
        pool = set(CATALOGUE['ai_hero_pool']) & set(self.info[b'select_hero_pool'])
        pool -= self.banned_heroes
        faction_members = [m for m in self.members.values() if m is not member and m[11] == member[11]]
        for other in self.members.values():
            if other is member:
                continue
            if (not self.info[b'can_hero_repeat_in_game'] or
                    not self.info[b'can_hero_repeat_in_faction'] and other[11] == member[11]):
                pool.discard(other.get(7, 0))
        used_lines = {HERO_LINES[m[7]][0] for m in faction_members if m.get(7)}
        man_lines = {HERO_LINES[m[7]][0] for m in faction_members if m[4] == 1 and m.get(7)}
        left = [line for line in range(1, 6) if line not in used_lines]
        target = (member[5] - 1) % 5 + 1
        if target in left:
            left.remove(target)
            left.insert(0, target)
        for line in left:
            candidates = [h for h in pool if HERO_LINES[h][0] == line]
            if candidates:
                return min(candidates)
        candidates = [h for h in pool if HERO_LINES[h][0] not in man_lines]
        if not candidates:
            candidates = list(pool)
        if not candidates:
            raise ValueError('no eligible AI hero remains')
        return min(candidates)

    def schedule_ai(self, now_ms):
        if self.info[b'select_period'] != 3 or self.ai_due:
            raise ValueError('AI scheduling requires a fresh selection period')
        for member in self.members.values():
            if member[4] == 2:
                self.ai_due[member[0]] = now_ms + 2000 + (member[5] - 2) * 250

    def update_ai(self, session, hall, now_ms):
        self.check_owner(session, hall)
        if self.info[b'select_period'] != 3 or session.state != 'SELECTING':
            raise ValueError('AI selection outside SELECT_HERO')
        updates = []
        for guid, due in list(self.ai_due.items()):
            if now_ms < due:
                continue
            member = self.members[guid]
            if member[4] != 2 or member[6] != 1 or guid not in self.active_players:
                raise ValueError('AI is not an active selectable member')
            if not member.get(7):
                member[7], member[12] = self.choose_ai_hero(member), {}
                updates.append(('NotifySelectHero', self.member_update(member, SELECT_OPCODE)))
                self.ai_due[guid] = now_ms + 2000
            else:
                member[6] = 2
                updates.append(('NotifyConfirmSelectHero', self.member_update(member, CONFIRM_OPCODE)))
                del self.ai_due[guid]
        return updates

    def all_confirmed(self):
        return bool(self.active_players) and all(
            self.members[g].get(7) and self.members[g].get(6) == 2 for g in self.active_players)

    def finish_selection(self, session, hall, now_ms):
        self.check_owner(session, hall)
        if self.info[b'select_period'] != 3 or not self.all_confirmed():
            raise ValueError('completion requires all active members confirmed')
        self.state = 'FINAL_PREPARE'
        self.info[b'select_period'] = 4
        self.deadline_ms = now_ms + FINAL_PREPARE_MS
        return notify_frame(4, {b'left_duration': FINAL_PREPARE_MS,
                               b'exchange_hero_list': [], b'vote_left_duration': 10000}, PERIOD_OPCODE)

    def enter_end(self, session, hall, now_ms):
        self.check_owner(session, hall)
        if self.state != 'FINAL_PREPARE' or self.info[b'select_period'] != 4 or not self.expired(now_ms):
            raise ValueError('END requires the full final preparation duration')
        self.state = 'END'
        self.info[b'select_period'] = 5
        self.deadline_ms = None
        return notify_frame(5, {b'left_duration': 0}, PERIOD_OPCODE)

    def close(self):
        self.state = 'CLOSED'
        self.members.clear()
        self.active_players.clear()
        self.banned_heroes.clear()
        self.deadline_ms = None
        self.owner = None
        self.ai_due.clear()

    def capture(self, frame, session):
        if frame.method_index != 7:
            return None
        message = decode(frame.payload, 'NotifyMessage')['message']
        values = msgpack.unpackb(message, raw=False, strict_map_key=False)
        if not isinstance(values, list) or not values or type(values[-1]) is not int:
            raise ValueError('invalid client notification wrapper')
        opcode = values[-1]
        if not 1450 <= opcode <= 1474:
            return None
        if self.state != 'SENT' or session.state != 'SELECTHERO_SENT' or self.first_request is not None:
            raise ValueError('selection request outside the capture boundary')
        if opcode not in (1452, 1457):
            request = dict(direction='C->S', gate_index=7, route='IGateSvr.notify_message',
                           opcode=opcode, parameters=plain(values[:-1]), understood=False, acknowledged=False)
            self.first_request = request
            self.state = 'FIRST_REQUEST_CAPTURED'
            session.state = 'SELECTION_CAPTURED'
            return request
        expected_count = 4 if opcode == 1452 else 3
        if (len(values) != expected_count or values[0] != session.member_guid
                or type(values[1]) is not int or values[1] not in self.info[b'own_hero_dict']
                or opcode == 1452 and values[2] is not False):
            raise ValueError('invalid first human hero-selection parameters')
        request = dict(direction='C->S', gate_index=7, route='IGateSvr.notify_message',
                       opcode=opcode, method='NotifyPlayerSelectHero' if opcode == 1452 else 'NotifyPlayerWantSelectHero',
                       parameters=[v.decode() if isinstance(v, bytes) else v for v in values[:-1]],
                       understood=True, acknowledged=False)
        self.first_request = request
        self.state = 'FIRST_REQUEST_CAPTURED'
        session.state = 'SELECTION_CAPTURED'
        return request

    def snapshot(self):
        return dict(state=self.state, human_count=sum(m[4]==1 for m in self.members.values()),
                    allied_ai=sum(m[4]==2 and m[11]==1 for m in self.members.values()),
                    enemy_ai=sum(m[4]==2 and m[11]==2 for m in self.members.values()),
                    select_id='aitrain', select_type=1, select_period=self.info[b'select_period'],
                    pool_count=len(self.info[b'select_hero_pool']), available_count=len(self.info[b'own_hero_dict']),
                    first_request=self.first_request, confirmation=self.confirmation,
                    deadline_ms=self.deadline_ms, active_player_count=len(self.active_players),
                    members=[dict(guid=m[0].decode(), type=m[4], position=m[5], faction=m[11],
                                  hero=m.get(7, 0), status=m.get(6, 0)) for m in self.members.values()],
                    persisted=False)
