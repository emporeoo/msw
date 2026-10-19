"""P4 regressions: Python 2 folded list/set constants render by value, not co_consts index.

Synthetic bytecode only, plus hash-gated recovered .pyc read as data. No recovered code is executed.
"""

import ast
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from contextlib import nullcontext
from unittest.mock import patch

from xdis.codetype import Code2
from xdis.unmarshal import load_code

import msw_decompiler
from msw_normalize import instructions
from msw_script_decoder import decompile_payload, validate_source
from test_msw_decompiler import assemble

ROOT = Path(__file__).resolve().parents[1]
UNICODE = u'\xe9中'
BYTES = b'q\'"\\\xff\x00\n'


def marshal27(value):
    """Python 2.7 marshal: str is unicode ('u'), bytes is a byte string ('s')."""
    if isinstance(value, Code2):
        def names(items):
            return b'(' + struct.pack('<i', len(items)) + b''.join(marshal27(n.encode()) for n in items)
        return (b'c' + struct.pack('<iiii', value.co_argcount, value.co_nlocals,
                                  value.co_stacksize, value.co_flags)
                + marshal27(value.co_code) + marshal27(value.co_consts)
                + b''.join(names(getattr(value, key)) for key in (
                    'co_names', 'co_varnames', 'co_freevars', 'co_cellvars'))
                + marshal27(value.co_filename.encode()) + marshal27(value.co_name.encode())
                + struct.pack('<i', value.co_firstlineno) + marshal27(value.co_lnotab))
    if value is None:
        return b'N'
    if isinstance(value, bool):
        return b'T' if value else b'F'
    if isinstance(value, int):
        return b'i' + struct.pack('<i', value)
    if isinstance(value, float):
        return b'g' + struct.pack('<d', value)
    if isinstance(value, tuple):
        return b'(' + struct.pack('<i', len(value)) + b''.join(marshal27(v) for v in value)
    if isinstance(value, str):
        value = value.encode('utf8')
        return b'u' + struct.pack('<i', len(value)) + value
    return b's' + struct.pack('<i', len(value)) + value


def code(rows, name, consts, names=(), varnames=(), argcount=0, flags=67):
    return Code2(argcount, len(varnames), 16, flags, assemble(rows), consts, names,
                 varnames, 'synthetic.py', name, 1, b'', (), ())


def loads(*indices, op='LOAD_CONST'):
    return [(op, i) for i in indices]


# inner(): return {'z', 4, -2, 0.5, 9}  (nested code object, folded set)
INNER = code(loads(1, 2, 3, 4, 5) + [('BUILD_SET', 5), ('RETURN_VALUE', None)],
             'inner', (None, 'z', 4, -2, 0.5, 9))

# f(a): b = [a, 3, g, 'k', 2.5, -1]; inner = <INNER>; return b  (function-local mixed list)
FUNCTION = code([('LOAD_FAST', 0), ('LOAD_CONST', 1), ('LOAD_GLOBAL', 0), ('LOAD_CONST', 2),
                 ('LOAD_CONST', 3), ('LOAD_CONST', 4), ('BUILD_LIST', 6), ('STORE_FAST', 1),
                 ('LOAD_CONST', 5), ('MAKE_FUNCTION', 0), ('STORE_FAST', 2),
                 ('LOAD_FAST', 1), ('RETURN_VALUE', None)],
                'f', (None, 3, 'k', 2.5, -1, INNER), names=('g',), varnames=('a', 'b', 'inner'),
                argcount=1)

MODULE_CONSTS = (None, 7, -3, 2.5, 'abc', UNICODE, BYTES, 10005, 10009, FUNCTION, 10)
MODULE_NAMES = ('A', 'B', 'C', 'D', 'E', 'T', 'M', 'x', 'y', 'f', 'W')
MODULE = code(
    loads(1, 2, 3, 4, 5, 6) + [('BUILD_LIST', 6), ('STORE_NAME', 0)]          # A: folded list
    + loads(3, 1, 4, 2, 7) + [('BUILD_SET', 5), ('STORE_NAME', 1)]            # B: folded set
    + [('LOAD_CONST', 1), ('LOAD_NAME', 7), ('LOAD_CONST', 4), ('LOAD_NAME', 8),
       ('LOAD_CONST', 2), ('BUILD_LIST', 5), ('STORE_NAME', 2)]               # C: mixed
    + loads(6, 5, 3, 2) + [('BUILD_LIST', 4), ('STORE_NAME', 3)]              # D: 4 control
    + loads(7, 8) + [('BUILD_LIST', 2), ('STORE_NAME', 4)]                    # E: [10005, 10009]
    + loads(1, 2, 3, 4, 7) + [('BUILD_TUPLE', 5), ('STORE_NAME', 5)]          # T: tuple control
    + [('BUILD_MAP', 1), ('LOAD_CONST', 1), ('LOAD_CONST', 4), ('STORE_MAP', None),
       ('STORE_NAME', 6)]                                                    # M: dict control
    + loads(9) + [('MAKE_FUNCTION', 0), ('STORE_NAME', 9)]                    # f
    + loads(10, 10, 10, 10, 10) + [('BUILD_LIST', 5), ('STORE_NAME', 10)]     # W: index == value
    + [('LOAD_CONST', 0), ('RETURN_VALUE', None)],
    '<module>', MODULE_CONSTS, names=MODULE_NAMES, flags=64)


