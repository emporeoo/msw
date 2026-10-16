"""Source-backed full-state movement sender for the bounded human actor."""
from dataclasses import dataclass

from .hero_select import notify_frame


@dataclass
class PositionSender:
    last_heading: int | None = None
    sent: int = 0

    def update(self, guid, x, z, heading, wall_ms):
        if self.sent and self.last_heading is None and heading is None:
            return None
        self.last_heading = heading
        self.sent += 1
        return notify_frame([[guid, heading, [int(x * 10), int(z * 10), 1], wall_ms, 0]], 12)
