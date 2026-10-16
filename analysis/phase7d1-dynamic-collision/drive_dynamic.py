"""Operate original joysticks across explicit dev mapper transitions and retain evidence."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
name, count = sys.argv[1], int(sys.argv[2])
RUN = OUT / 'private' / name
DEVICES = ['127.0.0.1:%d' % (16384 + index * 32) for index in range(count)]
DOCS = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/Documents/'
RUNTIME = DOCS.rsplit('Documents/', 1)[0] + 'log.txt'
sequence = 0
building = json.loads((OUT / 'private/maps/dynamic-footprints.json').read_text())['buildings']['27']['building']['mapper']


def adb(device, *args):
    return subprocess.run(['adb', '-s', device, *map(str, args)], check=True,
                          capture_output=True, timeout=15).stdout


def read_json(path):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def command(operation):
    global sequence
    sequence += 1
    value = dict(sequence=sequence, operation=operation, obstacle=27, mapper=building,
        positions={'11': [-438., -386.], '12': [-438., -382.]})
    local = RUN / 'control-next.json'
    local.write_text(json.dumps(value))
    for device in DEVICES:
        adb(device, 'push', local, DOCS + 'phase7d1-control.json.tmp')
        adb(device, 'shell', 'mv', DOCS + 'phase7d1-control.json.tmp', DOCS + 'phase7d1-control.json')
    for attempt in range(100):
        try:
            local.replace(RUN / 'control.json')
            break
        except PermissionError:
            if attempt == 99:
                raise
            time.sleep(.01)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        complete = True
        for index, device in enumerate(DEVICES):
            client = RUN / ('client%d' % index)
            server = read_json(client / 'dev_control_ack.json')
            try:
                raw = adb(device, 'shell', 'cat', DOCS + 'phase7d1-control-ack.json')
                native = json.loads(raw)
            except (subprocess.SubprocessError, ValueError):
                complete = False
                continue
            if server and server['sequence'] == native['sequence'] == sequence:
                (client / ('command-%d-native.json' % sequence)).write_bytes(raw)
                (client / ('command-%d-server.json' % sequence)).write_text(json.dumps(server, indent=2))
            else:
                complete = False
        if complete:
            print('Applied', sequence, operation, 'on server and', count, 'native clients', flush=True)
            return
        time.sleep(.2)
    raise TimeoutError('server/native command acknowledgement missing')


def snapshot(label):
    time.sleep(2.5)
    command('sample')
    for index, device in enumerate(DEVICES):
        client = RUN / ('client%d' % index)
        ack = json.loads((client / 'dev_control_ack.json').read_text())
        (client / (label + '-server.json')).write_text(json.dumps(ack['state'], indent=2))
        adb(device, 'pull', RUNTIME, client / (label + '-runtime.txt'))
        (client / (label + '-screen.png')).write_bytes(adb(device, 'exec-out', 'screencap', '-p'))
    print('Captured', label, flush=True)


def steer(duration=4100):
    def gesture(device):
        adb(device, 'shell', 'input', 'swipe', 204, 706, 350, 706, duration)
    with ThreadPoolExecutor(count) as pool:
        list(pool.map(gesture, DEVICES))


if __name__ == '__main__':
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline:
        states = [read_json(RUN / ('client%d' % index) / 'gameplay.json') for index in range(count)]
        if all(state and state['total_tick'] >= 12000 for state in states):
            break
        time.sleep(.1)
    else:
        raise TimeoutError('clients did not reach active gameplay')
    if '--resume' in sys.argv:
        sequence = json.loads((RUN / 'control.json').read_text())['sequence']
    else:
        command('position')
        time.sleep(7)
        steer(1800)
        snapshot('present')
        command('remove')
    command('position')
    time.sleep(1)
    steer()
    snapshot('removed')
    command('restore')
    command('position')
    time.sleep(1)
    steer(1800)
    snapshot('restored')
    if count == 2:
        adb(DEVICES[1], 'shell', 'am', 'force-stop', 'com.netease.g104na.gb')
        DEVICES = DEVICES[:1]
        count = 1
        time.sleep(2)
        steer(800)
        snapshot('survivor')
    for device in DEVICES:
        adb(device, 'shell', 'am', 'force-stop', 'com.netease.g104na.gb')
    print('Dynamic collision gesture sequence completed', flush=True)
