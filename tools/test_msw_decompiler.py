"""Static source and control-flow regressions. No recovered code is executed."""

import ast
import hashlib
import io
from pathlib import Path
import struct
import tempfile
import unittest

from xdis.codetype import Code2
from xdis.opcodes import opcode_27 as opc
from xdis.unmarshal import load_code

from msw_decompiler import adaptations, independent_suffix
from msw_normalize import encode, instructions
from msw_script_decoder import decompile_payload, validate_source, DecompilationError

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'dump/script-decoder/test-grammar-cache'


def assemble(rows):
    offsets, cursor = {}, 0
    for row in rows:
        if len(row) == 1:
            offsets[row[0]] = cursor
        else:
            cursor += 3 if opc.opmap[row[0]] >= 90 else 1
    result = bytearray()
    for row in rows:
        if len(row) == 1:
            continue
        op, arg = opc.opmap[row[0]], row[1]
        if isinstance(arg, str):
            arg = offsets[arg] - (len(result) + 3) if op in opc.hasjrel else offsets[arg]
        result.extend(encode(op, arg))
    return bytes(result)


def fixture(rows, name='fixture', consts=(None, 0, 1, 2), names=('check', 'unreachable'), varnames=()):
    return Code2(len(varnames), len(varnames), 16, 3, assemble(rows), consts, names,
                 varnames, 'synthetic.py', name, 1, b'', (), ())


def marshal27(value):
    if isinstance(value, Code2):
        return (b'c' + struct.pack('<iiii', value.co_argcount, value.co_nlocals,
                                  value.co_stacksize, value.co_flags)
                + b''.join(marshal27(getattr(value, key)) for key in (
                    'co_code', 'co_consts', 'co_names', 'co_varnames', 'co_freevars',
                    'co_cellvars', 'co_filename', 'co_name'))
                + struct.pack('<i', value.co_firstlineno) + marshal27(value.co_lnotab))
    if value is None:
        return b'N'
    if isinstance(value, int):
        return b'i' + struct.pack('<i', value)
    if isinstance(value, tuple):
        return b'(' + struct.pack('<i', len(value)) + b''.join(marshal27(v) for v in value)
    if isinstance(value, str):
        value = value.encode('utf8')
    return b's' + struct.pack('<i', len(value)) + value


def source_for(code):
    module = fixture([('LOAD_CONST', 1), ('MAKE_FUNCTION', 0), ('STORE_NAME', 0),
                      ('LOAD_CONST', 0), ('RETURN_VALUE', None)], name='<module>',
                     consts=(None, code), names=('fixture',))
    source, _ = decompile_payload(marshal27(module), CACHE)
    validate_source(source, CACHE)
    return source


def recovered(archive, blob):
    data = (ROOT / 'recovered-client' / archive / 'pyc' / (blob + '.pyc')).read_bytes()
    return load_code(io.BytesIO(data[8:]), 62211, code_objects={})


def find(code, name):
    if code.co_name == name:
        return code
    for child in code.co_consts:
        if hasattr(child, 'co_code'):
            found = find(child, name)
            if found is not None:
                return found


class DecompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global CACHE
        cls.cache = tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder')
        CACHE = Path(cls.cache.name)

    @classmethod
    def tearDownClass(cls):
        cls.cache.cleanup()

    def test_recursive_lambda_conditional_keeps_both_tests(self):
        code = fixture([('LOAD_FAST', 0), ('LOAD_CONST', 1), ('COMPARE_OP', 2),
                        ('POP_JUMP_IF_FALSE', 'second'), ('LOAD_CONST', 1), ('RETURN_VALUE', None),
                        ('second',), ('LOAD_FAST', 0), ('LOAD_CONST', 2), ('COMPARE_OP', 2),
                        ('POP_JUMP_IF_FALSE', 'last'), ('LOAD_CONST', 2), ('RETURN_VALUE', None),
                        ('last',), ('LOAD_CONST', 3), ('RETURN_VALUE', None)],
                       name='<lambda>', varnames=('choice',))
        tree = ast.parse(source_for(code))
        node = next(n for n in ast.walk(tree) if isinstance(n, ast.Lambda)).body
        self.assertIsInstance(node, ast.IfExp)
        self.assertIsInstance(node.orelse, ast.IfExp)
        self.assertEqual((node.body.value, node.orelse.body.value, node.orelse.orelse.value), (0, 1, 2))

    def test_noop_conditional_still_tests_truth(self):
        code = fixture([('LOAD_GLOBAL', 0), ('CALL_FUNCTION', 0), ('POP_JUMP_IF_FALSE', 'next'),
                        ('next',), ('LOAD_CONST', 0), ('RETURN_VALUE', None)])
        tree = ast.parse(source_for(code))
        test = next(n for n in ast.walk(tree) if isinstance(n, ast.If))
        self.assertEqual(test.test.func.id, 'check')
        self.assertIsInstance(test.body[0], ast.Pass)

    def test_dead_forward_block_retains_expression_without_truth_test(self):
        code = fixture([('LOAD_GLOBAL', 0), ('CALL_FUNCTION', 0), ('JUMP_ABSOLUTE', 'end'),
                        ('LOAD_GLOBAL', 1), ('CALL_FUNCTION', 0), ('POP_TOP', None),
                        ('end',), ('LOAD_CONST', 0), ('RETURN_VALUE', None)])
        source = source_for(code)
        self.assertIn('_msw_retained_6 = check()', source)
        self.assertNotIn('unreachable()', source)
        self.assertFalse(any(isinstance(n, ast.If) for n in ast.walk(ast.parse(source))))
        self.assertTrue(independent_suffix(code, 16))

    def test_retained_value_cannot_be_consumed_by_suffix(self):
        code = fixture([('LOAD_GLOBAL', 0), ('CALL_FUNCTION', 0), ('JUMP_ABSOLUTE', 'end'),
                        ('LOAD_CONST', 0), ('POP_TOP', None), ('end',),
                        ('CALL_FUNCTION', 0), ('RETURN_VALUE', None)])
        self.assertFalse(independent_suffix(code, 13))

    def test_external_entry_prevents_dead_block_elision(self):
        code = fixture([('LOAD_GLOBAL', 0), ('POP_JUMP_IF_FALSE', 'inside'),
                        ('LOAD_GLOBAL', 0), ('CALL_FUNCTION', 0), ('JUMP_ABSOLUTE', 'end'),
                        ('inside',), ('LOAD_GLOBAL', 1), ('CALL_FUNCTION', 0), ('POP_TOP', None),
                        ('end',), ('LOAD_CONST', 0), ('RETURN_VALUE', None)])
        from uncompyle6.scanners.scanner27 import Scanner27
        with adaptations():
            tokens, _ = Scanner27().ingest(code)
        self.assertFalse(any(t.kind == 'MSW_RETAIN_SKIP' for t in tokens))
        self.assertTrue(any(t.pattr == 'unreachable' for t in tokens))

    def test_neutral_forward_jump_outside_conditional(self):
        code = fixture([('LOAD_GLOBAL', 0), ('CALL_FUNCTION', 0), ('POP_TOP', None),
                        ('JUMP_FORWARD', 'end'), ('end',), ('LOAD_CONST', 0), ('RETURN_VALUE', None)])
        source = source_for(code)
        self.assertIn('check()', source)
        self.assertFalse(any(isinstance(n, ast.If) for n in ast.walk(ast.parse(source))))

    def test_adapter_patches_are_scoped(self):
        from uncompyle6.scanners.scanner2 import Scanner2
        from uncompyle6.parsers.parse27 import Python27Parser
        from uncompyle6.semantics.pysource import SourceWalker
        before = (Scanner2.ingest, Python27Parser.reduce_is_invalid, SourceWalker.build_ast)
        with adaptations():
            self.assertIsNot(Scanner2.ingest, before[0])
        self.assertEqual((Scanner2.ingest, Python27Parser.reduce_is_invalid, SourceWalker.build_ast), before)
        self.assertFalse(hasattr(SourceWalker, 'n_msw_test_nop'))

    def check_real(self, archive, blob, expected):
        path = ROOT / 'recovered-client' / archive / 'pyc' / (blob + '.pyc')
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        source, _ = decompile_payload(path.read_bytes()[8:], CACHE)
        validate_source(source, CACHE)
        for text in expected:
            self.assertIn(text, source)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), before)
        return source

    def test_compound_lambda_return(self):
        source = self.check_real('original', '442c82b3', ["or 'off_time' not in", 'else False), ach_list)'])
        self.assertIn('lambda ach_id: True if ', source)

    def test_nested_closure_lambda_returns(self):
        self.check_real('original', '4d65c34d', [
            '(0 if hero == my_hero else (1 if hero in had_set else 2))',
            '(0 if occupation == my_occupation else (1 if occupation in had_set else 2))'])

    def test_optimized_loop_return_and_absolute_and_targets(self):
        self.check_real('original', '6ed787c7', [
            'while int(time.time()) - start_time < self.max_waitting_time and not top_rp.IsInit():',
            '            if not self.is_valid():\n                return\n', 'yield coroutine.sleep(120)'])

    def test_conditional_decorator_is_a_statement_branch(self):
        source = self.check_real('original', 'af050178', [
            "if not switches.IS_OBT_TEST else ''", '        if not item.btn_pray_or_buy.info:\n',
            '            @item.btn_pray_or_buy.unique_callback()'])
        self.assertNotIn('@item.btn_pray_or_buy.info or', source)
        self.assertIn('        item.l_level.setString(rankname)', source)

    def test_compound_generator_returns_and_loop_test(self):
        self.check_real('original', 'c12f52f7', [
            'def ChangeLight(target_intensity, duration):\n            if not self.scene or self.is_destroy:\n                return',
            'while self.light_up and cur_intensity < target_intensity or not self.light_up and cur_intensity > target_intensity:',
            '                yield 1\n                if not self.scene or self.is_destroy:\n                    return'])

    def test_revival_noncanonical_forward_control_flow(self):
        self.check_real('revival', 'c58a65d3', [
            "_msw_retained_867 = game3d.get_build_version().startswith('inner')",
            "if game3d.get_build_version().startswith('inner'):\n            pass\n",
            'match_ids = [id for id in match_ids if id > both.consts.EMatchId.TRIAL]'])

    def test_adjacent_short_circuit_call_is_not_rewritten(self):
        code = find(recovered('original', 'd2e42803'), 'compile')
        jump = next(i for i in instructions(code.co_code) if i.start == 129)
        self.assertEqual((opc.opname[jump.opcode], jump.arg, jump.end), ('JUMP_IF_TRUE_OR_POP', 132, 132))
        with self.assertRaises(DecompilationError):
            data = (ROOT / 'recovered-client/original/pyc/d2e42803.pyc').read_bytes()
            decompile_payload(data[8:], CACHE)


if __name__ == '__main__':
    unittest.main()
