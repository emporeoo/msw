"""Clock/gold synchronization and the separate gameplay ping/pong contract."""
from dataclasses import dataclass

from .hero_select import notify_frame
from .pregame import client_values
from .static_world import DATA


@dataclass
class Sync:
    gold: list
    accumulator: int = 0
    sent: int = 0
    pongs: int = 0
    combat: object = None

    @classmethod
    def create(cls, session):
        gold = []
        for hero in session.startup.world.heroes:
            template = DATA['unit_templates'][str(hero['unit_id'])]['base']
            gold.append([hero['guid'], int(template['4'] * 100), int(template['5'] * 100), 0, 0])
        return cls(gold, combat=session.startup.world.combat)

    def update(self, delta_ms, total_tick, multi_tick_times):
        if type(delta_ms) is not int or delta_ms <= 0 or multi_tick_times != 1:
            raise ValueError('unsupported frame delta or multiplier')
        self.accumulator += delta_ms
        if self.accumulator < 1000:
            return None
        self.accumulator = 0
        self.sent += 1
        if self.combat is not None:
            self.gold = self.combat.gold_rows()
        return notify_frame(total_tick, self.gold, False, multi_tick_times, 235)

    def receive(self, frame, session):
        if frame.method_index != 7:
            return None, None
        values = client_values(frame)
        if values[-1] != 801:
            return None, None
        human = session.member_guid
        if (len(values) != 4 or values[0] != human or type(values[1]) is not int
                or values[1] < 0 or type(values[2]) is not int):
            raise ValueError('invalid gameplay ping identity or shape')
        self.pongs += 1
        return dict(method='NotifyPing', opcode=801, replied=True), notify_frame(values[1], values[2], 802)

    def snapshot(self):
        return dict(accumulator=self.accumulator, recurring_235_sent=self.sent,
                    pongs=self.pongs, sync_list=self.gold, economy_simulated=False)
