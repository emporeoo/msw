"""Read Python 2.7 marshal as data and retain spans for lossless bytecode patching."""

from dataclasses import dataclass, field
import struct


@dataclass
class CodeRecord:
    fields: dict
    spans: dict = field(default_factory=dict)

    def __getattr__(self, name):
        return self.fields[name]


class Marshal27:
    def __init__(self, data):
        self.data = data
        self.offset = 0
        self.interned = []
        self.codes = []

    def take(self, size):
        if size < 0 or self.offset + size > len(self.data):
            raise ValueError('marshal length exceeds input')
        data = self.data[self.offset:self.offset + size]
        self.offset += size
        return data

    def integer(self):
        return struct.unpack('<i', self.take(4))[0]

    def counted(self):
        return self.take(self.integer())

    def read(self, depth=0):
        if depth > 200:
            raise ValueError('marshal nesting exceeds 200')
        tag = self.take(1)
        if tag == b'N': return None
        if tag == b'T': return True
        if tag == b'F': return False
        if tag == b'S': return StopIteration
        if tag == b'.': return Ellipsis
        if tag == b'i': return self.integer()
        if tag == b'I': return struct.unpack('<q', self.take(8))[0]
        if tag == b'l':
            count = self.integer()
            value = sum(struct.unpack('<H', self.take(2))[0] << (15 * i)
                        for i in range(abs(count)))
            return -value if count < 0 else value
        if tag == b'g': return struct.unpack('<d', self.take(8))[0]
        if tag == b'f': return float(self.take(self.take(1)[0]))
        if tag == b'y': return complex(*struct.unpack('<dd', self.take(16)))
        if tag == b'x':
            return complex(float(self.take(self.take(1)[0])), float(self.take(self.take(1)[0])))
        if tag in (b's', b't'):
            value = self.counted()
            if tag == b't': self.interned.append(value)
            return value
        if tag == b'u': return self.counted().decode('utf8', 'surrogatepass')
        if tag == b'R':
            index = self.integer()
            if not 0 <= index < len(self.interned): raise ValueError('invalid string reference')
            return self.interned[index]
        if tag in (b'(', b'[', b'<', b'>'):
            count = self.integer()
            if not 0 <= count <= len(self.data): raise ValueError('invalid collection length')
            values = [self.read(depth + 1) for _ in range(count)]
            return {b'(': tuple, b'[': list, b'<': set, b'>': frozenset}[tag](values)
        if tag == b'{':
            value = {}
            while self.data[self.offset:self.offset + 1] != b'0':
                key = self.read(depth + 1)
                value[key] = self.read(depth + 1)
            self.take(1)
            return value
        if tag == b'c':
            record = CodeRecord({})
            for name in ('co_argcount', 'co_nlocals', 'co_stacksize', 'co_flags'):
                record.spans[name] = (self.offset, self.offset + 4)
                record.fields[name] = self.integer()
            for name in ('co_code', 'co_consts', 'co_names', 'co_varnames', 'co_freevars',
                         'co_cellvars', 'co_filename', 'co_name'):
                start = self.offset
                record.fields[name] = self.read(depth + 1)
                record.spans[name] = (start, self.offset)
            record.fields['co_firstlineno'] = self.integer()
            start = self.offset
            record.fields['co_lnotab'] = self.read(depth + 1)
            record.spans['co_lnotab'] = (start, self.offset)
            self.validate(record)
            self.codes.append(record)
            return record
        raise ValueError('unsupported Python 2.7 marshal tag %r at %d' % (tag, self.offset - 1))

    @staticmethod
    def validate(code):
        for name in ('co_code', 'co_lnotab', 'co_filename', 'co_name'):
            if not isinstance(code.fields[name], bytes): raise ValueError('invalid ' + name)
        for name in ('co_consts', 'co_names', 'co_varnames', 'co_freevars', 'co_cellvars'):
            if not isinstance(code.fields[name], tuple): raise ValueError('invalid ' + name)
        for name in ('co_names', 'co_varnames', 'co_freevars', 'co_cellvars'):
            if any(not isinstance(x, bytes) for x in code.fields[name]):
                raise ValueError('invalid identifier tuple ' + name)
        if not 0 <= code.co_argcount <= code.co_nlocals == len(code.co_varnames):
            raise ValueError('invalid argument/local counts')
        if code.co_stacksize < 0 or len(code.co_lnotab) % 2:
            raise ValueError('invalid stacksize or lnotab')

    def load(self):
        root = self.read()
        if not isinstance(root, CodeRecord) or self.offset != len(self.data):
            raise ValueError('expected exactly one complete Python 2.7 code object')
        return root

    def patch(self, changes):
        patches = []
        for record, fields in changes:
            for name, value in fields.items():
                start, end = record.spans[name]
                if isinstance(value, bytes):
                    if self.data[start:start + 1] != b's':
                        raise ValueError('cannot patch a shared/interned code string')
                    value = b's' + struct.pack('<i', len(value)) + value
                else:
                    value = struct.pack('<i', value)
                patches.append((start, end, value))
        patches.sort()
        output = bytearray()
        cursor = 0
        for start, end, value in patches:
            if start < cursor: raise ValueError('overlapping marshal patches')
            output.extend(self.data[cursor:start])
            output.extend(value)
            cursor = end
        output.extend(self.data[cursor:])
        return bytes(output)
