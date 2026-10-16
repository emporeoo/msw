"""A 15 Hz development scheduler; original server scheduling is outside recovered Python."""
from dataclasses import dataclass


@dataclass
class FrameLoop:
    start_ms: int
    frame_index: int = 0
    total_tick: int = 0
    last_poll_ms: int | None = None
    dropped_frames: int = 0
    dropped_ms: int = 0

    def advance(self, now_ms):
        if type(now_ms) is not int or now_ms < self.start_ms:
            raise ValueError('invalid monotonic frame time')
        if self.last_poll_ms is not None and now_ms < self.last_poll_ms:
            raise ValueError('frame clock regressed')
        self.last_poll_ms = now_ms
        due = ((now_ms - self.start_ms + 1) * 15 - 1) // 1000
        skip = max(0, due - self.frame_index - 5)
        if skip:
            self.frame_index += skip
            total = self.frame_index * 1000 // 15
            self.dropped_ms += total - self.total_tick
            self.dropped_frames += skip
            self.total_tick = total
        deltas = []
        while (self.frame_index + 1) * 1000 // 15 <= now_ms - self.start_ms:
            self.frame_index += 1
            total = self.frame_index * 1000 // 15
            deltas.append(total - self.total_tick)
            self.total_tick = total
        return deltas
