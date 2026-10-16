"""Build the proven hall bootstrap from a committed project player."""
from copy import deepcopy
import time

from server.persistence.db import PersistenceError
from .hall import HallExperiment
from .player import PLAYER_ENTITY_ID


class PersistentHallExperiment(HallExperiment):
    def __init__(self, out, emit, save, send, send_pair, repository, credential):
        super().__init__(out, emit, save, send, send_pair)
        self.repository = repository
        self.credential = credential
        self.player = None

    def request(self, frame):
        if self.flow.state != 'WAIT_LOGIN':
            return super().request(frame)
        super().request(frame)
        self.player, path = self.repository.resolve(self.credential, self.flow.region)
        self.flow.compatibility_account = self.player.account
        self.flow.compatibility_aid = self.player.aid
        evidence = dict(path=path, **self.player.evidence(), entity_id_hex=self.player_entity_id.hex())
        self.save('persistent_guest.json', evidence)
        self.emit('persistent_guest_resolved', **evidence)
        return False

    def make_profile(self):
        if self.player is None:
            raise PersistenceError('Persisted guest not resolved before player bootstrap')
        profile = deepcopy(self.player.profile)
        profile['base_comp'].update(account=self.player.account, aid=self.player.aid,
                                    role_guid=self.player.role_guid, region=self.player.region)
        profile.update(svr_time=time.time_ns() // 1000000, login_type=2)
        return profile
