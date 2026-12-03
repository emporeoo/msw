"""Pin the source animation clock/event contracts without recovered execution."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_name('animation_source_sol2.json')


def derive():
    result = {}
    for virtual, names in {
        'gcore/entities/anim_control.py': ('ReleaseAnimEvent', 'TryTrigger', 'ExecuteCallback',
            'RegisterEvent', 'TriggerEvent', 'SetRate', 'SetRangeRate', 'SetAnimRateScale',
            'UpdateAnim', 'PlayAnim', 'IsStop', 'StopAnim'),
        'gcore/components/anim_comp.py': ('_animChooseAnimControl', 'animPlayAnim',
            'animRegisterAnimEvent', '_UpdateAnimControl', 'animGetAnimPassedTime', 'animStopAnim'),
        'gcore/systems/anim_system.py': ('UpdateFrame_Anim',),
        'gcore/action/spell_action.py': ('Action_PlayMainAnimation', 'Action_RegisterAnimEvent',
            'DefaultRegAnimEvent', '_UnitPlayAnim')}.items():
        bodies = functions(virtual, names)
        result[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in bodies.items()})
    return dict(classification='CONFIRMED recovered source clock; dedicated-server parity UNKNOWN', sources=result,
                boundaries='Clock/event service only; no new live spell, geometry, charge or parallel cast eligibility',
                unit_order='INFERRED project order by GUID; source unit set order is not reproduced')


if __name__ == '__main__':
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Animation source contracts verified')
