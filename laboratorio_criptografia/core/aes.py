"""AES-128 rastreável. Implementação de bloco para ensino, sem proteção temporal."""
from dataclasses import dataclass
from functools import reduce
from operator import xor
import re
from secrets import token_bytes

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SBOX = bytes.fromhex("""
63 7c 77 7b f2 6b 6f c5 30 01 67 2b fe d7 ab 76
ca 82 c9 7d fa 59 47 f0 ad d4 a2 af 9c a4 72 c0
b7 fd 93 26 36 3f f7 cc 34 a5 e5 f1 71 d8 31 15
04 c7 23 c3 18 96 05 9a 07 12 80 e2 eb 27 b2 75
09 83 2c 1a 1b 6e 5a a0 52 3b d6 b3 29 e3 2f 84
53 d1 00 ed 20 fc b1 5b 6a cb be 39 4a 4c 58 cf
d0 ef aa fb 43 4d 33 85 45 f9 02 7f 50 3c 9f a8
51 a3 40 8f 92 9d 38 f5 bc b6 da 21 10 ff f3 d2
cd 0c 13 ec 5f 97 44 17 c4 a7 7e 3d 64 5d 19 73
60 81 4f dc 22 2a 90 88 46 ee b8 14 de 5e 0b db
e0 32 3a 0a 49 06 24 5c c2 d3 ac 62 91 95 e4 79
e7 c8 37 6d 8d d5 4e a9 6c 56 f4 ea 65 7a ae 08
ba 78 25 2e 1c a6 b4 c6 e8 dd 74 1f 4b bd 8b 8a
70 3e b5 66 48 03 f6 0e 61 35 57 b9 86 c1 1d 9e
e1 f8 98 11 69 d9 8e 94 9b 1e 87 e9 ce 55 28 df
8c a1 89 0d bf e6 42 68 41 99 2d 0f b0 54 bb 16
""")
INV_SBOX = bytes(SBOX.index(value) for value in range(256))
MIX = (2, 3, 1, 1)
INV_MIX = (14, 11, 13, 9)


@dataclass(frozen=True)
class Expansion:
    previous: bytes
    rotated: bytes
    substituted: bytes
    rcon: int
    key: bytes


@dataclass(frozen=True)
class Step:
    round: int
    operation: str
    before: bytes
    after: bytes
    key: bytes


@dataclass(frozen=True)
class Package:
    nonce: bytes
    ciphertext: bytes
    tag: bytes


def key_bytes(value, textual=False):
    if not textual and not re.fullmatch(r"[0-9a-fA-F]{32}", value):
        raise ValueError("A chave hexadecimal precisa ter exatamente 32 dígitos.")
    key = value.encode("utf-8") if textual else bytes.fromhex(value)
    if len(key) != 16:
        raise ValueError("A chave textual precisa ter exatamente 16 bytes em UTF-8.")
    return key


def mul(a, b):
    """Multiplicação polinomial em GF(2⁸), com redução por 0x11B."""
    result = 0
    while b:
        if b & 1:
            result ^= a
        a <<= 1
        if a & 0x100:
            a ^= 0x11B
        b >>= 1
    return result


def xor_bytes(left, right):
    return bytes(a ^ b for a, b in zip(left, right))


def expand(key):
    if len(key) != 16:
        raise ValueError("O AES-128 requer uma chave de 16 bytes.")
    keys, trace = [key], []
    rcon = 1
    for _ in range(10):
        previous = keys[-1]
        rotated = previous[13:] + previous[12:13]
        substituted = rotated.translate(SBOX)
        word = xor_bytes(substituted, bytes((rcon, 0, 0, 0)))
        next_key = bytearray()
        for offset in range(0, 16, 4):
            word = xor_bytes(previous[offset:offset + 4], word)
            next_key.extend(word)
        keys.append(bytes(next_key))
        trace.append(Expansion(previous, rotated, substituted, rcon, keys[-1]))
        rcon = mul(rcon, 2)
    return keys, trace


def shift_rows(state, direction):
    return bytes(state[4 * ((column + row * direction) % 4) + row]
                 for column in range(4) for row in range(4))


def mix_columns(state, coefficients):
    return bytes(
        reduce(xor, (mul(coefficients[(i - row) % 4], state[4 * column + i])
                     for i in range(4)))
        for column in range(4) for row in range(4)
    )


def block_cipher(block, key, decrypt=False):
    if len(block) != 16:
        raise ValueError("O bloco AES precisa ter 16 bytes.")
    keys, expansion = expand(key)
    state = block
    steps = []

    def apply(round_number, name, output):
        nonlocal state
        steps.append(Step(round_number, name, state, output, keys[round_number]))
        state = output

    first = 10 if decrypt else 0
    apply(first, "AddRoundKey", xor_bytes(state, keys[first]))
    if decrypt:
        for round_number in range(9, -1, -1):
            apply(round_number, "InvShiftRows", shift_rows(state, -1))
            apply(round_number, "InvSubBytes", state.translate(INV_SBOX))
            apply(round_number, "AddRoundKey", xor_bytes(state, keys[round_number]))
            if round_number:
                apply(round_number, "InvMixColumns", mix_columns(state, INV_MIX))
    else:
        for round_number in range(1, 11):
            apply(round_number, "SubBytes", state.translate(SBOX))
            apply(round_number, "ShiftRows", shift_rows(state, 1))
            if round_number < 10:
                apply(round_number, "MixColumns", mix_columns(state, MIX))
            apply(round_number, "AddRoundKey", xor_bytes(state, keys[round_number]))
    return state, steps, expansion


def pad_block(message):
    if len(message) > 15:
        raise ValueError("O bloco didático aceita até 15 bytes UTF-8. Use a visão AES-GCM para mensagens maiores.")
    count = 16 - len(message)
    return message + bytes((count,)) * count


def unpad_block(block):
    if len(block) != 16:
        raise ValueError("Bloco recuperado com tamanho inválido.")
    count = block[-1]
    if not 1 <= count <= 16 or block[-count:] != bytes((count,)) * count:
        raise ValueError("Preenchimento PKCS#7 inválido.")
    return block[:-count]


def encrypt_gcm(message, key):
    if len(key) != 16:
        raise ValueError("O AES-128 requer uma chave de 16 bytes.")
    nonce = token_bytes(12)
    result = AESGCM(key).encrypt(nonce, message, None)
    return Package(nonce, result[:-16], result[-16:])


def decrypt_gcm(package, key):
    if len(key) != 16 or len(package.nonce) != 12 or len(package.tag) != 16:
        raise ValueError("O pacote requer chave de 16 bytes, nonce de 12 e tag de 16.")
    try:
        return AESGCM(key).decrypt(package.nonce, package.ciphertext + package.tag, None)
    except InvalidTag:
        raise ValueError("Falha de autenticação. O pacote ou a chave é incompatível.") from None
