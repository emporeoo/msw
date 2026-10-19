"""Scoped Python 2.7 decompiler adaptations; normalized bytecode is untouched."""

from contextlib import ExitStack, contextmanager
from unittest.mock import patch


def independent_suffix(code, start):
    """Prove that every supported path uses only values pushed after start."""
    from msw_normalize import instructions
    from xdis.opcodes import opcode_27 as opc

    items = {i.start: i for i in instructions(code.co_code)}
    pending, seen = [(start, 0)], {}
    while pending:
        offset, depth = pending.pop()
        if offset in seen:
            if seen[offset] != depth:
                return False
            continue
        seen[offset] = depth
        item = items.get(offset)
        if item is None:
            return False
        name = opc.opname[item.opcode]
        if name.startswith('SETUP_') or name in ('FOR_ITER', 'WITH_CLEANUP', 'END_FINALLY'):
            return False
        pop, push = opc.oppop[item.opcode], opc.oppush[item.opcode]
        if name == 'CALL_FUNCTION':
            pop, push = 1 + (item.arg & 255) + 2 * (item.arg >> 8), 1
        elif name in ('BUILD_TUPLE', 'BUILD_LIST', 'BUILD_SET'):
            pop, push = item.arg, 1
        elif name == 'MAKE_FUNCTION':
            pop, push = item.arg + 1, 1
        elif name == 'UNPACK_SEQUENCE':
            pop, push = 1, item.arg
        elif name.startswith('POP_JUMP_IF'):
            pop, push = 1, 0
        if min(pop, push) < 0 or depth < pop:
            return False
        after = depth - pop + push
        if name == 'RETURN_VALUE':
            if after != 0:
                return False
            continue
        if name in ('JUMP_FORWARD', 'JUMP_ABSOLUTE'):
            target = item.arg + item.end if name == 'JUMP_FORWARD' else item.arg
            pending.append((target, after))
        elif name.startswith('POP_JUMP_IF'):
            pending.extend(((item.arg, after), (item.end, after)))
        elif item.opcode in opc.hasjabs or item.opcode in opc.hasjrel:
            return False
        else:
            pending.append((item.end, after))
    return True


class RenderedConstant:
    """Finished element text; n_const_list emits it through repr() or str()."""

    def __init__(self, text):
        self.text = text

    def __repr__(self):
        return self.text

    __str__ = __repr__


@contextmanager
def folded_constants():
    """Render Python 2 folded list/set constants by value instead of co_consts index.

    uncompyle6 3.9.3 folds BUILD_LIST/BUILD_SET of >= 5 plain loads into ADD_VALUE tokens.
    Scanner2 keeps the co_consts index in LOAD_CONST attr and the value in pattr, but
    n_const_list prints attr. Each constant is rendered here by the walker's own
    n_LOAD_CONST, exactly as an unfolded element would be; layout and variables are unchanged.
    """
    from importlib.metadata import version
    from io import StringIO
    from spark_parser.ast import GenericASTTraversalPruningException
    from uncompyle6.semantics.pysource import SourceWalker

    if version('uncompyle6') != '3.9.3':
        raise RuntimeError('folded-constant adapter is verified only for uncompyle6 3.9.3')
    const_list = SourceWalker.n_const_list

    def render(walker, token):
        output, pending = walker.f, walker.pending_newlines
        walker.f, walker.pending_newlines = StringIO(), 0
        try:
            walker.n_LOAD_CONST(token)
        except GenericASTTraversalPruningException:
            pass
        finally:
            text, walker.f, walker.pending_newlines = walker.f.getvalue(), output, pending
        return text

    def folded(walker, node):
        if walker.version < (3, 0) and node[2].kind.endswith(('LIST', 'SET')):
            for elem in node[1]:
                token = elem[0] if elem == 'add_value' else elem
                if token == 'ADD_VALUE' and not isinstance(token.attr, RenderedConstant):
                    if not isinstance(token.attr, int):
                        raise ValueError('folded Python 2 constant without a co_consts index')
                    token.attr = RenderedConstant(render(walker, token))
        const_list(walker, node)

    with patch.object(SourceWalker, 'n_const_list', folded):
        yield


