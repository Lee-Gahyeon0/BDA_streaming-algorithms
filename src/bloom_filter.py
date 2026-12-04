
import hashlib
import sys


class BloomFilter:
    def __init__(self, size, hash_count):
        if size <= 0 or hash_count <= 0:
            raise ValueError("Parameters must be positive.")

        self.size = size
        self.hash_count = hash_count
        self.bit_array = bytearray((size + 7) // 8)

    def _hashes(self, item):
        data = str(item).encode("utf-8")
        digest = hashlib.sha256(data).digest()

        h1 = int.from_bytes(digest[:16], "big")
        h2 = int.from_bytes(digest[16:], "big")

        for i in range(self.hash_count):
            yield (h1 + i * h2) % self.size

    def add(self, item):
        for index in self._hashes(item):
            self.bit_array[index // 8] |= 1 << (index % 8)

    def contains(self, item):
        for index in self._hashes(item):
            if not (self.bit_array[index // 8] & (1 << (index % 8))):
                return False

        return True

    def memory_usage(self):
        return sys.getsizeof(self.bit_array)
