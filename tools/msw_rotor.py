"""Python 3 port of CPython 2.3.7's historical rotor cipher.
See references/rotormodule.c for the original copyright and permission notice.
"""

import math


class Rotor:
    def __init__(self, key, num_rotors=6):
        if not key or b'\0' in key or num_rotors < 1:
            raise ValueError('rotor requires a nonempty NUL-free key and positive rotor count')
        k = [995, 576, 767, 671, 463]
        for byte in key:
            a, b, c, d, e = [(v << 3) | (v >> 13) for v in k]
            k = [(a + byte) & 65535, (b ^ byte) & 65535,
                 (c - byte) & 65535, (byte - d) & 65535,
                 (e ^ ~byte) & 65535]
        k[1] |= 1
        self.seed = [v if v < 32768 else v - 65536 for v in k[:3]]
        self.positions = []
        self.advances = []
        self.inverse = []
        self.forward = []
        for _ in range(num_rotors):
            self.positions.append(self._rand(256))
            self.advances.append(1 + 2 * self._rand(128))
            permutation = list(range(256))
            inverse = [0] * 256
            for size in range(256, 1, -1):
                q = self._rand(size)
                j = permutation[q]
                permutation[q] = permutation[size - 1]
                permutation[size - 1] = j
                inverse[j] = size - 1
            inverse[permutation[0]] = 0
            self.forward.append(permutation)
            self.inverse.append(inverse)

    def _rand(self, size):
        # C division truncates toward zero, including the initial signed seeds.
        values = []
        for x, a, b, c, modulus in zip(self.seed, (171, 172, 170),
                                     (177, 176, 178), (2, 35, 63),
                                     (30269, 30307, 30323)):
            quotient = int(x / b)
            value = a * (x - quotient * b) - c * quotient
            values.append(value + modulus if value < 0 else value)
        self.seed = values
        term = values[0] / 30269.0 + values[1] / 30307.0 + values[2] / 30323.0
        return int((term - math.floor(term)) * size) % size

    def _crypt(self, data, decrypt):
        positions = self.positions.copy()
        output = bytearray(len(data))
        count = len(positions)
        tables = self.inverse if decrypt else self.forward
        indices = range(count - 1, -1, -1) if decrypt else range(count)
        for offset, value in enumerate(data):
            for i in indices:
                value = positions[i] ^ tables[i][value] if decrypt else tables[i][positions[i] ^ value]
            output[offset] = value
            for i in range(count):
                advanced = positions[i] + self.advances[i]
                positions[i] = advanced & 255
                if advanced >= 256 and i + 1 < count:
                    # The C positions array wraps the carry before the next advance.
                    positions[i + 1] = (positions[i + 1] + 1) & 255
        return bytes(output)

    def decrypt(self, data):
        return self._crypt(data, True)

    def encrypt(self, data):
        return self._crypt(data, False)
