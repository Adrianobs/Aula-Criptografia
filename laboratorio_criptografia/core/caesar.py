"""César sobre o alfabeto ASCII maiúsculo."""
from collections import Counter
from dataclasses import dataclass
from string import ascii_uppercase as ALPHABET


@dataclass(frozen=True)
class Character:
    original: str
    index: int | None
    offset: int
    result_index: int | None
    result: str


def wheel(key, decrypt=False):
    if not 0 <= key <= 25:
        raise ValueError("A chave de César deve estar entre 0 e 25.")
    offset = -key if decrypt else key
    return tuple((letter, ALPHABET[(index + offset) % 26]) for index, letter in enumerate(ALPHABET))


def transform(text, key, decrypt=False):
    mapping = dict(wheel(key, decrypt))
    offset = -key if decrypt else key
    rows = []
    for char in text:
        result = mapping.get(char, char)
        index = ALPHABET.find(char)
        rows.append(Character(char, index if index >= 0 else None, offset,
                              (index + offset) % 26 if index >= 0 else None, result))
    return "".join(row.result for row in rows), rows


def frequencies(text):
    counted = Counter(text)
    return tuple(counted[letter] for letter in ALPHABET)


def candidates(ciphertext):
    return [(key, transform(ciphertext, key, True)[0]) for key in range(26)]
