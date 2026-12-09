"""RSA elementar com Euclides estendido e quadrados sucessivos."""
from dataclasses import dataclass
from math import gcd, isqrt

PRIME_LIMIT = 997


@dataclass(frozen=True)
class EuclidStep:
    dividend: int
    divisor: int
    quotient: int
    remainder: int
    coefficient_phi: int
    coefficient_e: int


@dataclass(frozen=True)
class PowerStep:
    exponent: int
    base: int
    used: bool
    accumulator: int
    next_accumulator: int
    square: int


@dataclass(frozen=True)
class KeyPair:
    n: int
    phi: int
    e: int
    d: int
    euclid: tuple


def prime(value):
    return 2 <= value <= PRIME_LIMIT and all(value % i for i in range(2, isqrt(value) + 1))


def keys(p, q, e):
    if not prime(p) or not prime(q) or p == q:
        raise ValueError(f"Informe dois primos distintos entre 2 e {PRIME_LIMIT}.")
    n, phi = p * q, (p - 1) * (q - 1)
    if not 1 < e < phi or gcd(e, phi) != 1:
        raise ValueError("O expoente público deve satisfazer 1 < e < φ e mdc(e, φ) = 1.")
    old_r, r = phi, e
    old_s, s = 1, 0
    old_t, t = 0, 1
    steps = []
    while r:
        quotient, remainder = divmod(old_r, r)
        new_s, new_t = old_s - quotient * s, old_t - quotient * t
        steps.append(EuclidStep(old_r, r, quotient, remainder, new_s, new_t))
        old_r, r = r, remainder
        old_s, s = s, new_s
        old_t, t = t, new_t
    return KeyPair(n, phi, e, old_t % phi, tuple(steps))


def mod_power(value, exponent, modulus):
    if modulus < 2 or not 0 <= value < modulus or exponent < 0:
        raise ValueError("A base precisa estar no intervalo 0 ≤ valor < n e o expoente deve ser não negativo.")
    base, remaining, accumulator = value, exponent, 1
    steps = []
    while remaining:
        used = bool(remaining % 2)
        new_accumulator = accumulator * base % modulus if used else accumulator
        square = base * base % modulus
        steps.append(PowerStep(remaining, base, used, accumulator, new_accumulator, square))
        accumulator, base = new_accumulator, square
        remaining //= 2
    return accumulator, steps
