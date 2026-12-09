"""Assinatura RSA elementar e RSA-PSS via cryptography."""
from base64 import b64encode
from dataclasses import dataclass
import hashlib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from .rsa_math import mod_power

N, D, E = 33, 7, 3


@dataclass(frozen=True)
class Signed:
    message: bytes
    signature: bytes
    public_key: rsa.RSAPublicKey

    @property
    def base64(self):
        return b64encode(self.signature).decode("ascii")


def sign_integer(h):
    return mod_power(h, D, N)


def verify_integer(h, signature):
    if not 0 <= h < N:
        raise ValueError("O resumo recebido deve estar entre 0 e 32.")
    recovered, steps = mod_power(signature, E, N)
    return recovered == h, recovered, steps


def generate_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def pss():
    return padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32)


def sign(private, message):
    return Signed(message, private.sign(message, pss(), hashes.SHA256()), private.public_key())


def verify(public, message, signature):
    try:
        public.verify(signature, message, pss(), hashes.SHA256())
    except InvalidSignature:
        return False
    return True


def fingerprint(public):
    der = public.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(der).hexdigest()


def digest(message):
    return hashlib.sha256(message).hexdigest()
