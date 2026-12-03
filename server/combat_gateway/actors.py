"""Static actor records in the original sorted member-position order."""
from dataclasses import dataclass
import json
from pathlib import Path

from server.dev_gateway.player import PLAYER_ENTITY_ID
from .hero_select import CATALOGUE, notify_frame

NAMES = json.loads(Path(__file__).with_name('actor_names.json').read_text())


@dataclass(frozen=True)
class Actor:
    guid: int
    member_guid: bytes
    faction: int
    player_name: bytes
    is_computer: bool
    is_pc_engine: bool
    hero_id: int
    position: int

    def frame(self):
        return notify_frame(self.guid, self.member_guid, self.faction, self.player_name,
                            self.is_computer, self.is_pc_engine, self.hero_id, 222)

    def snapshot(self):
        return dict(guid=self.guid, member_guid=self.member_guid.decode(), faction=self.faction,
                    player_name=self.player_name.decode(), is_computer=self.is_computer,
                    is_pc_engine=self.is_pc_engine, hero_id=self.hero_id, position=self.position)


def create_actors(session, hall, *, roster_shells=False):
    session.selection.check_owner(session, hall)
    if type(roster_shells) is not bool or roster_shells and getattr(hall, 'shared_match', None) is not None:
        raise ValueError('source roster actors require an isolated match')
    source_heroes = None
    if roster_shells:
        from .roster_birth import ROSTER
        source_heroes = ROSTER
    startup = session.startup
    if (session.state != 'PLAYING' or session.bootstrap.game_info[b'stat'] != 4
            or startup is None or not startup.tick_sync_sent or startup.actors):
        raise ValueError('actor creation requires initial tick sync and an empty actor set')
    members = session.selection.members
    roster = session.bootstrap.game_info[b'mem']
    if len(members) != 10 or len(roster) != 10 or not session.selection.all_confirmed():
        raise ValueError('actor creation requires all ten confirmed members')
    actors = []
    positions = set()
    humans = session.expected_humans(hall)
    for member_guid, member in members.items():
        position, faction, kind = member.get(5), member.get(11), member.get(4)
        if (member.get(0) != member_guid or not any(m is member for m in roster)
                or type(position) is not int or not 1 <= position <= 10 or position in positions
                or type(faction) is not int or faction != (1 if position <= 5 else 2)
                or kind != (1 if member_guid.decode() in humans else 2)
                or member.get(6) != 2 or type(member.get(7)) is not int
                or member[7] not in CATALOGUE['select_hero_pool']
                or str(member[7]) not in NAMES and not (roster_shells and member.get(1))
                or source_heroes is not None and str(member[7]) not in source_heroes
                or type(member.get(1)) is not bytes or type(member.get(30, False)) is not bool):
            raise ValueError('invalid actor member association')
        if kind == 1:
            if position != humans.index(member_guid.decode())+1:
                raise ValueError('human actor position differs from allocation')
            if member_guid == session.member_guid and member.get(28) != session.player.role_guid:
                raise ValueError('actor human differs from allocated player')
        positions.add(position)
        name = member[1] or NAMES[str(member[7])].encode()
        actors.append(Actor(position, member_guid, faction, name, kind == 2,
                            member.get(30, False), member[7], position))
    actors.sort(key=lambda actor: actor.position)
    # Other original systems consume IDs too; this isolated startup reserves 1..10 for actors.
    startup.actors = {actor.guid: actor for actor in actors}
    return actors
