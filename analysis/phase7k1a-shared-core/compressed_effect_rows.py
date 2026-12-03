"""Expand the compressed string-parent rows used by EffectNameProto, without execution."""


def expand_rows(rows):
    resolved = {}

    def expand(key, parents=()):
        if key in parents or len(parents) > 20:
            raise ValueError('cyclic or excessive proto inheritance')
        if key in resolved:
            return resolved[key]
        row = rows[key]
        if isinstance(row, dict):
            result, names = dict(row), tuple(row)
        elif not isinstance(row, tuple):
            raise ValueError('unsupported compressed effect row')
        elif not row:
            result, names = {}, ()
        elif len(row) == 1:
            base, names = expand(row[0], parents + (key,))
            result = dict(base)
        else:
            if len(row) == 2:
                head, body = row
                if isinstance(head, tuple) and all(isinstance(name, str) for name in head):
                    result, names = {}, head
                else:
                    base, names = expand(head, parents + (key,))
                    result = dict(base)
            elif len(row) == 3:
                head, names, body = row
                if isinstance(head, (str, int)):
                    base, _ = expand(head, parents + (key,))
                    result = dict(base)
                elif isinstance(head, tuple) and all(isinstance(item, dict) for item in head):
                    result = {}
                    for item in head:
                        result.update(item)
                else:
                    raise ValueError('unknown compressed effect row parent')
            else:
                raise ValueError('unsupported compressed effect row length')
            if (not isinstance(names, tuple) or not all(isinstance(name, str) for name in names)
                    or not isinstance(body, tuple) or len(names) != len(body)):
                raise ValueError('compressed effect field/value mismatch')
            result.update(zip(names, body))
        resolved[key] = result, names
        return result, names

    return {key: dict(expand(key)[0]) for key in rows}
