"""Record sequential Android screenrecord segments and verify every private copy."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

PHASE = Path(__file__).resolve().parents[1]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('run', type=Path)
    cli.add_argument('--duration', type=int, default=480)
    args = cli.parse_args()
    run = args.run.resolve()
    assert run.is_relative_to((PHASE / 'private/live').resolve()) and run.is_dir()
    assert 1 <= args.duration <= 900 and not (run / 'video-capture.json').exists()
    adb = ['adb', '-s', '127.0.0.1:16384']
    rows = []
    remaining = args.duration
    while remaining:
        index = len(rows)
        duration = min(180, remaining)
        remote = '/sdcard/phase7j2-%s-%s.mp4' % (run.name, index)
        local = run / ('visible-wave-%s.mp4' % index)
        assert not local.exists()
        assert subprocess.run(adb + ['shell', 'test', '-e', remote], capture_output=True).returncode == 1
        row = dict(segment=index, capture_start_wall=time.time(), duration=duration,
                   remote_file_created_by_this_run=True)
        with (run / ('screenrecord-%s-stderr.txt' % index)).open('x') as errors:
            recording = subprocess.Popen(adb + ['shell', 'screenrecord', '--time-limit', str(duration),
                '--bit-rate', '4000000', remote], stdout=subprocess.DEVNULL, stderr=errors,
                creationflags=subprocess.CREATE_NO_WINDOW)
            assert recording.wait(timeout=duration + 20) == 0, 'screenrecord failed'
        subprocess.run(adb + ['pull', remote, str(local)], check=True, capture_output=True)
        remote_hash = subprocess.run(adb + ['shell', 'sha256sum', remote], check=True,
                                    capture_output=True).stdout.decode().split()[0]
        row['video_sha256'] = hashlib.sha256(local.read_bytes()).hexdigest()
        assert row['video_sha256'] == remote_hash
        subprocess.run(adb + ['shell', 'rm', remote], check=True)
        assert subprocess.run(adb + ['shell', 'test', '-e', remote], capture_output=True).returncode == 1
        row['own_remote_video_removed_after_verified_pull'] = True
        row['local_name'] = local.name
        rows.append(row)
        (run / 'video-capture-progress.json').write_text(json.dumps(rows, indent=2) + '\n')
        remaining -= duration
    with (run / 'video-capture.json').open('x') as stream:
        stream.write(json.dumps(rows, indent=2) + '\n')
    print(json.dumps(dict(segments=len(rows), total_requested_seconds=args.duration,
                         all_pulled_verified_removed=True)))


if __name__ == '__main__':
    main()
