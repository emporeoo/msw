"""Check whether the two refused loaded buff rows are reachable from loaded spells."""
import sys

sys.path.insert(0, '.')
from server.combat_gateway import kit_core

targets = {100111, 100114}
for spell_id, proto in sorted(kit_core.SPELLS.items(), key=lambda kv: int(kv[0])):
    buffs = proto.get('buff_id') or proto.get('buff') or []
    if isinstance(buffs, int):
        buffs = [buffs]
    hit = targets & set(buffs if isinstance(buffs, (list, tuple, set)) else [])
    for row in proto.get('damage', ()) or ():
        extra = row.get('buff_id') or row.get('buff') or []
        if isinstance(extra, int):
            extra = [extra]
        hit |= targets & set(extra if isinstance(extra, (list, tuple, set)) else [])
    if hit:
        print('spell', spell_id, 'applies', sorted(hit))

print('--- any buff whose callback/effect names 100111 or 100114 ---')
for buff_id, proto in sorted(kit_core.BUFFS.items(), key=lambda kv: int(kv[0])):
    text = repr(proto)
    for target in sorted(targets):
        if str(target) in text:
            print('buff', buff_id, 'mentions', target)