def assignments(source):
    """name -> value node of every assignment in the decompiled (Python 2) text."""
    found = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            found[node.targets[0].id] = node.value
    return found


def item(node):
    return node.id if isinstance(node, ast.Name) else ast.literal_eval(node)


def segment(source, node):
    return ast.get_source_segment(source, node)


class FoldedConstantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache_dir = tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder')
        cls.cache = Path(cls.cache_dir.name)
        cls.source, _ = decompile_payload(marshal27(MODULE), cls.cache)
        validate_source(cls.source, cls.cache)
        cls.nodes = assignments(cls.source)

    @classmethod
    def tearDownClass(cls):
        cls.cache_dir.cleanup()

    def old(self, payload):
        """The unrepaired renderer: identical pipeline without the folded-constant adapter."""
        with patch.object(msw_decompiler, 'folded_constants', nullcontext):
            return decompile_payload(payload, self.cache)[0]

    def value(self, name):
        return ast.literal_eval(self.nodes[name])

    def test_folded_list_values_of_mixed_types(self):
        self.assertEqual(self.value('A'), [7, -3, 2.5, 'abc', UNICODE, BYTES])

    def test_folded_set(self):
        self.assertEqual(self.value('B'), {2.5, 7, 'abc', -3, 10005})

    def test_mixed_constants_and_names(self):
        node = self.nodes['C']
        self.assertEqual([isinstance(e, ast.Name) for e in node.elts], [False, True, False, True, False])
        self.assertEqual([item(e) for e in node.elts], [7, 'x', 'abc', 'y', -3])

    def test_function_local_and_nested_code(self):
        function = next(n for n in ast.walk(ast.parse(self.source)) if isinstance(n, ast.FunctionDef) and n.name == 'f')
        local = next(n.value for n in function.body if isinstance(n, ast.Assign))
        self.assertEqual([item(e) for e in local.elts],
                         ['a', 3, 'g', 'k', 2.5, -1])
        inner = next(n for n in ast.walk(function) if isinstance(n, ast.FunctionDef) and n.name == 'inner')
        self.assertEqual(ast.literal_eval(inner.body[0].value), {'z', 4, -2, 0.5, 9})

    def test_controls_unchanged(self):
        self.assertEqual(self.value('D'), [BYTES, UNICODE, 2.5, -3])
        self.assertEqual(self.value('E'), [10005, 10009])
        self.assertEqual(self.value('T'), (7, -3, 2.5, 'abc', 10005))
        self.assertEqual(self.value('M'), {'abc': 7})
        self.assertEqual(self.value('W'), [10] * 5)

    def test_folded_element_text_matches_unfolded_rendering(self):
        folded = [segment(self.source, e) for e in self.nodes['A'].elts]
        unfolded = [segment(self.source, e) for e in self.nodes['D'].elts]
        self.assertEqual(folded[5], unfolded[0])
        self.assertEqual(folded[4], unfolded[1])
        self.assertEqual(folded[4], "u'\\xe9\\u4e2d'")
        self.assertTrue(all(ord(c) < 128 for c in self.source))

    def test_old_renderer_prints_indices(self):
        nodes = assignments(self.old(marshal27(MODULE)))
        self.assertEqual(ast.literal_eval(nodes['A']), [1, 2, 3, 4, 5, 6])
        self.assertEqual(ast.literal_eval(nodes['B']), {3, 1, 4, 2, 7})
        self.assertEqual([item(e) for e in nodes['C'].elts],
                         [1, 'x', 4, 'y', 2])
        self.assertEqual(ast.literal_eval(nodes['D']), [BYTES, UNICODE, 2.5, -3])

    def test_only_folded_collections_change(self):
        old, new = self.old(marshal27(MODULE)), self.source
        old_nodes = assignments(old)
        for name in ('D', 'E', 'T', 'M', 'W'):
            self.assertEqual(segment(old, old_nodes[name]), segment(new, self.nodes[name]))

    def test_adapter_is_scoped_idempotent_and_version_gated(self):
        from uncompyle6.semantics.pysource import SourceWalker
        before = SourceWalker.n_const_list
        with msw_decompiler.folded_constants():
            with msw_decompiler.folded_constants():
                self.assertEqual(decompile_payload(marshal27(MODULE), self.cache)[0], self.source)
        self.assertIs(SourceWalker.n_const_list, before)
        with patch('importlib.metadata.version', return_value='3.9.4'):
            with self.assertRaises(RuntimeError):
                with msw_decompiler.folded_constants():
                    pass
        self.assertIs(SourceWalker.n_const_list, before)

    def test_adapted_fallback_path_is_also_repaired(self):
        from msw_script_decoder import _decompile_payload
        source, _ = _decompile_payload(marshal27(MODULE), self.cache, adapted=True)
        self.assertEqual(source, self.source)


