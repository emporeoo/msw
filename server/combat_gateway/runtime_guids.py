"""One non-reusing namespace for runtime entities in a bounded match."""
from threading import Lock


class RuntimeGuids:
    def __init__(self):
        self.lock = Lock()
        self.next_guid = 66

    def allocate(self):
        with self.lock:
            guid = self.next_guid
            self.next_guid += 1
            return guid
