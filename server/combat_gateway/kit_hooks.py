"""Match-owned source event subscriptions alongside the existing direct hook adapters."""
from collections import namedtuple
import json
import logging
import math
from pathlib import Path

DATA = json.loads(Path(__file__).with_name('kit_hook_data.json').read_text(encoding='utf-8'))
EventCallback = namedtuple('EventCallback', DATA['callback_fields'])
DEFAULT_PRIORITY = (1 << 63) - 1
NAMES = {value: name for name, value in DATA['events'].items()}
CUSTOM_EVENTS = frozenset(DATA['custom_events'].values())


def unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


class KitHooks:
    def __init__(self, core):
        self.core = core
        self.priorities = {}
        self.bound = {}

    @staticmethod
    def name(event):
        if isinstance(event, str) and (event in DATA['events'] or event in CUSTOM_EVENTS):
            return event
        if type(event) is int and event in NAMES:
            return NAMES[event]
        unsupported('unknown source callback event')

    def subscribe(self, guid, key, event, duration, function, arguments):
        event = self.name(event)
        kit = self.core.heroes.get(guid)
        if kit is None or not callable(function):
            unsupported('source callback requires a registered kit owner and callable')
        if type(duration) not in (int, float) or not math.isfinite(duration):
            unsupported('invalid source callback duration')
        priority = arguments.get('event_priority', DEFAULT_PRIORITY)
        if type(priority) not in (int, float) or not math.isfinite(priority):
            unsupported('invalid source callback priority')
        try:
            hash(key)
        except TypeError:
            unsupported('invalid source callback key')
        end = self.core.combat.tick + duration if duration else None
        callback = EventCallback(key, event, function, dict(arguments), end, priority)
        self.core.subscribe(kit, event, key, callback)
        if priority != DEFAULT_PRIORITY:
            ordered = self.priorities.setdefault((guid, event), [])
            ordered.append(key)
            ordered.sort(key=lambda item: kit.hooks[event][item].priority)
        owner = getattr(function, '__self__', None)
        owner_guid = getattr(owner, 'guid', None)
        if (type(owner_guid) is int and owner_guid != guid
                and self.core.combat.heroes.get(owner_guid) is owner):
            callback.kwargs['__bound_method_unit_guid'] = owner_guid
            self.bound.setdefault(owner_guid, set()).add((guid, event, key))
        return callback

    def unsubscribe(self, kit, event, key):
        callbacks = kit.hooks.get(event)
        if callbacks is None or key not in callbacks:
            return
        callback = callbacks.pop(key)
        if not callbacks:
            kit.hooks.pop(event, None)
        token = kit.guid, event
        ordered = self.priorities.get(token)
        if ordered is not None and key in ordered:
            ordered.remove(key)
            if not ordered:
                self.priorities.pop(token, None)
        if isinstance(callback, EventCallback):
            owner = callback.kwargs.get('__bound_method_unit_guid')
            bindings = self.bound.get(owner)
            if bindings is not None:
                bindings.discard((kit.guid, event, key))
                if not bindings:
                    self.bound.pop(owner, None)

    def _call(self, guid, callback, arguments, catch_direct):
        from .combat_damage import UnsupportedCombat
        source_callback = isinstance(callback, EventCallback)
        try:
            if source_callback:
                arguments.update(callback.kwargs)
                callback.func(callback, self.core.combat.heroes[guid], arguments)
            else:
                callback(**arguments)
        except UnsupportedCombat:
            raise
        except Exception:
            if not source_callback and not catch_direct:
                raise
            logging.getLogger(self.core.__class__.__module__).exception('source event callback failed')

    def publish(self, guid, event, arguments, catch_direct=False):
        if type(event) is int:
            event = self.name(event)
        kit = self.core.heroes.get(guid)
        if kit is None:
            return
        callbacks = kit.hooks.get(event, {})
        if not callbacks:
            return
        token = guid, event
        ordered = self.priorities.get(token)
        if ordered:
            arguments['is_swallow_list'] = []
            now = self.core.combat.tick
            for key in reversed(ordered):
                callback = callbacks.get(key)
                if callback is None:
                    continue
                if isinstance(callback, EventCallback) and callback.end_tick is not None and callback.end_tick < now:
                    del callbacks[key]
                    ordered.remove(key)
                    continue
                self._call(guid, callback, arguments, catch_direct)
                if arguments['is_swallow_list']:
                    break
            if not ordered:
                self.priorities.pop(token, None)
            if not callbacks:
                kit.hooks.pop(event, None)
            # Source returns here if publication removed its last priority subscription.
            if token not in self.priorities:
                return
            keys = [key for key in callbacks if key not in ordered]
        else:
            keys = list(callbacks)
        now = self.core.combat.tick
        for key in keys:
            callback = callbacks.get(key)
            if callback is None:
                continue
            if isinstance(callback, EventCallback) and callback.end_tick is not None and callback.end_tick < now:
                del callbacks[key]
                continue
            self._call(guid, callback, arguments, catch_direct)

    def release(self, guid):
        for subject, event, key in list(self.bound.pop(guid, ())):
            kit = self.core.heroes.get(subject)
            if kit is not None:
                self.unsubscribe(kit, event, key)
        kit = self.core.heroes.get(guid)
        if kit is not None:
            for event, callbacks in list(kit.hooks.items()):
                for key in list(callbacks):
                    self.unsubscribe(kit, event, key)
            kit.hooks.clear()
        for token in [token for token in self.priorities if token[0] == guid]:
            self.priorities.pop(token)

    def close(self):
        for guid in list(self.core.heroes):
            self.release(guid)
        self.priorities.clear()
        self.bound.clear()
