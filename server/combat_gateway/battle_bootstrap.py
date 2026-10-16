"""One fresh-login NotifyInitCombatGame edge, ending before roster preparation."""
from dataclasses import dataclass

import msgpack

from server.dev_gateway.framing import Frame
from server.dev_gateway.player import PLAYER_ENTITY_ID
from server.dev_gateway.protocol import bytes_field

INIT_OPCODE = 223
MAP_NAME = b'pvp_5v5_match_pre_com'


@dataclass
class BattleBootstrap:
    game_info: dict
    state: str = 'PREPARED'

    @classmethod
    def create(cls, session, hall):
        allocation = session.allocation
        guid = session.entity_id.hex()
        if (session.state != 'LOGIN_CAPTURED' or session.bootstrap is not None
                or hall.allocations.current is not allocation or hall.player is not session.player
                or allocation.state != 'HANDED_OFF' or allocation.humans != session.expected_humans(hall)):
            raise ValueError('bootstrap requires the current logged-in player allocation')
        team, request = hall.teams.current, hall.match_requests.current
        if (allocation.match_id != 6 or team is None or request is None
                or team.mode_id != 121 or team.match_id != 6 or request.match_id != 6
                or team.guid != allocation.group_guid or request.group_guid != team.guid
                or request.state != 'MATCHED' or len(team.members) != 1):
            raise ValueError('bootstrap requires the audited PvE Easy team and match')
        member = team.members[0]
        if member['guid'] != guid or member['slot'] != 0 or member['is_robot'] is not False:
            raise ValueError('bootstrap human must occupy the allocated first team slot')
        base = session.player.profile['base_comp']
        # Integer keys are the active COMBAT_MEMBER_MAP schema, not positional fields.
        human = {0: guid.encode('ascii'), 1: base.get('name', '').encode('utf8'),
                 4: 1, 5: 0, 11: 1, 14: base['hall_stub'],
                 15: team.guid.encode('ascii'), 28: session.player.role_guid}
        shared = getattr(hall,'shared_match',None)
        humans = shared.human_roster() if shared is not None else [human]
        info = {b'guid': allocation.map_guid.encode('ascii'), b'type': 1, b'map': MAP_NAME,
                b'stat': 1, b'slot': 5, b'match_id': 6, b'mem': humans}
        battle = cls(info)
        session.bootstrap = battle
        return battle

    def frame(self):
        # ProtoEncoder places the opcode last; gate dispatch targets genv.player implicitly.
        message = msgpack.packb([self.game_info, 1, [1, 2], INIT_OPCODE],
                                use_bin_type=True, use_single_float=True)
        return Frame(8, bytes_field(1, message))

    def sent(self, session):
        if self.state != 'PREPARED' or session.state != 'LOGIN_CAPTURED' or session.bootstrap is not self:
            raise ValueError('duplicate or unassociated battle bootstrap')
        self.state = 'SENT'
        session.state = 'BOOTSTRAP_SENT'

    def snapshot(self):
        humans = sum(m[4] == 1 for m in self.game_info[b'mem'])
        ais = sum(m[4] == 2 for m in self.game_info[b'mem'])
        return dict(state=self.state, map_guid=self.game_info[b'guid'].decode('ascii'),
            map_name=MAP_NAME.decode('ascii'), match_id=6, human_count=humans, ai_count=ais,
            next_boundary='INITCOMBAT awaiting roster / NotifyStartHeroSelect', persisted=False)
