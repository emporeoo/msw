"""Build project-owned development overrides; never stage automatically."""
import argparse
import hashlib
import json
from pathlib import Path
from build_nxs import build

ROOT = Path(__file__).resolve().parent
ORIGINAL_CONFIG_SHA256 = '7ce50444f78aed3fb351bc47928bff51f668208dab18554e4e28a25d6677f35f'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('marker', 'unblock', 'observe', 'account-observe', 'promotion-observe', 'login-observe', 'login-success', 'hall-observe', 'persistent-hall', 'practice-observe', 'match-observe', 'combat-observe'))
    args = parser.parse_args()
    build_mode = args.mode
    if args.mode in ('hall-observe', 'persistent-hall', 'practice-observe', 'match-observe', 'combat-observe'):
        args.mode = 'login-success'
    original = (ROOT / 'backups/neox.xml').read_bytes()
    if hashlib.sha256(original).hexdigest() != ORIGINAL_CONFIG_SHA256:
        parser.error('neox.xml backup differs from the runtime config used in the proven test')
    config = original.decode('utf8').replace('\r\n', '\n')
    needle = "<filesystem name='script'>"
    if config.count(needle) != 1:
        parser.error('expected exactly one script filesystem')
    config = config.replace(needle, needle +
        "\n\t\t\t<loader name='discrete' opener='sys' root='%DOC_DIR%/dev-phase5a/script' depth='0'/>")
    observing = args.mode in ('observe', 'account-observe', 'promotion-observe', 'login-observe', 'login-success')
    source = ROOT / 'src' / (('unblock' if observing else args.mode) + '.py')
    source_bytes = source.read_bytes()
    if observing:
        source_bytes = source_bytes.replace(b'return original_connect(host, port)',
            b'result = original_connect(host, port)\n            _phase5b_observe(__builtin__.genv.gate_client)\n            return result')
        source_bytes += b'\n' + (ROOT / 'src/observe.py').read_bytes()
    if args.mode in ('account-observe', 'promotion-observe', 'login-observe', 'login-success'):
        source_bytes = source_bytes.replace(b'_phase5b_observe(__builtin__.genv.gate_client)',
            b'_phase5b_observe(__builtin__.genv.gate_client)\n            _phase5c_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/account_observe.py').read_bytes()
    if args.mode in ('promotion-observe', 'login-observe', 'login-success'):
        source_bytes = source_bytes.replace(b'_phase5c_observe(__builtin__.genv.gate_client)',
            b'_phase5c_observe(__builtin__.genv.gate_client)\n            _phase5d_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/promotion_observe.py').read_bytes()
    if args.mode in ('login-observe', 'login-success'):
        source_bytes = source_bytes.replace(b'_phase5d_observe(__builtin__.genv.gate_client)',
            b'_phase5d_observe(__builtin__.genv.gate_client)\n            _login_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/login_observe.py').read_bytes()
    if args.mode == 'login-success':
        source_bytes = source_bytes.replace(b'_login_observe(__builtin__.genv.gate_client)',
            b'_login_observe(__builtin__.genv.gate_client)\n            _success_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/success_observe.py').read_bytes()
    if build_mode in ('hall-observe', 'persistent-hall', 'practice-observe', 'match-observe', 'combat-observe'):
        source_bytes = source_bytes.replace(b'_success_observe(__builtin__.genv.gate_client)',
            b'_success_observe(__builtin__.genv.gate_client)\n            _hall_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/hall_observe.py').read_bytes()
    if build_mode in ('persistent-hall', 'practice-observe', 'match-observe', 'combat-observe'):
        source_bytes = source_bytes.replace(b'_hall_observe(__builtin__.genv.gate_client)',
            b'_hall_observe(__builtin__.genv.gate_client)\n            _guest_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/guest_observe.py').read_bytes()
    if build_mode in ('practice-observe', 'match-observe', 'combat-observe'):
        source_bytes = source_bytes.replace(b'_guest_observe(__builtin__.genv.gate_client)',
            b'_guest_observe(__builtin__.genv.gate_client)\n            _practice_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/practice_observe.py').read_bytes()
    if build_mode in ('match-observe', 'combat-observe'):
        source_bytes = source_bytes.replace(b'_practice_observe(__builtin__.genv.gate_client)',
            b'_practice_observe(__builtin__.genv.gate_client)\n            _match_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/match_observe.py').read_bytes()
    if build_mode == 'combat-observe':
        source_bytes = source_bytes.replace(b'_match_observe(__builtin__.genv.gate_client)', b'_match_observe(__builtin__.genv.gate_client)\n            _combat_observe(__builtin__.genv.gate_client)')
        source_bytes += b'\n' + (ROOT / 'src/combat_observe.py').read_bytes()
    nxs = build(source_bytes, 'DEVELOPMENT_ONLY/' + args.mode + '.py')
    generated = ROOT / 'generated'
    target = generated / 'script/game_hall/__init__.nxs'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(nxs)
    (generated / 'neox.xml').write_text(config, encoding='utf8')
    (generated / 'server_list').write_bytes(b'950104 Phase5A_DEV pub dev5a 192.168.1.42:22104\n')
    files = [target, generated / 'neox.xml', generated / 'server_list']
    record = {'mode': build_mode, 'original_config_sha256': ORIGINAL_CONFIG_SHA256,
              'files': [{'path': str(p.relative_to(ROOT)), 'size': p.stat().st_size,
                         'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
    (generated / 'build.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