@contextmanager
def adaptations():
    from uncompyle6.parsers.parse27 import Python27Parser
    from uncompyle6.scanners.scanner2 import Scanner2
    from uncompyle6.semantics.pysource import SourceWalker
    from uncompyle6.parser import nop_func

    customize = Python27Parser.customize_grammar_rules
    invalid = Python27Parser.reduce_is_invalid
    ingest = Scanner2.ingest

    def scan(scanner, code, *args, **kwargs):
        tokens, custom = ingest(scanner, code, *args, **kwargs)
        actual = {t.offset: t for t in tokens if isinstance(t.offset, int)}
        skipped = set()
        neutral = set()
        for i, token in enumerate(tokens):
            if token.kind.startswith('POP_JUMP_IF') and token.attr == token.offset + 3:
                token.kind = 'MSW_TEST_NOP'
            elif (token.kind == 'JUMP_ABSOLUTE' and token.attr > token.offset
                  and code.co_name != '<module>'
                  and i and tokens[i - 1].kind.startswith('CALL_FUNCTION_')
                  and independent_suffix(code, token.attr)):
                begin, end = token.offset + 3, token.attr
                from msw_normalize import instructions
                from xdis.opcodes import opcode_27 as opc
                incoming = [ins.arg if ins.opcode in opc.hasjabs else ins.end + ins.arg
                            for ins in instructions(code.co_code)
                            if (ins.opcode in opc.hasjabs or ins.opcode in opc.hasjrel)
                            and not begin <= ins.start < end and ins.start != token.offset]
                if not any(begin <= target < end for target in incoming):
                    skipped.update(t.offset for t in tokens if isinstance(t.offset, int) and begin <= t.offset < end)
                    token.kind = 'MSW_RETAIN_SKIP'
                    name = '_msw_retained_%d' % token.offset
                    while name in code.co_varnames + code.co_names + code.co_freevars + code.co_cellvars:
                        name += '_'
                    token.pattr = name
            elif token.kind == 'JUMP_FORWARD' and token.attr == 0:
                if not any(t.kind.startswith('POP_JUMP_IF') and t.offset < token.offset < t.attr
                           for t in actual.values()):
                    neutral.add(token.offset)
            if token.kind == 'RETURN_VALUE' and i + 1 < len(tokens):
                after = token.offset + 1
                if any(t.kind.startswith('POP_JUMP_IF') and t.attr == after
                       for t in actual.values()):
                    token.kind = 'RETURN_END_IF'
            if token.kind.startswith('POP_JUMP_IF') and token.attr < token.offset:
                following = [t for t in tokens[i + 1:] if isinstance(t.offset, int)][:3]
                if (len(following) == 3 and following[0].kind == 'LOAD_CONST'
                        and following[1].kind in ('RETURN_VALUE', 'RETURN_END_IF')
                        and following[2].kind == 'JUMP_BACK' and following[2].attr == token.attr):
                    token.attr = following[2].offset
                    token.pattr = 'to %d' % token.attr
        skipped.update(neutral)
        tokens = [t for t in tokens if t.offset not in skipped and not (
                  t.kind.startswith('COME_FROM') and (t.attr in skipped
                  or actual.get(t.attr) is not None and actual[t.attr].kind == 'MSW_TEST_NOP'))]
        tokens = [t for t in tokens if not (t.kind == 'COME_FROM'
                  and actual.get(t.off2int()) is not None
                  and actual[t.off2int()].kind == 'JUMP_BACK'
                  and actual.get(t.attr) is not None
                  and actual[t.attr].kind.startswith('POP_JUMP_IF')
                  and actual[t.attr].attr == t.off2int() + 3
                  and actual.get(t.off2int() + 3) is not None
                  and actual[t.off2int() + 3].kind == 'POP_BLOCK')]
        return tokens, custom

    def grammar(parser, tokens, custom):
        customize(parser, tokens, custom)
        parser.check_reduce['msw_lambda_cond'] = 'AST'
        parser.addRule('''
            stmt ::= msw_lambda_cond LAMBDA_MARKER
            msw_lambda_cond ::= return_expr RETURN_VALUE_LAMBDA
            msw_lambda_cond ::= expr jmp_false expr return_if_lambda msw_lambda_cond
            msw_lambda_cond ::= expr jmp_true expr return_if_lambda msw_lambda_cond
            return_if_lambda ::= RETURN_VALUE_LAMBDA COME_FROM
            stmt ::= msw_test_nop
            msw_test_nop ::= expr MSW_TEST_NOP
            stmt ::= msw_retain_skip
            msw_retain_skip ::= expr MSW_RETAIN_SKIP
        ''', nop_func)

    def reduce(parser, rule, tree, tokens, first, last):
        if rule[0] == 'msw_lambda_cond' and len(rule[1]) == 5:
            jump = tree[1][0]
            marker = tree[3][-1]
            alternative = tree[4].first_child()
            if (jump.attr != alternative.off2int() or marker.attr != jump.offset
                    or marker.off2int() != jump.attr):
                return True
        if rule[0] == 'or':
            if rule[1][0] == 'expr_jt':
                jump = tree[0][1][0]
            elif rule[1][:3] == ('expr', 'jmp_true', 'expr'):
                jump = tree[1][0]
            else:
                jump = None
            end = tokens[min(last, len(tokens) - 1)].off2int()
            # POP_JUMP consumes its test; it cannot supply a decorator value.
            following = next((t for t in tokens[last:] if not t.kind.startswith('COME_FROM')),
                             tokens[-1])
            conditional_test = following.kind == 'POP_JUMP_IF_FALSE' and jump is not None and jump.attr == end + 3
            if jump is not None and jump.attr > end and not conditional_test:
                return True
        if rule == ('and', ('expr', 'jmp_false', 'expr', '\\e_come_from_opt')):
            jump = tree[1][0]
            end = tokens[min(last, len(tokens) - 1)]
            if jump.attr == end.off2int() or (end.kind == 'POP_JUMP_IF_FALSE' and jump.attr == end.attr):
                return False
        if rule[0] == 'if_exp_true' and first and tokens[first - 1].kind in (
                'POP_JUMP_IF_TRUE', 'POP_JUMP_IF_FALSE'):
            return True
        return invalid(parser, rule, tree, tokens, first, last)

    def lambda_cond(walker, node):
        if len(node) == 2:
            walker.preorder(node[0])
        else:
            walker.write('(')
            walker.preorder(node[2])
            walker.write(' if ')
            if node[1][0].kind == 'POP_JUMP_IF_TRUE':
                walker.write('not (')
            walker.preorder(node[0])
            if node[1][0].kind == 'POP_JUMP_IF_TRUE':
                walker.write(')')
            walker.write(' else ')
            walker.preorder(node[4])
            walker.write(')')
        walker.prune()

    def test_nop(walker, node):
        walker.template_engine(('%|if %c:\n%+%|pass\n%-', 0), node)
        walker.prune()

    def retain_skip(walker, node):
        walker.write(walker.indent, node[1].pattr, ' = ')
        walker.preorder(node[0])
        walker.println()
        walker.prune()

    with ExitStack() as stack:
        stack.enter_context(patch.object(Python27Parser, 'customize_grammar_rules', grammar))
        stack.enter_context(patch.object(Scanner2, 'ingest', scan))
        stack.enter_context(patch.object(Python27Parser, 'reduce_is_invalid', reduce))
        stack.enter_context(patch.object(SourceWalker, 'n_msw_lambda_cond', lambda_cond, create=True))
        stack.enter_context(patch.object(SourceWalker, 'n_msw_test_nop', test_nop, create=True))
        stack.enter_context(patch.object(SourceWalker, 'n_msw_retain_skip', retain_skip, create=True))
        yield
