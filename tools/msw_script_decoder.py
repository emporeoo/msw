#!/usr/bin/env python3
"""Recover MSW Python 2.7 scripts as data. Never import or execute recovered code."""

import argparse
from collections import Counter
from contextlib import nullcontext, redirect_stdout, redirect_stderr
import hashlib
import io
import json
from pathlib import Path, PureWindowsPath
import sys
import zlib

from msw_marshal27 import Marshal27
from msw_normalize import normalize, instructions, validate_code
from msw_rotor import Rotor
from xdis.cross_types import UnicodeForPython3

EXPK_STATE = bytes.fromhex('516ea756a69078580289b06c05e8d3b8204481163fa84c5747d79b1f3cba1c23a40a61bf7929f05c28d8346252b9707be0be00ad971e6b7230104ab29e8f0babdb63033249c70ef198e1216faecfaa5f255d1b5efa7c37e9b753f8b408138766ca9a24cd047574851514c46a1aa2ea8a4bec9612c0edf6557e11a1c98365ebe6cc867fd118bd9c9f06c6504888dd176d3be294712e64313559b5993efbf2605477768cde40feb3e339eeffb1d5c2a327bcf433d9a0a9bb734f67fc45ace72a070d7a95092ff3d622a5d02b0f0cc37daf5befe5da423adfb6dc4326d28e9138c8694dcb8d80415ae48b1d19f7fd92ce4e01d4c5f94636842cf593683dc12d9d82')
PY27_HEADER = bytes.fromhex('03f30d0a00000000')


def rotor_key():
    dn = b'j2h56ogodh3se'
    dt = b'=dziaq.'
    df = b'|os=5v7!"-234'
    return dn * 4 + (dt + dn + df) * 5 + b'!#' + dt * 7 + df * 2 + b"*&'"


def undo_expk(data):
    # Native EXPK reader FUN_0100176c starts PRGA from this fixed permutation.
    state = list(EXPK_STATE)
    output = bytearray(len(data))
    j = 0
    for offset, value in enumerate(data):
        i = (offset + 1) & 255
        j = (j + state[i]) & 255
        state[i], state[j] = state[j], state[i]
        output[offset] = value ^ state[(state[i] + state[j]) & 255]
    return bytes(output)


def undo_reverse_xor(data):
    return (bytes(value ^ 0x9A for value in data[:128]) + data[128:])[::-1]


def expand_zlib(data):
    stream = zlib.decompressobj()
    expanded = stream.decompress(data) + stream.flush()
    if not stream.eof or stream.unconsumed_tail:
        raise ValueError('incomplete zlib stream')
    if any(stream.unused_data):
        raise ValueError('nonzero trailing data after zlib stream')
    return expanded, len(stream.unused_data)


def decode_payload(data, stage='auto', rotor=None):
    if stage == 'expk' or (stage == 'auto' and data.startswith(bytes.fromhex('aa5b'))):
        data = undo_expk(data)
    decrypted = (rotor or Rotor(rotor_key())).decrypt(data)
    expanded, _ = expand_zlib(decrypted)
    return undo_reverse_xor(expanded)


def disassembly(data):
    from xdis.unmarshal import load_code
    from xdis.opcodes import opcode_27 as op27
    code = load_code(io.BytesIO(data), 62211, code_objects={})
    output = []
    def walk(co, depth=0):
        output.append('  ' * depth + '%s (%s:%d)' % (co.co_name, co.co_filename, co.co_firstlineno))
        for item in instructions(co.co_code):
            value = '' if item.arg is None else str(item.arg)
            if item.opcode in op27.hasconst: value += ' ' + repr(co.co_consts[item.arg])
            elif item.opcode in op27.hasname: value += ' ' + repr(co.co_names[item.arg])
            elif item.opcode in op27.haslocal: value += ' ' + repr(co.co_varnames[item.arg])
            output.append('  ' * depth + '%6d %-24s %s' % (item.start, op27.opname[item.opcode], value))
        for child in co.co_consts:
            if hasattr(child, 'co_code'): walk(child, depth + 1)
    walk(code)
    return '\n'.join(output) + '\n'


class DecompilationError(ValueError):
    def __init__(self, error, log):
        super().__init__("%s: %s" % (type(error).__name__, error))
        self.log = log


class UnicodeLiteral(UnicodeForPython3):
    def __repr__(self):
        # xdis 6.1.7's repr loses characters and emits unescaped control bytes.
        return 'u' + ascii(self.value.decode('utf8', 'surrogatepass'))


