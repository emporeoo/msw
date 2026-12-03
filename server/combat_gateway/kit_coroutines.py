"""Match-owned hand port of the neutral-clock TIME/FUNC YieldMgr branches."""
from dataclasses import dataclass
import logging
import math
from types import GeneratorType

LOG = logging.getLogger(__name__)


def unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


@dataclass(eq=False)
class KitTask:
    guid: int
    func: object
    manager: object
    func_name: str
    yield_type: int = 0
    wait_guid: int = 0
    wait_timer: int | None = None
    force_stop: bool = False
    is_stop: bool = False
    is_pause: bool = False


class KitCoroutines:
    def __init__(self, core):
        self.core = core
        self.tasks = {}
        self.callbacks = {}
        self.callback_parents = {}
        self.bindings = {}
        self.closed = False

    def unit_wait(self, unit, interval):
        """``unit.YieldTime``: scaled interval plus the source registration callbacks."""
        scaling = getattr(unit, 'time_scaling', 1)
        if type(scaling) not in (int, float) or not math.isfinite(scaling) or scaling <= 0:
            unsupported('invalid unit time scaling')
        return [interval * scaling, self._bind_timer, self._unbind_timer]

    def _bind_timer(self, guid, timer):
        self.bindings[guid] = timer

    def _unbind_timer(self, guid):
        self.bindings.pop(guid, None)

    def _owner(self, task):
        if task is not None and (not isinstance(task, KitTask) or task.manager is not self):
            unsupported('foreign coroutine handle')

    def _new(self, function):
        task = KitTask(self.core.combat.guids.allocate(), function, self, function.__name__)
        self.tasks[task.guid] = task
        return task

    def call(self, function, *args, **kwargs):
        if self.closed:
            return None
        result = function(*args, **kwargs)
        if type(result) is not GeneratorType:
            return result
        task = self._new(result)
        self.run(task)
        return task

    def _clear_timer(self, task):
        if task.wait_timer is not None:
            self.core._cancel_timer(task.wait_timer)
            # ``ClearGeneratorTimer`` drops the unit binding with the timer.
            self.bindings.pop(task.guid, None)
            task.wait_timer = None

    def _pop_callback(self, guid):
        parent = self.callbacks.pop(guid, None)
        if parent is not None:
            self.callback_parents.pop(parent.guid, None)
        return parent

    def _finish(self, task):
        parent = self._pop_callback(task.guid)
        if parent is not None:
            self.run(parent)

    def _bind(self, child, parent):
        if child.guid in self.callbacks:
            LOG.error('coroutine already has a waiting parent: %s', child.guid)
            return
        self.callbacks[child.guid] = parent
        self.callback_parents[parent.guid] = child

    def _elapsed(self, task):
        task.wait_timer = None
        self.run(task)

    def _unit_elapsed(self, task, end_callback):
        # ``_YieldTimerUnitCallback``: clear the handle, run the end callback, then resume.
        task.wait_timer = None
        end_callback and end_callback(task.guid)
        self.run(task)

    def run(self, task, value=None):
        from .combat_damage import UnsupportedCombat
        self._owner(task)
        if task is None or self.closed or task.force_stop or task.is_pause:
            return
        try:
            self._run(task, value)
        except UnsupportedCombat:
            self._fail(task)
            raise

    def _fail(self, task):
        # A refused child must never turn a later resume into successful parent completion.
        while task is not None:
            parent = self._pop_callback(task.guid)
            task.force_stop = True
            self._clear_timer(task)
            self.tasks.pop(task.guid, None)
            try:
                if task.func is not None and not task.func.gi_running:
                    task.func.close()
            except Exception:
                LOG.exception('coroutine cleanup after refusal failed: %s', task.guid)
            task = parent

    def _run(self, task, value=None):
        from .combat_damage import UnsupportedCombat
        self._owner(task)
        if task is None or self.closed or task.force_stop or task.is_pause:
            return
        from .kit_core import E
        kinds = E['EYieldType']
        while True:
            try:
                result = next(task.func) if value is None else task.func.send(value)
            except StopIteration:
                task.is_stop = True
                self.tasks.pop(task.guid, None)
                self._finish(task)
                return
            except UnsupportedCombat:
                self._clear_timer(task)
                self.tasks.pop(task.guid, None)
                raise
            except Exception:
                self._clear_timer(task)
                self.tasks.pop(task.guid, None)
                LOG.exception('coroutine failed: %s (%s)', task.guid, task.func_name)
                return
            value = None
            if type(result) in (int, float):
                kind, argument = kinds['TIME'], result
            elif type(result) is tuple:
                if len(result) < 2:
                    unsupported('invalid coroutine yield tuple')
                kind, argument = result[:2]
            elif type(result) is GeneratorType:
                kind, argument = kinds['FUNC'], result
            elif type(result) is list:
                if len(result) != 3:
                    unsupported('invalid unit-bound coroutine wait')
                kind, argument = kinds['BIND_UNIT'], tuple(result)
            elif type(result) is KitTask:
                kind, argument = kinds['GENETATOR_FUNC'], result
            else:
                if result is not None:
                    LOG.error('coroutine yielded an unknown result: %s', task.func_name)
                task.yield_type = kinds['NONE']
                continue
            if kind == kinds['TIME']:
                if type(argument) not in (int, float) or not math.isfinite(argument):
                    unsupported('invalid coroutine delay')
                if argument == 0:
                    LOG.error('coroutine yielded zero time: %s', task.func_name)
                    return
                task.yield_type = kind
                due = self.core.combat.tick + max(1, int(argument))
                task.wait_timer = self.core._later(due, lambda: self._elapsed(task))
                return
            if kind == kinds['BIND_UNIT']:
                # ``unit.YieldTime(interval)`` -> ``[interval * time_scaling, onAdd, onRemove]``.
                delay, start_callback, end_callback = argument
                if type(delay) not in (int, float) or not math.isfinite(delay):
                    unsupported('invalid unit-bound coroutine delay')
                for callback in (start_callback, end_callback):
                    if callback is not None and not callable(callback):
                        unsupported('invalid unit-bound coroutine callback')
                if delay == 0:
                    LOG.error('unit-bound coroutine yielded zero time: %s', task.func_name)
                    task.yield_type = kind
                    return
                task.yield_type = kind
                due = self.core.combat.tick + max(1, int(delay))
                task.wait_timer = self.core._later(
                    due, lambda: self._unit_elapsed(task, end_callback))
                start_callback and start_callback(task.guid, task.wait_timer)
                return
            if kind == kinds['FUNC']:
                if type(argument) is not GeneratorType:
                    unsupported('invalid nested coroutine')
                child = self._new(argument)
                task.yield_type, task.wait_guid = kind, child.guid
                self._bind(child, task)
                self.run(child)
                return
            if kind == kinds['GENETATOR_FUNC']:
                self._owner(argument)
                if argument.is_stop:
                    continue
                task.yield_type, task.wait_guid = kind, argument.guid
                self._bind(argument, task)
                return
            unsupported('unported coroutine yield mode')

    def stop(self, task, run_callback=True):
        from .combat_damage import UnsupportedCombat
        self._owner(task)
        if task is None or task.force_stop:
            return
        task.force_stop = True
        self._clear_timer(task)
        try:
            child = self.callback_parents.get(task.guid)
            if child is not None:
                self.stop(child, run_callback)
            if task.func is not None and not task.func.gi_running:
                task.func.close()
                self.tasks.pop(task.guid, None)
        except UnsupportedCombat:
            self._fail(task)
            raise
        except Exception:
            LOG.exception('coroutine stop failed: %s', task.guid)
            self.tasks.pop(task.guid, None)
        if run_callback:
            self._finish(task)
        else:
            self._pop_callback(task.guid)

    def pause(self, task):
        self._owner(task)
        if task is not None and not task.force_stop and not task.is_pause:
            task.is_pause = True
            self._clear_timer(task)

    def resume(self, task, value=None):
        self._owner(task)
        if task is not None and not task.force_stop and task.is_pause:
            task.is_pause = False
            self._clear_timer(task)
            self.run(task, value)

    def immediate(self, task, value=None):
        self._owner(task)
        if task is not None and not task.force_stop and not task.is_pause:
            self._clear_timer(task)
            self.run(task, value)

    def waiting(self, task):
        self._owner(task)
        return task is not None and not task.force_stop and task.wait_timer is not None

    def close(self):
        if self.closed:
            return
        for task in list(self.tasks.values()):
            self._clear_timer(task)
            try:
                task.func.close()
                task.func = None
            except Exception:
                continue
        self.tasks.clear()
        self.callbacks.clear()
        self.callback_parents.clear()
        self.bindings.clear()
        self.closed = True
