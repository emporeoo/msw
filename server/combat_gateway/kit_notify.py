"""Generic kit notification wire packing; gameplay and custom packers retain their owners."""
import json
from pathlib import Path

from .hero_select import notify_frame

DATA = json.loads(Path(__file__).with_name('kit_notify_data.json').read_text(encoding='utf-8'))
CUSTOM = frozenset(DATA['custom_packers'])


def pack(name, *arguments):
    from .combat_damage import UnsupportedCombat
    if not isinstance(name, str) or name not in DATA['opcodes']:
        raise UnsupportedCombat('unknown kit notification')
    if name in CUSTOM:
        raise UnsupportedCombat('%s requires its existing custom packer' % name)
    try:
        # The installed client retains supplied trailing defaults, including None.
        return notify_frame(*arguments, DATA['opcodes'][name])
    except (TypeError, ValueError, OverflowError) as error:
        raise UnsupportedCombat('unencodable kit notification parameters') from error
