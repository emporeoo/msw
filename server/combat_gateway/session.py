"""Ephemeral association to the existing hall-owned match allocation."""
from dataclasses import dataclass, field
import hashlib
import re

from server.dev_gateway.player import PLAYER_ENTITY_ID
from server.dev_gateway.protocol import parse_connect_server


def connect_request(frame):
    request = parse_connect_server(frame)
    if set(request) != {'type', 'deviceid', 'entityid', 'authmsg', 'dstn'}:
        raise ValueError('unexpected combat connect field set')
    if request['type'] != 0:
        raise ValueError('only NEW_CONNECTION is supported at this boundary')
    if re.fullmatch(b'[0-9a-f]{24}', request['deviceid']) is None:
        raise ValueError('invalid combat transport device id')
    if request['entityid'] != PLAYER_ENTITY_ID:
        raise ValueError('combat entity is not the hall PlayerAvatar')
    if not request['authmsg'] or len(request['authmsg']) > 128:
        raise ValueError('missing or oversized combat device identity')
    return request


@dataclass
class CombatSession:
    allocation: object
    player: object
    device_id: bytes
    udid: bytes = field(repr=False)
    state: str = 'CONNECTED'
    verify_code: bytes = field(init=False, repr=False)
    bootstrap: object = field(default=None, repr=False)
    selection: object = field(default=None, repr=False)
    loading: object = field(default=None, repr=False)
    startup: object = field(default=None, repr=False)
    gameplay: object = field(default=None, repr=False)

    def __post_init__(self):
        # The client only stores this string, appending UDID for future reconnects.
        self.verify_code = ('7b' + self.allocation.map_guid).encode('ascii')

    def snapshot(self):
        return dict(state=self.state, entity_id_hex=PLAYER_ENTITY_ID.hex(),
            aid=self.player.aid, role_guid=self.player.role_guid, region=self.player.region,
            map_guid=self.allocation.map_guid, match_id=self.allocation.match_id,
            group_guid=self.allocation.group_guid, subid=self.allocation.endpoint.subid,
            destination=self.allocation.endpoint.combat_name,
            device_id_sha256=hashlib.sha256(self.device_id).hexdigest(),
            udid_length=len(self.udid), udid_sha256=hashlib.sha256(self.udid).hexdigest(),
            verification_code_sha256=hashlib.sha256(self.verify_code).hexdigest(), persisted=False)

    def close(self):
        self.state = 'CLOSED'
        if self.gameplay is not None:
            self.gameplay.close()
        self.gameplay = None
        if self.selection is not None:
            self.selection.close()
        if self.loading is not None:
            self.loading.close()
        if self.startup is not None:
            self.startup.close()
        self.startup = None
        self.loading = None
        self.bootstrap = None
        self.selection = None
        self.udid = self.device_id = self.verify_code = b''


class Sessions:
    def __init__(self, hall):
        self.hall = hall
        self.current = None

    def connect(self, request):
        if self.current is not None:
            raise ValueError('duplicate active combat session')
        allocation = self.hall.allocations.current
        if (allocation is None or allocation.state != 'HANDED_OFF'
                or PLAYER_ENTITY_ID.hex() not in allocation.humans):
            raise ValueError('combat connection has no active player allocation')
        if request['dstn'] != allocation.endpoint.combat_name.encode('ascii'):
            raise ValueError('combat destination differs from allocated game instance')
        self.current = CombatSession(allocation, self.hall.player, request['deviceid'], request['authmsg'])
        return self.current

    def close(self):
        if self.current:
            self.current.close()
        self.current = None
