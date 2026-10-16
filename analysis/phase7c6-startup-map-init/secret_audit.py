"""Reuse the existing secret audit and additionally inspect combat session labels."""
from pathlib import Path

source = (Path(__file__).resolve().parent.parent / 'phase7a-match-handoff/secret_audit.py').read_text()
source = source.replace('secrets.extend(udids)', '''
    for capture in (OUT / 'private').glob('*/combat_capture.json'):
        for event in json.loads(capture.read_text())['records']:
            if event['event'] == 'combat_frame' and event['method_index'] == 2:
                fields = decode(bytes.fromhex(event['frame_hex'])[6:], 'ConnectServerRequest')
                value = fields['authmsg']
                udids.update((value, value.hex().encode()))
    secrets.extend(udids)
    for folder in (OUT / 'private').iterdir():
        capture = folder / 'combat_capture.json'
        if not capture.is_file():
            continue
        for event in json.loads(capture.read_text())['records']:
            if event['event'] == 'combat_response' and event.get('method') == 'ConnectCombatSuccCb':
                fields = decode(bytes.fromhex(event['plain_frame_hex'])[6:], 'EntityMessage')
                code = msgpack.unpackb(fields['parameters'], raw=False)['code']
                secrets.extend((code, code.hex().encode()))''')
exec(compile(source, __file__, 'exec'))
