"""Only the active map's fountain speed prerequisite, without a combat buff engine."""
from dataclasses import dataclass

import msgpack

from .hero_select import notify_frame
from .pregame import DATA


@dataclass
class Fountain:
    faction: int
    base_speed: float
    in_well: bool = False
    next_check_ms: int = 200
    next_refresh_ms: int | None = None
    buff_start_ms: int | None = None
    next_damp_ms: int = 0
    ratio: float = 0

    def update(self, movement, elapsed_ms):
        frames = []
        refreshed = False
        if elapsed_ms >= self.next_check_ms:
            self.next_check_ms = elapsed_ms + 200
            inside = any((movement.x-x)**2 + (movement.z-z)**2 < radius**2
                         for x, z, radius, faction, buffs in DATA['quanshui_triggers']
                         if faction == self.faction and buffs == [100025])
            if inside != self.in_well:
                self.in_well = inside
                refreshed = True
                frames.append(('NotifyQuanshuiStatus', notify_frame(
                    msgpack.ExtType(43, str(movement.unit_guid).encode()), inside, 408)))
        if self.in_well and (self.next_refresh_ms is None or elapsed_ms >= self.next_refresh_ms):
            refreshed = True
        if refreshed:
            self.buff_start_ms = elapsed_ms
            self.next_refresh_ms = elapsed_ms + 500 if self.in_well else None
            self.next_damp_ms = elapsed_ms
        if self.buff_start_ms is not None and elapsed_ms >= self.next_damp_ms:
            self.ratio = max(0, 1 - (elapsed_ms-self.buff_start_ms) / 6000)
            self.next_damp_ms = elapsed_ms + 100
        speed = self.base_speed * (1 + .7 * self.ratio)
        if speed > 52:
            speed = 52 + (speed-52) * .5
        if speed != movement.speed:
            movement.speed = speed
            movement.mapper.speed = speed
            org, calc = int(self.base_speed*1000), int(speed*1000)
            frames.append(('NotifyCombineUnitMod', notify_frame(
                [[movement.unit_guid, [[14, org if org == calc else [org, calc]]]]], 261)))
        return frames