def prepare_decompiler_constants(code):
    def convert(value):
        if isinstance(value, UnicodeForPython3): return UnicodeLiteral(value.value)
        if hasattr(value, 'co_consts'):
            prepare_decompiler_constants(value)
            return value
        if isinstance(value, tuple): return tuple(convert(item) for item in value)
        if isinstance(value, frozenset): return frozenset(convert(item) for item in value)
        return value
    code.co_consts = tuple(convert(value) for value in code.co_consts)


def decompile_payload(data, cache_dir):
    try:
        result = _decompile_payload(data, cache_dir, adapted=False)
    except DecompilationError:
        pass
    else:
        try:
            validate_source(result[0], cache_dir)
        except Exception:
            pass
        else:
            return result
    return _decompile_payload(data, cache_dir, adapted=True)


def _decompile_payload(data, cache_dir, adapted):
    from msw_decompiler import adaptations, folded_constants
    from xdis.unmarshal import load_code
    from uncompyle6.main import decompile
    from uncompyle6.semantics.pysource import SourceWalker
    from unittest.mock import patch
    stream = io.BytesIO(data)
    code = load_code(stream, 62211, code_objects={})
    if stream.tell() != len(data): raise ValueError('xdis did not consume complete normalized marshal')
    prepare_decompiler_constants(code)
    source, log = io.StringIO(), io.StringIO()
    original_load_const = SourceWalker.n_LOAD_CONST
    def load_const(walker, node):
        # UnicodeForPython3 subclasses str, confusing the future-literals handler.
        if isinstance(node.pattr, UnicodeLiteral):
            walker.write(repr(node.pattr))
            walker.prune()
        else:
            original_load_const(walker, node)
    try:
        with (adaptations() if adapted else nullcontext()), folded_constants(), patch.object(SourceWalker, 'n_LOAD_CONST', load_const), redirect_stdout(log), redirect_stderr(log):
            decompile(code, bytecode_version=(2, 7), out=source, magic_int=62211, code_objects={})
    except Exception as error:
        raise DecompilationError(error, log.getvalue() + source.getvalue()) from error
    result = source.getvalue()
    # uncompyle6 emits the module's implicit RETURN_VALUE as a top-level return.
    tail = list(instructions(code.co_code))[-2:]
    if code.co_name == '<module>' and len(tail) == 2 and tail[0].opcode == 100 and tail[1].opcode == 83:
        if code.co_consts[tail[0].arg] is None:
            lines = result.splitlines(keepends=True)
            for index in range(len(lines) - 1, -1, -1):
                if lines[index].strip() and not lines[index].lstrip().startswith('#'):
                    if lines[index] == 'return\n': del lines[index]
                    break
            result = ''.join(lines)
    return result, log.getvalue()


def validate_source(source, cache_dir):
    import fissix
    fissix.CACHE_DIR = cache_dir
    from fissix import pygram, pytree
    from fissix.pgen2 import driver
    from fissix.refactor import _detect_future_features
    grammar = (pygram.python_grammar_no_print_statement if
               'print_function' in _detect_future_features(source) else pygram.python_grammar)
    tree = driver.Driver(grammar, convert=pytree.convert).parse_string(source + '\n')
    def walk(node, in_function=False):
        if node.type == pygram.python_symbols.classdef:
            in_function = False
        elif node.type in (pygram.python_symbols.funcdef, pygram.python_symbols.lambdef):
            in_function = True
        if (node.type in (pygram.python_symbols.return_stmt, pygram.python_symbols.yield_expr) or
                getattr(node, 'value', None) in ('return', 'yield')) and not in_function:
            raise ValueError('return/yield outside function in decompiled source')
        for child in getattr(node, 'children', ()):
            walk(child, in_function)
    walk(tree)


def select_samples(directory, count):
    candidates = []
    for path in sorted(directory.glob('*.bin')):
        with path.open('rb') as stream: header = stream.read(2)
        if header == bytes.fromhex('aa5b'): candidates.append(path)
    if len(candidates) < count: raise ValueError('fewer AA 5B blobs than requested samples')
    candidates.sort(key=lambda p: (p.stat().st_size, p.name))
    selected = [directory / (name + '.bin') for name in ('95aebfc2', 'ba668dfa', '00d130b5')
                if directory / (name + '.bin') in candidates][:count]
    remaining = count - len(selected)
    for i in range(remaining):
        index = round(i * (len(candidates) - 1) / max(1, remaining - 1))
        path = candidates[index]
        while path in selected:
            index = (index + 1) % len(candidates)
            path = candidates[index]
        selected.append(path)
    return selected


