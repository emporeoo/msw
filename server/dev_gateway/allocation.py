"""One temporary match allocation and its combat endpoint assignment (in memory only)."""
from dataclasses import dataclass, field
import ipaddress

from .room import project_id


@dataclass(frozen=True)
class CombatEndpoint:
    """CombatGameStart combat_info keys read by YieldConnectCombat/TryConnectServer."""
    subid: int
    gate_ip: str
    gate_port: int

    def __post_init__(self):
        if type(self.subid) is not int or self.subid <= 0:
            raise ValueError('combat subid must be a positive int routing handle')
        ipaddress.IPv4Address(self.gate_ip)
        if not 1 <= self.gate_port <= 65535:
            raise ValueError('combat gate port outside TCP/UDP range')

    @property
    def combat_name(self):
        return 'game_%d' % self.subid

    def combat_info(self):
        # is_room omitted: original default False keeps the 1000ms YieldConnectCombat delay.
        return {'subid': self.subid, 'gate_ip': self.gate_ip, 'gate_port': self.gate_port}


@dataclass
class Allocation:
    map_guid: str
    match_id: int
    group_guid: str
    humans: list
    endpoint: CombatEndpoint
    confirmed: set = field(default_factory=set)
    state: str = 'CONFIRMING'

    def confirm_info(self, icon=0, frame=0):
        # MatchPlayer.PackConfirm per human; vs-computer match_confirm renders an empty
        # second team with its own computer placeholders (SetInfoToEnptyTeam).
        return [[{'guid': guid, 'group_guid': self.group_guid, 'icon': icon, 'frame': frame,
                  'is_robot': False, 'confirmed': guid in self.confirmed, 'confirm_delay': 0}
                 for guid in self.humans], []]

    def confirm(self, guid, map_guid):
        if map_guid != self.map_guid or guid not in self.humans:
            raise ValueError('confirmation does not match the allocation')
        if self.state not in ('CONFIRMING', 'ALLOCATED'):
            raise ValueError('allocation is not awaiting confirmation')
        self.confirmed.add(guid)
        if self.confirmed == set(self.humans):
            self.state = 'ALLOCATED'
        return self.state == 'ALLOCATED'


class Allocations:
    def __init__(self, endpoint):
        self.endpoint = endpoint
        self.current = None
        self.generation = 0

    def allocate(self, request, team):
        if self.current is not None:
            raise ValueError('an allocation already exists')
        self.generation += 1
        humans = [m['guid'] for m in team.members if not m['is_robot']]
        self.current = Allocation(project_id('MSWMAP', self.generation), request.match_id,
                                  team.guid, humans, self.endpoint)
        return self.current

    def handed_off(self):
        if self.current is None or self.current.state != 'ALLOCATED':
            raise ValueError('combat handoff requires a confirmed allocation')
        self.current.state = 'HANDED_OFF'
        return self.current

    def close(self):
        self.current = None
