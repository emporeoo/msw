"""Match-owned rolls following recovered RandomSystem; server seed policy is reconstructed."""
import math
import random
import secrets


class MatchRandom:
    def __init__(self, seed=None):
        # The recovered seed caller is unknown; retain our seed for repeatable match traces.
        self.seed = secrets.randbits(64) if seed is None else seed
        self.validate_seed(self.seed)
        self._generator = random.Random(self.seed)
        self.draws = 0

    @staticmethod
    def validate_seed(seed):
        if type(seed) is not int or not 0 <= seed < 2 ** 64:
            raise ValueError('match seed must be an unsigned 64-bit integer')

    @staticmethod
    def _finite(value):
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError('finite random operand required')

    def uniform(self, left, right):
        self._finite(left)
        self._finite(right)
        self._finite(right - left)
        value = self._generator.random()
        self.draws += 1
        return left + (right - left) * value

    def roll_chance(self, odds):
        self._finite(odds)
        scaled = odds * 10000
        self._finite(scaled)
        odds = int(scaled) / 10000.0
        return odds >= self.uniform(0, 1)

    def choice(self, values):
        return values[int(self.uniform(0, 1) * len(values))]

    def randint(self, left, right):
        start, stop = int(left), int(right) + 1
        if start != left or stop - 1 != right or stop <= start:
            raise ValueError('nonempty integral random range required')
        width = stop - start
        if width < 2 ** 53:
            return start + int(self.uniform(0, 1) * width)
        bits = int(1.00001 + math.log(width - 1, 2))
        while True:
            value = self._generator.getrandbits(bits)
            self.draws += 1
            if value < width:
                return start + value

    def shuffle(self, values):
        for index in range(len(values) - 1, 0, -1):
            other = int(self.uniform(0, 1) * (index + 1))
            values[index], values[other] = values[other], values[index]

    def sample(self, values, count):
        size = len(values)
        if size < count:
            count = size
        if not 0 <= count <= size:
            raise ValueError('invalid sample size')
        result = [None] * count
        threshold = 21
        if count > 5:
            threshold += 4 ** math.ceil(math.log(count * 3, 4))
        if size <= threshold or hasattr(values, 'keys'):
            pool = list(values)
            for index in range(count):
                chosen = int(self.uniform(0, 1) * (size - index))
                result[index] = pool[chosen]
                pool[chosen] = pool[size - index - 1]
        else:
            selected = set()
            try:
                for index in range(count):
                    chosen = int(self.uniform(0, 1) * size)
                    while chosen in selected:
                        chosen = int(self.uniform(0, 1) * size)
                    selected.add(chosen)
                    result[index] = values[chosen]
            except (TypeError, KeyError):
                if isinstance(values, list):
                    raise
                return self.sample(tuple(values), count)
        return result

    def snapshot(self):
        return dict(seed=self.seed, draws=self.draws, policy='replacement-server integer seed; original seed unknown')