def module_list(code, target):
    """Bytecode operands of the BUILD_LIST/BUILD_SET stored to a module name (data only)."""
    rows = list(instructions(code.co_code))
    store = next(i for i, ins in enumerate(rows) if ins.opcode == 90 and code.co_names[ins.arg] == target)
    count = rows[store - 1].arg
    assert rows[store - 1].opcode in (103, 104)
    loaded = rows[store - 1 - count:store - 1]
    assert all(ins.opcode == 100 for ins in loaded)
    return [code.co_consts[ins.arg] for ins in loaded], [ins.arg for ins in loaded]


class RecoveredModuleTests(unittest.TestCase):
    """Hash-gated recovered .pyc used as data; expectations come from bytecode, not copied source."""

    CASES = {'94ae9f2d': ('SHOW_EQUIP_TYPE_LIST',),
             '51b65e1b': ('NEED_NOTIFY_MOD_NAME', 'HERO_NEED_NOTIFY_MOD_NAME')}

    @classmethod
    def setUpClass(cls):
        cls.cache_dir = tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder')
        cls.cache = Path(cls.cache_dir.name)
        cls.manifest = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text(encoding='utf8'))

    @classmethod
    def tearDownClass(cls):
        cls.cache_dir.cleanup()

    def payload(self, blob):
        path = ROOT / 'recovered-client/original/pyc' / (blob + '.pyc')
        data = path.read_bytes()
        entry = next(v for v in self.manifest['inputs'].values() if v.get('pyc', '').endswith(blob + '.pyc'))
        self.assertEqual(hashlib.sha256(data).hexdigest(), entry['sha256']['pyc'])
        return data[8:]

    def test_known_module_lists_use_bytecode_values(self):
        for blob, targets in self.CASES.items():
            payload = self.payload(blob)
            code = load_code(io.BytesIO(payload), 62211, code_objects={})
            new = assignments_py2(decompile_payload(payload, self.cache)[0])
            with patch.object(msw_decompiler, 'folded_constants', nullcontext):
                old = assignments_py2(decompile_payload(payload, self.cache)[0])
            for target in targets:
                values, indices = module_list(code, target)
                values = [v.decode('latin-1') if isinstance(v, bytes) else str(v) if not isinstance(v, (int, float)) else v
                          for v in values]
                self.assertGreaterEqual(len(values), 5)
                self.assertEqual(new[target], values, target)
                self.assertEqual(old[target], indices, target)
                self.assertNotEqual(values, indices)


class OverlayCheckTests(unittest.TestCase):
    """The corpus verifier's own comparisons (msw_p4_overlay)."""

    def test_masked_skeleton_accepts_only_literal_changes(self):
        from msw_p4_overlay import token_changes
        old = 'A = [\n 1, 2, x, 3]\nB = (4, 5)\n'
        self.assertEqual(token_changes(old, "A = [\n u'a', -2.5, x, None]\nB = (4, 5)\n"), (2, 0))
        self.assertEqual(token_changes(old, 'A = [\n 1, 2, y, 3]\nB = (4, 5)\n'), (None, 1))
        self.assertEqual(token_changes(old, 'A = [1, 2, x, 3]\nB = [4, 5]\n'), (None, 1))

    def test_comparator_reads_utf8_byte_strings_and_indices(self):
        import msw_p4_overlay as overlay
        with tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder') as cache:
            literals = overlay.Literals(Path(cache))
            site = dict(build='LIST', folded=True, elems=[
                ('C', 4, u'中'.encode('utf8')), ('C', 5, -3), ('V', 'x'), ('C', 6, 2.5), ('C', 7, b'a\xff')])
            good = literals.collect(u"X = ['中', -3, x, 2.5, 'a\\xff']\n")
            bad = literals.collect('X = [4, 5, x, 6, 7]\n')
            self.assertEqual(overlay.classify([site], good), ['match'])
            self.assertEqual(overlay.classify([site], bad), ['index_rendering'])
            self.assertNotEqual(overlay.site_key(site), overlay.site_key(site, indices=True))


def assignments_py2(source):
    """Module-level `NAME = [literal...]` values via the fissix Python 2 parser (no execution)."""
    import fissix
    from fissix import pygram, pytree
    from fissix.pgen2 import driver
    tree = driver.Driver(pygram.python_grammar, convert=pytree.convert).parse_string(source + '\n')
    found = {}
    for node in tree.children:
        text = str(node).strip()
        if node.type == pygram.python_symbols.simple_stmt and ' = [' in text.split('\n')[0]:
            name, _, literal = text.partition(' = ')
            if name.isidentifier():
                found[name] = ast.literal_eval(literal)
    return found


if __name__ == '__main__':
    unittest.main()
