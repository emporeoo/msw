"""In-memory compatibility identity and one login bootstrap state."""
from dataclasses import dataclass

from .bootstrap import ACCOUNT_ENTITY_ID
from .player import PLAYER_ENTITY_ID


@dataclass
class LoginState:
    state: str = 'WAIT_LOGIN'
    account_entity_id: bytes = ACCOUNT_ENTITY_ID
    compatibility_account: str = 'msw-development'
    compatibility_aid: int = 1
    region: int | None = None
    pending_player_id: bytes | None = None

    def received(self, request):
        if self.state != 'WAIT_LOGIN' or request['region'] != 4:
            raise ValueError('unexpected login order or unaudited region')
        self.region = request['region']
        self.pending_player_id = PLAYER_ENTITY_ID
        self.state = 'LOGIN_RECEIVED'

    def advance(self, expected, target):
        if self.state != expected:
            raise ValueError('invalid login state transition')
        self.state = target