def analyze_native(reader, module):
    counts = Counter()
    unknown = []
    from msw_normalize import OPCODE_MAP, SUPER
    for code in reader.codes:
        for item in instructions(code.co_code):
            counts[item.opcode] += 1
            counts[145] += item.prefixes
            if item.opcode not in OPCODE_MAP and item.opcode not in SUPER:
                unknown.append({'opcode': item.opcode, 'offset': item.start,
                                'code': code.co_name.decode('utf8', 'replace')})
    if not counts[145]: counts.pop(145, None)
    def depth(code):
        from msw_marshal27 import CodeRecord
        children = [value for value in code.co_consts if isinstance(value, CodeRecord)]
        return 1 + max((depth(child) for child in children), default=0)
    features = {'nested_depth': depth(module), 'code_objects': len(reader.codes),
                'generators': sum(bool(code.co_flags & 0x20) for code in reader.codes),
                'closure_code_objects': sum(bool(code.co_freevars or code.co_cellvars) for code in reader.codes),
                'loops': counts[121], 'exceptions': counts[131], 'finally': counts[147],
                'with': counts[104], 'classes': counts[58], 'imports': counts[141],
                'max_code_bytes': max(len(code.co_code) for code in reader.codes)}
    return {'opcodes': {str(k): v for k, v in sorted(counts.items()) if v},
            'unmapped_opcodes': unknown, 'features': features, 'superinstructions': counts[148]}


