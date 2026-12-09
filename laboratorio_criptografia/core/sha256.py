"""SHA-256 com exposição da expansão, compressão e encadeamento."""
from dataclasses import dataclass
import struct

MASK = 0xFFFFFFFF
INITIAL = tuple(int(word, 16) for word in """
6a09e667 bb67ae85 3c6ef372 a54ff53a 510e527f 9b05688c 1f83d9ab 5be0cd19
""".split())
K = tuple(int(word, 16) for word in """
428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5
d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174
e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967
27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85
a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3
748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2
""".split())


@dataclass(frozen=True)
class Round:
    before: tuple
    after: tuple
    t1: int
    t2: int
    ch: int
    maj: int
    big0: int
    big1: int


@dataclass(frozen=True)
class Block:
    data: bytes
    words: tuple
    steps: tuple
    initial: tuple
    final: tuple


@dataclass(frozen=True)
class Hash:
    digest: bytes
    padded: bytes
    blocks: tuple


def rotate(value, n):
    return ((value >> n) | (value << (32 - n))) & MASK


def small0(x):
    return rotate(x, 7) ^ rotate(x, 18) ^ (x >> 3)


def small1(x):
    return rotate(x, 17) ^ rotate(x, 19) ^ (x >> 10)


def digest(data):
    length = len(data) * 8
    padded = data + b"\x80" + bytes((55 - len(data)) % 64) + struct.pack(">Q", length)
    chain = INITIAL
    blocks = []
    for offset in range(0, len(padded), 64):
        block = padded[offset:offset + 64]
        words = list(struct.unpack(">16I", block))
        for i in range(16, 64):
            words.append((small1(words[i - 2]) + words[i - 7] +
                          small0(words[i - 15]) + words[i - 16]) & MASK)
        state = chain
        steps = []
        for constant, word in zip(K, words):
            a, b, c, d, e, f, g, h = state
            big0 = rotate(a, 2) ^ rotate(a, 13) ^ rotate(a, 22)
            big1 = rotate(e, 6) ^ rotate(e, 11) ^ rotate(e, 25)
            ch = (e & f) ^ (~e & g)
            maj = (a & b) ^ (a & c) ^ (b & c)
            t1 = (h + big1 + ch + constant + word) & MASK
            t2 = (big0 + maj) & MASK
            after = ((t1 + t2) & MASK, a, b, c, (d + t1) & MASK, e, f, g)
            steps.append(Round(state, after, t1, t2, ch, maj, big0, big1))
            state = after
        final = tuple((x + y) & MASK for x, y in zip(chain, state))
        blocks.append(Block(block, tuple(words), tuple(steps), chain, final))
        chain = final
    return Hash(struct.pack(">8I", *chain), padded, tuple(blocks))


def differences(left, right):
    if len(left) != 32 or len(right) != 32:
        raise ValueError("Cada resumo deve ter 32 bytes.")
    return tuple(bool((a ^ b) & (1 << bit))
                 for a, b in zip(left, right) for bit in range(7, -1, -1))
