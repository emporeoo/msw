"""Reuse the verified reversible workflow on the independent second VM."""
import hashlib
import inspect
import json
from pathlib import Path
import sys

import device_session as workflow

OUT = Path(__file__).resolve().parent/'second-client'
OUT.mkdir(exist_ok=True)
device = workflow.device
device.OUT = OUT
device.PRIVATE = OUT/'private'
device.PRIVATE.mkdir(exist_ok=True)
device.prior.DEVICE = '127.0.0.1:16416'


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'backup':
        sys.path.insert(0,str(device.ROOT))
        from server.dev_gateway.guest_bridge import GuestBridge
        GuestBridge(device.prior.DEVICE)
        device.main()
        hashes = (device.PRIVATE/'package-hashes-before.txt').read_text()
        expected = json.loads((OUT.parent/'arm64_mapper_target.json').read_text())['source_sha256']
        native = next(line.split()[0] for line in hashes.splitlines() if line.endswith('/libclient.so'))
        assert native == expected
        (OUT/'target.json').write_text(json.dumps(dict(native_sha256=native, matched_primary=True,
            credential_created_independently=True, cloned_player_data=False),indent=2)+'\n')
    elif mode == 'stage':
        build = json.loads((device.ROOT/'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'combat-observe'
        assert hashlib.sha256((device.PRIVATE/'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
        source = (device.ROOT/'dev-overrides/generated/server_list').read_bytes()
        assert source.count(b':22104') == 1
        server_list = device.PRIVATE/'staged-server_list'
        server_list.write_bytes(source.replace(b':22104',b':22114'))
        device.adb('shell','am','force-stop',device.APP)
        device.adb('shell','mkdir','-p',device.DOCS+'/dev-phase5a/script/game_hall')
        for local, remote in ((device.PRIVATE/'observer-secondary.nxs',
                               device.DOCS+'/dev-phase5a/script/game_hall/__init__.nxs'),
                              (device.ROOT/'dev-overrides/generated/neox.xml',device.RUNTIME+'/neox.xml'),
                              (server_list,device.DOCS+'/server_list')):
            device.adb('push',local,remote)
        print('Independent second-client observer staged on the separate hall endpoint')
    elif mode == 'capture':
        name = sys.argv[2]
        assert name.replace('-','').isalnum()
        device.adb('pull',device.RUNTIME+'/log.txt',device.PRIVATE/(name+'-runtime.txt'))
        device.adb('shell','screencap','-p','/sdcard/phase7c9-second.png')
        device.adb('pull','/sdcard/phase7c9-second.png',device.PRIVATE/(name+'-screen.png'))
    elif mode == 'cleanup':
        source = inspect.getsource(workflow.previous.phase6c.cleanup)
        source = source.replace("allowed = {", "allowed = {'localdata.3', '4d53574c4f47494e30303032.mq', '58218a352b4b8c9c.dat', 'config', 'lang_config', ")
        host_start = source.index('    generated = ')
        host_end = source.index("    device.save('cleanup.json'",host_start)
        source = source[:host_start]+source[host_end:]
        source = source.replace('host_generated_files_removed=True','host_generated_files_removed=False')
        namespace = dict(workflow.previous.phase6c.__dict__)
        exec(compile(source,__file__,'exec'),namespace)
        namespace['cleanup']()
        device.adb('shell','rm','-f','/sdcard/phase7c9-second.png')
    else:
        device.main()
