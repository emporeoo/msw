#!/usr/bin/env python2
import argparse
import ast
import binascii
import imp
import marshal
import os
import sys
import types
import zlib
from cStringIO import StringIO


def onmyoji_key():
    dn = 'j2h56ogodh3se'
    dt = '=dziaq.'
    df = '|os=5v7!"-234'
    return dn * 4 + (dt + dn + df) * 5 + '!#' + dt * 7 + df * 2 + "*&'"


def undo_onmyoji(data):
    prefix = ''.join(chr(ord(c) ^ 0x9a) for c in data[:128])
    return (prefix + data[128:])[::-1]


def save(path, data):
    with open(path, 'wb') as stream:
        stream.write(data)


def describe_constants(code, stream, depth=0):
    stream.write('%s%s names=%r\n' % ('  ' * depth, code.co_name, code.co_names))
    for value in code.co_consts:
        if isinstance(value, types.CodeType):
            describe_constants(value, stream, depth + 1)
        else:
            stream.write('%s%r\n' % ('  ' * (depth + 1), value))


def identify(data, base):
    payload = data[8:] if data[:4] == imp.get_magic() else data
    if payload[:1] == 'c':
        try:
            stream = StringIO(payload)
            code = marshal.load(stream)
            if not isinstance(code, types.CodeType) or stream.tell() != len(payload):
                raise ValueError('not one complete code object')
        except (ValueError, TypeError, EOFError, OverflowError) as error:
            print('  marshal rejected: %s' % error)
        else:
            save(base + '.marshal', payload)
            # A valid marshal object can still contain shuffled opcodes.
            save(base + '.unmapped.pyc', imp.get_magic() + '\x00' * 4 + payload)
            with open(base + '.constants.txt', 'wb') as stream:
                describe_constants(code, stream)
            print('  CODE: filename=%r name=%r' % (code.co_filename, code.co_name))
            return True
    if '\x00' not in data:
        try:
            tree = ast.parse(data, filename='<candidate>')
        except (SyntaxError, ValueError, TypeError):
            pass
        else:
            if tree.body:
                save(base + '.source.py', data)
                print('  SOURCE: syntax parses; inspect before treating as bootstrap')
                return True
    return False


def main():
    parser = argparse.ArgumentParser(description='Probe a NeoX rotor payload under Python 2.7')
    parser.add_argument('input')
    parser.add_argument('--out', required=True, help='directory for stage dumps')
    keys = parser.add_mutually_exclusive_group(required=True)
    keys.add_argument('--key-file', help='exact binary key bytes, no added newline')
    keys.add_argument('--onmyoji-key', action='store_true', help='try unnpk sample key')
    parser.add_argument('--rotors', type=int, default=6)
    parser.add_argument('--offset', type=int, default=0, help='skip only a confirmed wrapper')
    args = parser.parse_args()
    if sys.version_info[:2] != (2, 7):
        parser.error('use Python 2.7 for marshal code objects')
    if args.rotors < 1:
        parser.error('--rotors must be positive')
    import rotor
    if args.key_file:
        with open(args.key_file, 'rb') as stream:
            key = stream.read()
    else:
        key = onmyoji_key()
    if not key or '\x00' in key:
        parser.error('supply a nonempty key without NUL bytes; stock rotor uses a C string')
    with open(args.input, 'rb') as stream:
        data = stream.read()
    if not 0 <= args.offset < len(data):
        parser.error('--offset must point inside the input')
    if not os.path.isdir(args.out):
        os.makedirs(args.out)
    decrypted = rotor.newrotor(key, args.rotors).decrypt(data[args.offset:])
    stages = [('rotor', decrypted)]
    try:
        expanded = zlib.decompress(decrypted)
    except zlib.error as error:
        print('zlib failed: %s' % error)
    else:
        stages.extend([('rotor-zlib', expanded),
                       ('rotor-zlib-onmyoji', undo_onmyoji(expanded))])
    found = False
    for label, candidate in stages:
        base = os.path.join(args.out, label)
        save(base + '.bin', candidate)
        print('%s: %d bytes, head=%s' %
              (label, len(candidate), binascii.hexlify(candidate[:24])))
        found = identify(candidate, base) or found
    if not found:
        print('No recognized Python payload. Check key, rotor implementation, state, and pipeline.')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