def process(path, output, stage, rotor, keep):
    stages = {name: 'not_run' for name in ('input', 'expk', 'rotor', 'zlib', 'reverse_xor',
                                          'marshal', 'normalize', 'validate', 'decompile', 'grammar')}
    from msw_batch import fingerprint
    row = {'input': str(path.resolve()), 'input_stage': stage, 'decoder_fingerprint': fingerprint(),
           'stages': stages, 'success': False,
           'fully_recovered': False, 'source_validated': False}
    current = 'input'
    destination = None
    folder = output / path.stem
    (folder / 'normalized.pyc').unlink(missing_ok=True)
    try:
        data = path.read_bytes()
        row.update(size=len(data), sha256=hashlib.sha256(data).hexdigest(), input_head=data[:16].hex())
        stages['input'] = 'pass'
        bootstrap = stage == 'auto' and data[:2] == bytes.fromhex('cfc3')
        use_expk = stage == 'expk' or (stage == 'auto' and data[:2] in
                                                     (bytes.fromhex('aa5b'), bytes.fromhex('cfc3')))
        current = 'expk'
        encrypted = undo_expk(data) if use_expk else data
        stages['expk'] = 'pass' if use_expk else 'not_needed'
        row['rotor_input_head'] = encrypted[:16].hex()
        current = 'rotor'
        decrypted = encrypted if bootstrap else rotor.decrypt(encrypted)
        row['rotor_output_head'] = decrypted[:16].hex()
        stages['rotor'] = 'not_needed' if bootstrap else 'pass'
        current = 'zlib'
        expanded, padding = expand_zlib(decrypted)
        row['zlib_zero_padding_bytes'] = padding
        if padding:
            row['warnings'] = ['ignored %d zero padding byte(s) after complete zlib stream' % padding]
        stages['zlib'] = 'pass'
        current = 'reverse_xor'
        payload = expanded if bootstrap else undo_reverse_xor(expanded)
        row['marshal_size'] = len(payload)
        stages['reverse_xor'] = 'not_needed' if bootstrap else 'pass'
        row['payload_kind'] = 'bootstrap' if bootstrap else 'normal_script'
        current = 'marshal'
        reader = Marshal27(payload)
        module = reader.load()
        from xdis.unmarshal import load_code
        check = io.BytesIO(payload)
        load_code(check, 62211, code_objects={})
        if check.tell() != len(payload): raise ValueError('xdis marshal consumed a different length')
        row.update(filename=module.co_filename.decode('utf8', 'replace'), code_objects=len(reader.codes))
        stages['marshal'] = 'pass'
        folder.mkdir(parents=True, exist_ok=True)
        name = PureWindowsPath(row['filename']).name
        if not name.endswith('.py'): name += '.py'
        destination = folder / name
        if keep: (folder / 'decrypted.marshal').write_bytes(payload)
        current = 'normalize'
        row.update(analyze_native(reader, module))
        normalized, _, details = normalize(reader)
        row['code_sizes'] = [{k: v for k, v in detail.items() if k != 'offsets'} for detail in details]
        stages['normalize'] = 'pass'
        current = 'validate'
        normalized_reader = Marshal27(normalized)
        normalized_reader.load()
        row['instructions'] = sum(validate_code(code.co_code, code) for code in normalized_reader.codes)
        stages['validate'] = 'pass'
        row['success'] = True
        bytecode = folder / 'normalized.pyc'
        bytecode.write_bytes(PY27_HEADER + normalized)
        row.update(pyc=str(bytecode.resolve()),
                   pyc_sha256=hashlib.sha256(bytecode.read_bytes()).hexdigest())
        if keep:
            (folder / 'normalized.marshal').write_bytes(normalized)
        current = 'decompile'
        (folder / 'result.json').write_text(json.dumps(row, indent=2), encoding='utf8')
        try:
            source, log = decompile_payload(normalized, output / '.grammar-cache')
            stages['decompile'] = 'pass'
            current = 'grammar'
            validate_source(source, output / '.grammar-cache')
            stages['grammar'] = 'pass'
        except Exception as error:
            stages[current] = 'fail'
            row['failure_stage'] = current
            row['error_type'] = type(error).__name__
            row['error'] = str(error)
            if isinstance(error, DecompilationError):
                (folder / 'decompile-error.log').write_text(error.log, encoding='utf8')
            (folder / 'normalized.dis.txt').write_text(disassembly(normalized), encoding='utf8')
        else:
            destination.write_text(source, encoding='utf8')
            row.update(source=str(destination.resolve()), source_validated=True, fully_recovered=True,
                       source_sha256=hashlib.sha256(destination.read_bytes()).hexdigest())
            if log: (folder / 'decompile.log').write_text(log, encoding='utf8')
    except Exception as error:
        stages[current] = 'fail'
        row.update(failure_stage=current, error_type=type(error).__name__, error=str(error))
    if destination and not row['fully_recovered']:
        destination.unlink(missing_ok=True)
    folder.mkdir(parents=True, exist_ok=True)
    from msw_batch import write_json
    write_json(folder / 'result.json', row)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', nargs='*', type=Path)
    parser.add_argument('--manifest', type=Path, help='JSON array of explicit input paths')
    parser.add_argument('--sample-dir', type=Path)
    parser.add_argument('--sample-count', type=int, default=35)
    parser.add_argument('--batch', action='store_true', help='explicit unlimited mode with isolated workers and resume')
    parser.add_argument('--batch-dir', type=Path, help='scan normal AA 5B scripts; requires --batch')
    parser.add_argument('--resume', action='store_true', help='skip verified successful outputs in a controlled run')
    parser.add_argument('--timeout', type=float, default=120, help='seconds per isolated batch worker')
    parser.add_argument('--input-stage', choices=('auto', 'expk', 'nxs'), default='auto',
                        help='auto recognizes raw denpk2 AA 5B; nxs means bytes after native archive reading')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--keep-intermediates', action='store_true')
    args = parser.parse_args()
    if sum(bool(value) for value in (args.inputs, args.manifest, args.sample_dir, args.batch_dir)) != 1:
        parser.error('choose inputs, --manifest, --sample-dir, or --batch-dir')
    if args.batch_dir and not args.batch: parser.error('--batch-dir requires --batch')
    if not 1 <= args.sample_count <= 300: parser.error('sample-count must be between 1 and 300')
    if args.timeout <= 0: parser.error('timeout must be positive')
    exclusions = []
    if args.sample_dir:
        paths = select_samples(args.sample_dir, args.sample_count)
    elif args.manifest:
        values = json.loads(args.manifest.read_text(encoding='utf8'))
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            parser.error('manifest must be a JSON array of path strings')
        paths = [Path(value) for value in values]
    elif args.batch_dir:
        paths = []
        for path in sorted(args.batch_dir.iterdir()):
            if not path.is_file() or path.suffix.lower() not in ('.bin', '.nxs'): continue
            try:
                with path.open('rb') as stream: header = stream.read(2)
            except OSError:
                paths.append(path)
                continue
            if args.input_stage == 'nxs' or header in (bytes.fromhex('aa5b'), bytes.fromhex('cfc3')):
                paths.append(path)
            else:
                exclusions.append({'input': str(path.resolve()), 'reason': 'not an AA 5B normal script'})
    else:
        paths = args.inputs
    if not paths: parser.error('no normal script inputs selected')
    if len(paths) > 300 and not args.batch: parser.error('more than 300 inputs requires explicit --batch')
    from msw_batch import run_jobs, validate_paths, write_json
    try:
        output = validate_paths(paths, args.out)
    except ValueError as error:
        parser.error(str(error))
    if args.batch_dir:
        output.mkdir(parents=True, exist_ok=True)
        write_json(output / 'scan-exclusions.json', exclusions)
    rows = run_jobs(paths, output, args.input_stage, args.keep_intermediates,
                    resume=args.resume or args.batch, isolated=args.batch, timeout=args.timeout)
    return 0 if all(row.get('fully_recovered') for row in rows) else 1


if __name__ == '__main__':
    sys.exit(main())
