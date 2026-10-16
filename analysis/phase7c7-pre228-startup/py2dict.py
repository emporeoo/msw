"""Reproduce CPython 2.7 string/int hashing and dict slot order without running game code.

MapSystem.MapInit stores components in a plain dict and then iterates
play_comps.itervalues(). The original server order is therefore hash order, not the
comp_list tuple order. This models Objects/stringobject.c string_hash (no -R
randomization), Objects/dictobject.c lookdict probing (PERTURB_SHIFT 5), the
2/3 fill resize rule and the used*4 resize target.
"""


def py2_hash(value, bits=64):
    mask = (1 << bits) - 1
    if isinstance(value, int):
        x = value & mask
    else:
        x = (ord(value[0]) << 7) & mask if value else 0
        for char in value:
            x = ((1000003 * x) & mask) ^ ord(char)
        x ^= len(value)
        x &= mask
    if x >= 1 << (bits - 1):
        x -= 1 << bits
    return -2 if x == -1 else x


def _insert(table, key, bits):
    mask = len(table) - 1
    word = (1 << bits) - 1
    perturb = py2_hash(key, bits) & word
    i = perturb & mask
    while table[i & mask] is not None:
        i = ((i << 2) + i + perturb + 1) & word
        perturb >>= 5
    table[i & mask] = key


def iteration_order(keys, bits=64, presize=0):
    size = 8
    while presize > 5 and size <= presize:
        size <<= 1
    table = [None] * size
    fill = 0
    for key in keys:
        _insert(table, key, bits)
        fill += 1
        if fill * 3 >= len(table) * 2:
            new_size, minused = 8, fill * 4
            while new_size <= minused:
                new_size <<= 1
            old = [k for k in table if k is not None]
            table = [None] * new_size
            for k in old:
                _insert(table, k, bits)
    return [k for k in table if k is not None]


SERVER_COMPONENTS = ('spawn', 'monster', 'res_occupy', 'river', 'res_buffer', 'building_boom')
CLIENT_COMPONENTS = ('spawn', 'res_occupy', 'monster', 'building_boom')

if __name__ == '__main__':
    import json
    result = {str(bits): dict(server=iteration_order(SERVER_COMPONENTS, bits),
                              client=iteration_order(CLIENT_COMPONENTS, bits)) for bits in (32, 64)}
    print(json.dumps(result, indent=2))
