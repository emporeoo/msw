"""Send the proven PlayerAvatar creation/promotion before its activity retry."""
import time

from .login_experiment import LoginExperiment
from .player import PLAYER_CLASS_INDEX, PLAYER_ENTITY_ID, player_create_frame, player_profile, player_promote_frame


class LoginSuccessExperiment(LoginExperiment):
    def __init__(self, out, emit, save, send, send_pair):
        super().__init__(out, emit, save, send)
        self.send_pair = send_pair

    def make_profile(self):
        return player_profile(time.time_ns() // 1000000, self.flow.region)

    def poll(self, account_state):
        if self.flow.state == 'LOGIN_RECEIVED' and account_state == 'ACCOUNT_PROMOTED':
            profile = self.make_profile()
            frames = (player_create_frame(profile,self.player_entity_id), player_promote_frame(self.player_entity_id))
            wires = self.send_pair(frames)
            self.sent_bytes += sum(map(len, wires))
            self.sent_count += 2
            for name, frame, wire in zip(('player_create_sent', 'player_promotion_sent'), frames, wires):
                values = dict(method_index=frame.method_index, plain_frame_hex=frame.encode().hex(),
                              protobuf_hex=frame.payload.hex(), hex=wire.hex(), length=len(wire),
                              entity_id_hex=self.player_entity_id.hex(), same_tcp_write=True)
                if name == 'player_create_sent':
                    values.update(profile=profile, class_index=PLAYER_CLASS_INDEX)
                self.save(name + '.json', self.emit(name, **values))
            self.flow.advance('LOGIN_RECEIVED', 'PLAYER_PROMOTION_SENT')
        return super().poll(account_state)
