"""Offline decoder checks; recovered code is only parsed, never executed."""

import ast
import io
import tempfile
import struct
import tokenize
import zlib
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import unittest

from msw_marshal27 import CodeRecord, Marshal27
from msw_normalize import encode, instructions, normalize, normalize_code, OPCODE_MAP
from msw_script_decoder import (decode_payload, rotor_key, undo_expk, validate_source,
                                process, analyze_native, UnicodeLiteral, decompile_payload, expand_zlib)
from msw_rotor import Rotor

ROOT = Path(__file__).resolve().parents[1]


def record(code, consts=(None, 7), names=(), lnotab=b''):
    return CodeRecord(dict(co_code=code, co_consts=consts, co_names=names, co_nlocals=1,
                           co_varnames=(b'self',), co_freevars=(), co_cellvars=(),
                           co_lnotab=lnotab, co_name=b'test'))


class DecoderTests(unittest.TestCase):
    def test_real_cipher_headers(self):
        self.assertEqual(undo_expk(bytes.fromhex('aa5b')), bytes.fromhex('1d04'))
        self.assertEqual(Rotor(rotor_key()).decrypt(bytes.fromhex('1d04')), bytes.fromhex('78da'))

    def test_complete_zlib_zero_padding_is_reported(self):
        data = zlib.compress(b'payload')
        self.assertEqual(expand_zlib(data), (b'payload', 0))
        self.assertEqual(expand_zlib(data + b'\x00'), (b'payload', 1))
        for invalid in (data[:-1], data + b'\x01', data + data):
            with self.assertRaises(ValueError): expand_zlib(invalid)

    def test_real_revival_zero_padding_recovery(self):
        path = ROOT / 'revival-extracted/extracted/blobs/c58a65d3.bin'
        with tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder') as directory:
            row = process(path, Path(directory), 'auto', Rotor(rotor_key()), False)
            self.assertTrue(row['success'], row.get('error'))
            self.assertEqual(row['stages']['validate'], 'pass')
            self.assertEqual(row['zlib_zero_padding_bytes'], 1)
            self.assertTrue(row['warnings'])

    def test_rotor_reset_and_carry(self):
        cipher = Rotor(rotor_key())
        data = bytes(range(256)) * 9
        encrypted = cipher.encrypt(data)
        self.assertEqual(cipher.decrypt(encrypted), data)
        self.assertEqual(cipher.encrypt(data), encrypted)

    def test_preserve_nonjump_argument_bytes(self):
        old = encode(107, 0x1234) + encode(143, 0) + b'\x06'
        normalized, _, _ = normalize_code(record(old))
        self.assertEqual(normalized['co_code'], encode(131, 0x1234) + encode(100, 0) + b'\x53')

    def test_super_expansion_jumps_and_lines(self):
        old = encode(146, 9) + encode(148, 1) + encode(136, 0) + encode(143, 0) + b'\x06'
        normalized, histogram, offsets = normalize_code(record(old, lnotab=b'\x09\x01'))
        self.assertEqual(histogram[148], 1)
        self.assertEqual(offsets[9], 12)
        self.assertEqual(normalized['co_lnotab'], b'\x0c\x01')
        self.assertEqual(normalized['co_code'], encode(114, 12) + encode(124, 0) +
                         encode(100, 1) + encode(113, 0) + encode(100, 0) + b'\x53')

    def test_relative_jump_across_super(self):
        old = encode(111, 3) + encode(148, 1) + encode(143, 0) + b'\x06'
        normalized, _, _ = normalize_code(record(old))
        self.assertEqual(next(instructions(normalized['co_code'])).arg, 6)

    def test_relocation_grows_extended_arg(self):
        old = encode(136, 65535) + encode(148, 1) + b'\x04' * 65529 + encode(143, 0) + b'\x06'
        normalized, _, offsets = normalize_code(record(old))
        jump = next(instructions(normalized['co_code']))
        self.assertEqual(jump.prefixes, 1)
        self.assertEqual(jump.arg, offsets[65535])
        self.assertGreater(jump.arg, 65535)

    def test_original_extended_arg_kept(self):
        old = encode(107, 2, 1) + encode(143, 0) + b'\x06'
        normalized, _, _ = normalize_code(record(old))
        self.assertEqual(normalized['co_code'][:6], encode(131, 2, 1))

    def test_fail_closed_unknown_and_truncated(self):
        for code in (b'\x02', b'\x8f\x00', encode(145, 1)):
            with self.assertRaises(ValueError): normalize_code(record(code))

    def test_lnotab_continuation_inside_argument(self):
        old = encode(148, 1) + b'\x04' + encode(107, 0) * 84 + encode(143, 0) + b'\x06'
        table = bytes((255, 0, 1, 1))
        normalized, _, offsets = normalize_code(record(old, lnotab=table))
        self.assertNotIn(255, offsets)
        self.assertEqual(offsets[256], 259)
        self.assertEqual(normalized['co_lnotab'], bytes((255, 0, 4, 1)))

    def test_lnotab_continuation_unchanged_without_expansion(self):
        old = b'\x04' + encode(107, 0) * 85 + encode(143, 0) + b'\x06'
        table = bytes((255, 0, 1, 1))
        normalized, _, _ = normalize_code(record(old, lnotab=table))
        self.assertEqual(normalized['co_lnotab'], table)

    def test_real_lnotab_changes_still_require_boundary(self):
        for table in (bytes((2, 1)), bytes((255, 0))):
            with self.assertRaises(ValueError):
                normalize_code(record(encode(148, 1) + encode(143, 0) + b'\x06', lnotab=table))

    def test_unicode_literals_keep_every_character(self):
        for value in ('\x00\x01\n\r\t\'"\\', '\x00\x01Arabic \u0627 Thai \u0e01 \U0001f600', ''):
            encoded = repr(UnicodeLiteral(value.encode('utf8')))
            self.assertTrue(encoded.startswith('u'))
            self.assertEqual(ast.literal_eval(encoded), value)
            validate_source('value = ' + encoded + '\n', ROOT / 'dump/script-decoder/test-grammar-cache')

    def test_python27_unicode_surrogates_are_preserved(self):
        for value in ('\ud83d', '\ude00', '\ud83d\ude00', '\x00\ud83c\uffff'):
            raw = value.encode('utf8', 'surrogatepass')
            reader = Marshal27(b'u' + struct.pack('<i', len(raw)) + raw)
            self.assertEqual(reader.read(), value)
            self.assertEqual(ast.literal_eval(repr(UnicodeLiteral(raw))), value)

    def test_malformed_unicode_is_still_rejected(self):
        for raw in (b'\xff', b'\xed\xa0', b'\xc0\x80'):
            with self.assertRaises(UnicodeDecodeError):
                Marshal27(b'u' + struct.pack('<i', len(raw)) + raw).read()

    def test_real_surrogate_constant_recovery(self):
        path = ROOT / 'tools/denpk2/extracted-original-backup/blobs/fb079db3.bin'
        reader = Marshal27(decode_payload(path.read_bytes()))
        reader.load()
        expected = next(value for code in reader.codes for value in code.co_consts
                        if isinstance(value, str) and '\ud83d' in value)
        normalized, _, _ = normalize(reader)
        restored = Marshal27(normalized)
        restored.load()
        self.assertTrue(any(expected in code.co_consts for code in restored.codes))
        source, _ = decompile_payload(normalized, ROOT / 'dump/script-decoder/test-grammar-cache')
        validate_source(source, ROOT / 'dump/script-decoder/test-grammar-cache')
        literals = [ast.literal_eval(token.string) for token in tokenize.generate_tokens(io.StringIO(source).readline)
                    if token.type == tokenize.STRING]
        self.assertIn(expected, literals)

    def test_recovered_codec_unicode_table(self):
        path = ROOT / 'tools/denpk2/extracted-original-backup/blobs/54eac341.bin'
        reader = Marshal27(decode_payload(path.read_bytes()))
        module = reader.load()
        normalized, _, _ = normalize(reader)
        source, _ = decompile_payload(normalized, ROOT / 'dump/script-decoder/test-grammar-cache')
        validate_source(source, ROOT / 'dump/script-decoder/test-grammar-cache')
        tree = ast.parse(source)
        table = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == 'decoding_table' for target in node.targets))
        self.assertEqual(len(table), 256)
        self.assertIn(table, module.co_consts)
        self.assertEqual(table[:2], '\x00\x01')

    def test_grammar_failure_is_independent_of_decompiler(self):
        path = ROOT / 'tools/denpk2/extracted-original-backup/blobs/95aebfc2.bin'
        with tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder') as directory:
            with patch('msw_script_decoder.decompile_payload', return_value=('value =\n', '')):
                row = process(path, Path(directory), 'auto', Rotor(rotor_key()), False)
            self.assertEqual(row['stages']['decompile'], 'pass')
            self.assertEqual(row['stages']['grammar'], 'fail')
            self.assertTrue(row['success'])
            self.assertFalse(row['fully_recovered'])
            self.assertFalse(list(Path(directory).rglob('*.py')))

    def test_native_analysis_collects_all_unknown_opcodes(self):
        code = record(bytes((2, 15, 4)))
        code.fields['co_flags'] = 0
        result = analyze_native(SimpleNamespace(codes=[code]), code)
        self.assertEqual([item['opcode'] for item in result['unmapped_opcodes']], [2, 15])
        self.assertEqual(result['opcodes'], {'2': 1, '4': 1, '15': 1})

    def test_mapping_corrections(self):
        self.assertEqual(OPCODE_MAP[121], 120)
        self.assertEqual(OPCODE_MAP[131], 121)
        self.assertEqual(OPCODE_MAP[95], 135)
        self.assertEqual(OPCODE_MAP[98], 136)
        self.assertEqual(OPCODE_MAP[104], 143)
        self.assertEqual(OPCODE_MAP[105], 111)
        self.assertEqual(OPCODE_MAP[119], 112)

    def test_source_parser_rejects_broken_source(self):
        cache = ROOT / 'dump/script-decoder/test-grammar-cache'
        for source in ('def broken\n', 'x =\n', 'return\n'):
            with self.assertRaises(Exception): validate_source(source, cache)
        validate_source('def example(x):\n    print x\n    return x\n', cache)

    def test_future_print_uses_function_grammar(self):
        cache = ROOT / 'dump/script-decoder/test-grammar-cache'
        validate_source('"docstring"\nfrom __future__ import (print_function,)\n'
                        'print("value", file=stream)\n', cache)
        with self.assertRaises(Exception):
            validate_source('from __future__ import print_function\nprint value\n', cache)

    def test_future_unicode_literals_keep_unicode_type(self):
        path = ROOT / 'tools/denpk2/extracted-original-backup/blobs/a7280769.bin'
        reader = Marshal27(decode_payload(path.read_bytes()))
        reader.load()
        normalized, _, _ = normalize(reader)
        source, _ = decompile_payload(normalized, ROOT / 'dump/script-decoder/test-grammar-cache')
        validate_source(source, ROOT / 'dump/script-decoder/test-grammar-cache')
        literal = source.split('__all__ =', 1)[1].split('\n\n', 1)[0].strip()
        self.assertEqual(ast.literal_eval(literal), ['parse', 'parserinfo'])
        self.assertIn("u'parse'", literal)

    def test_nxs_after_native_read_has_no_second_expk_layer(self):
        path = ROOT / 'tools/denpk2/extracted-original-backup/blobs/95aebfc2.bin'
        original = path.read_bytes()
        self.assertEqual(decode_payload(original), decode_payload(undo_expk(original), stage='nxs'))

    def test_normalized_pyc_header(self):
        from xdis.load import load_module
        path = ROOT / 'dump/script-decoder/validated35/bed23248/normalized.pyc'
        version, _, magic, code, *_ = load_module(str(path))
        self.assertEqual(version[:2], (2, 7))
        self.assertEqual(magic, 62211)
        self.assertEqual(code.co_name, '<module>')

    def test_normalized_pyc_saved_without_intermediates(self):
        from xdis.load import load_module
        path = ROOT / 'tools/denpk2/extracted-original-backup/blobs/95aebfc2.bin'
        with tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder') as directory:
            row = process(path, Path(directory), 'auto', Rotor(rotor_key()), False)
            self.assertTrue(row['fully_recovered'])
            version, _, _, code, *_ = load_module(row['pyc'])
            self.assertEqual(version[:2], (2, 7))
            self.assertEqual(code.co_name, '<module>')
            self.assertFalse(list(Path(directory).rglob('*.marshal')))

    def test_bootstrap_matches_existing_recovery(self):
        import zlib
        path = ROOT / 'tools/denpk2/extracted-original-backup/blobs/f416002a.bin'
        payload = zlib.decompress(undo_expk(path.read_bytes()))
        self.assertEqual(payload, (ROOT / 'dump/redirect/redirect.marshal').read_bytes())
        with tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder') as directory:
            row = process(path, Path(directory), 'auto', Rotor(rotor_key()), False)
            self.assertTrue(row['fully_recovered'], row.get('error'))
            self.assertEqual(row['filename'], 'redirect.py')
            self.assertEqual(row['stages']['rotor'], 'not_needed')
            self.assertEqual(row['stages']['reverse_xor'], 'not_needed')

    def test_recursive_marshal_preservation(self):
        path = ROOT / 'tools/denpk2/extracted-original-backup/blobs/bed23248.bin'
        payload = decode_payload(path.read_bytes())
        reader = Marshal27(payload)
        original = reader.load()
        normalized, counts, _ = normalize(reader)
        check = Marshal27(normalized)
        restored = check.load()
        self.assertEqual(original.co_filename, restored.co_filename)
        self.assertEqual(len(reader.codes), len(check.codes))
        self.assertGreater(counts[148], 0)
        for before, after in zip(reader.codes, check.codes):
            for name in ('co_argcount', 'co_nlocals', 'co_stacksize', 'co_flags', 'co_names',
                         'co_varnames', 'co_freevars', 'co_cellvars', 'co_filename', 'co_name'):
                self.assertEqual(before.fields[name], after.fields[name])
            for before_const, after_const in zip(before.co_consts, after.co_consts):
                if not isinstance(before_const, CodeRecord): self.assertEqual(before_const, after_const)
        from xdis.unmarshal import load_code
        stream = io.BytesIO(normalized)
        load_code(stream, 62211, code_objects={})
        self.assertEqual(stream.tell(), len(normalized))


if __name__ == '__main__':
    unittest.main()
