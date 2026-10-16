"""Ordered private evidence writes outside the combat selector thread."""
from copy import deepcopy
import json
from queue import Full, Queue
from threading import Thread


class EvidenceWriter:
    def __init__(self, out):
        self.out = out
        self.pending = Queue(maxsize=4096)
        self.error = None
        self.worker = Thread(target=self._run, name='combat-evidence')
        self.worker.start()

    def _submit(self, name, value):
        if self.error is not None:
            raise RuntimeError('private evidence writer failed') from self.error
        try:
            self.pending.put_nowait((name, deepcopy(value)))
        except Full as error:
            raise RuntimeError('private evidence backlog exceeded 4096 records') from error

    def event(self, value):
        self._submit(None, value)

    def save(self, name, value):
        self._submit(name, value)

    def _run(self):
        events = None
        try:
            events = (self.out / 'events.jsonl').open('w', encoding='utf8', buffering=1)
        except Exception as error:
            self.error = error
        while True:
            item = self.pending.get()
            try:
                if item is None:
                    break
                if self.error is None:
                    name, value = item
                    if name is None:
                        line = json.dumps(value)
                        events.write(line + '\n')
                        print(line, flush=True)
                    else:
                        target = self.out / name
                        temporary = target.with_suffix(target.suffix + '.tmp')
                        temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')
                        temporary.replace(target)
            except Exception as error:
                self.error = error
            finally:
                self.pending.task_done()
        if events is not None:
            try:
                events.close()
            except Exception as error:
                self.error = error

    def close(self):
        self.pending.put(None)
        self.worker.join()
        if self.error is not None:
            raise RuntimeError('private evidence writer failed') from self.error
