
import hashlib
import sys
from array import array


class CountMinSketch:
    def __init__(self, width, depth):
        if width <= 0 or depth <= 0:
            raise ValueError("Parameters must be positive.")

        self.width = width
        self.depth = depth
        self.table = [
            array("Q", [0]) * width
            for _ in range(depth)
        ]

    def _hashes(self, item):
        data = str(item).encode("utf-8")
        digest = hashlib.sha256(data).digest()

        h1 = int.from_bytes(digest[:16], "big")
        h2 = int.from_bytes(digest[16:], "big")

        for i in range(self.depth):
            yield (h1 + i * h2) % self.width

    def add(self, item, count=1):
        if count < 0:
            raise ValueError("Count must be non-negative.")

        for row, index in enumerate(self._hashes(item)):
            self.table[row][index] += count

    def estimate(self, item):
        return min(
            self.table[row][index]
            for row, index in enumerate(self._hashes(item))
        )

    def memory_usage(self):
        return (
            sys.getsizeof(self.table)
            + sum(sys.getsizeof(row) for row in self.table)
        )
