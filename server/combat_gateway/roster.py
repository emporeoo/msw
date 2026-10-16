"""Bounded map-rule AI fill for the single-human PvE allocation."""
import secrets

from server.dev_gateway.player import PLAYER_ENTITY_ID


def validate_roster(members, human):
    if not isinstance(members, list) or len(members) != 10:
        raise ValueError('PvE fill requires two five-member factions')
    guids, positions = set(), set()
    for member in members:
        if not isinstance(member, dict):
            raise ValueError('combat member must be a map')
        guid, position, faction = member.get(0), member.get(5), member.get(11)
        if (not isinstance(guid, bytes) or not guid or guid in guids
                or type(position) is not int or not 1 <= position <= 10 or position in positions
                or type(faction) is not int or faction != (1 if position <= 5 else 2)):
            raise ValueError('invalid or duplicate member GUID, position or faction')
        if position == 1:
            if member != human or guid != PLAYER_ENTITY_ID.hex().encode() or member.get(4) != 1:
                raise ValueError('roster must preserve the allocated human')
        elif (member.get(4) != 2 or not guid.startswith(b'ai_fill_') or len(guid) != 32
              or any(c not in b'0123456789abcdef' for c in guid[8:])
              or set(member) != {0, 1, 2, 4, 5, 11} or member[1] != b'' or member[2] != 41):
            raise ValueError('AI must use only ephemeral core fill fields')
        guids.add(guid)
        positions.add(position)


def fill_roster(battle):
    if battle.state != 'PREPARED' or len(battle.game_info[b'mem']) != 1:
        raise ValueError('roster fill requires an unsent single-human bootstrap')
    human = dict(battle.game_info[b'mem'][0])
    human[5] = 1
    members = [human]
    for position in range(2, 11):
        # Original fill IDs are ai_fill_ plus an opaque ObjectId string.
        guid = b'ai_fill_' + secrets.token_hex(12).encode('ascii')
        members.append({0: guid, 1: b'', 2: 41, 4: 2, 5: position, 11: 1 if position <= 5 else 2})
    validate_roster(members, human)
    battle.game_info[b'mem'] = members
    battle.game_info[b'group_info'] = {human[15]: [human[0]]}
    return human
