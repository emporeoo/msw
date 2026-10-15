"""Temporary in-memory team (group) for one human; mirrors both/group/base_group.py."""
from dataclasses import dataclass, field

TEAM_OK = 0
HAS_READY = 2  # EGroupReadyStatus.HAS_READY, the original GroupPlayer default.
# MatchUIProto mode -> (match_id, GroupProto faction_count, faction_size, audience, is_room).
# Only the audited one-human vs-computer entries are accepted.
MODES = {121: (6, 1, 5, 0, False), 122: (13, 1, 5, 0, False), 123: (15, 1, 5, 0, False)}


def project_id(prefix, number):
    """Project-owned 12-byte routing handle rendered as the client's 24-hex guid form."""
    raw = (prefix + '%06d' % number).encode('ascii')
    if len(raw) != 12:
        raise ValueError('routing handle must be 12 bytes')
    return raw.hex()


@dataclass
class Team:
    guid: str
    mode_id: int
    match_id: int
    faction_count: int
    faction_size: int
    audience_count: int
    is_room: bool
    leader_guid: str
    members: list = field(default_factory=list)

    def pack(self):
        # PackGroupBase plus member_list/invited_friend_dict, as UnpackGroup reads them.
        return {'group_guid': self.guid, 'leader_guid': self.leader_guid, 'mode_id': self.mode_id,
                'match_id': self.match_id, 'faction_count': self.faction_count,
                'faction_size': self.faction_size, 'audience_count': self.audience_count,
                'is_room': self.is_room, 'group_num': -1, 'group_extra_info': {},
                'member_list': [dict(m) for m in self.members], 'invited_friend_dict': {}}


def member_entry(player, guid, group_guid):
    # GroupPlayer.Unpack defaults every other field; only persisted identity is supplied.
    profile = player.profile.get('base_comp', {})
    return {'guid': guid, 'slot': 0, 'is_robot': False, 'ready_status': HAS_READY,
            'role_guid': player.role_guid, 'name': profile.get('name', ''),
            'level': profile.get('level', 1), 'hall_stub': profile.get('hall_stub', 0),
            'region': player.region, 'group_guid': group_guid, 'leader_guid': guid}


class Teams:
    def __init__(self):
        self.current = None
        self.generation = 0

    def create(self, player, guid, mode_id, invite_list):
        if mode_id not in MODES:
            raise ValueError('team mode is not an audited one-human vs-computer mode')
        if invite_list:
            raise ValueError('invitations require other humans and are not supported')
        if self.current:
            if self.current.leader_guid != guid:
                raise ValueError('team belongs to another player')
            return self.current
        self.generation += 1
        match_id, count, size, audience, is_room = MODES[mode_id]
        group_guid = project_id('MSWGRP', self.generation)
        self.current = Team(group_guid, mode_id, match_id, count, size, audience, is_room, guid,
                            [member_entry(player, guid, group_guid)])
        return self.current

    def leave(self, guid, group_guid):
        team = self.current
        if team is None or team.guid != group_guid or team.leader_guid != guid:
            raise ValueError('leave does not match the current team')
        self.current = None
        return team

    def close(self):
        self.current = None
