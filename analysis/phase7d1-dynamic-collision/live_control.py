"""Explicit development-only mapper commands for the bounded human proof."""
import json
from pathlib import Path
from threading import RLock

import msgpack

from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.hero_select import notify_frame


class LiveControl:
    def __init__(self, directory, assets):
        self.directory, self.assets = Path(directory), assets
        self.lock = RLock()
        self.world_sequence = 0
        self.applied = {}

    def poll(self, gateway):
        path = self.directory / 'control.json'
        if not path.exists():
            return
        try:
            command = json.loads(path.read_text())
        except json.JSONDecodeError:
            return
        movement = gateway.sessions.current.gameplay.movement
        identity = movement.unit_guid
        sequence = command['sequence']
        with self.lock:
            if sequence <= self.applied.get(identity, 0):
                return
            operation = command['operation']
            if operation in ('remove', 'restore'):
                if command['obstacle'] != 27:
                    raise ValueError('dev proof permits only actual building 27')
                if sequence > self.world_sequence:
                    if operation == 'remove':
                        self.assets.world.remove(27)
                    else:
                        self.assets.world.add(27)
                    self.world_sequence = sequence
            elif operation == 'sample':
                pass
            elif operation == 'position':
                x, z = command['positions'][str(identity)]
                with self.assets.world.lock:
                    movement.direction = movement.last_input_ms = None
                    movement.mapper.x, movement.mapper.z = x, z
                    movement.mapper.set_grid(self.assets.grid(1, 0))
                    movement.x, movement.z = movement.mapper.x, movement.mapper.z
                gateway.send('NotifySetParentTile', notify_frame(
                    msgpack.ExtType(43, str(identity).encode()), 0, x, z, 4))
            else:
                raise ValueError('unsupported dev proof command')
            self.applied[identity] = sequence
            record = dict(sequence=sequence, operation=operation, unit_guid=identity,
                position=[movement.x, movement.z], world=self.assets.world.snapshot(),
                state=gateway.sessions.current.gameplay.snapshot(gateway.sessions.current),
                development_only=True, persisted=False)
            gateway.event('dev_collision_control', **record)
            gateway.save('dev_control_ack.json', record)


class ProofGateway(CombatGateway):
    def __init__(self, *args, control, **kwargs):
        self.control = control
        super().__init__(*args, **kwargs)

    def update_gameplay(self):
        self.control.poll(self)
        super().update_gameplay()
