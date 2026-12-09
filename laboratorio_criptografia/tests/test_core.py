"""Vetores publicados, referências independentes e casos-limite."""
from dataclasses import replace
import hashlib
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest
import zlib

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from PIL import Image

from core import aes, caesar, lsb, rsa_math, sha256, signature

KEY = bytes(range(16))
ASSET = Path(__file__).resolve().parents[1] / "assets" / "paisagem.png"


def reference_aes(block, key):
    encryptor = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
    return encryptor.update(block) + encryptor.finalize()


def flipped(data, index=0):
    return data[:index] + bytes((data[index] ^ 1,)) + data[index + 1:]


class TestAES(unittest.TestCase):
    def test_fips_appendix_c_forward_and_inverse(self):
        original = bytes.fromhex("00112233445566778899aabbccddeeff")
        cipher, steps, keys = aes.block_cipher(original, KEY)
        self.assertEqual(cipher.hex(), "69c4e0d86a7b0430d8cdb78070b4c55a")
        self.assertEqual(len(steps), 40)
        self.assertEqual([s.after.hex() for s in steps[:5]], [
            "00102030405060708090a0b0c0d0e0f0",
            "63cab7040953d051cd60e0e7ba70e18c",
            "6353e08c0960e104cd70b751bacad0e7",
            "5f72641557f5bc92f7be3b291db9f91a",
            "89d810e8855ace682d1843d8cb128fe4",
        ])
        self.assertEqual(keys[0].key.hex(), "d6aa74fdd2af72fadaa678f1d6ab76fe")
        self.assertEqual(keys[-1].key.hex(), "13111d7fe3944a17f307a78b4d2b30c5")
        self.assertEqual([s.operation for s in steps if s.round == 10], ["SubBytes", "ShiftRows", "AddRoundKey"])
        recovered, inverse, _ = aes.block_cipher(cipher, KEY, True)
        self.assertEqual(recovered, original)
        self.assertEqual(inverse[-3].after.hex(), "63cab7040953d051cd60e0e7ba70e18c")
        self.assertEqual(inverse[-2].after.hex(), "00102030405060708090a0b0c0d0e0f0")
        for trace in (steps, inverse):
            self.assertEqual([s.after for s in trace[:-1]], [s.before for s in trace[1:]])

    def test_senha(self):
        block = aes.pad_block(b"SENHA")
        self.assertEqual(block, b"SENHA" + b"\x0b" * 11)
        cipher, trace, _ = aes.block_cipher(block, KEY)
        self.assertEqual(cipher.hex(), "4b4eb939ef20094072e99c60192e1878")
        self.assertEqual(cipher, reference_aes(block, KEY))
        self.assertEqual(trace[3].after.hex(), "a9d6b3049d8e01d390205f2c08f2ce5e")

    def test_independent_blocks(self):
        rng = random.Random(290)
        for _ in range(40):
            block, key = rng.randbytes(16), rng.randbytes(16)
            cipher, _, _ = aes.block_cipher(block, key)
            self.assertEqual(cipher, reference_aes(block, key))
            self.assertEqual(aes.block_cipher(cipher, key, True)[0], block)

    def test_padding_and_key_validation(self):
        for length in range(16):
            message = bytes(range(length))
            self.assertEqual(aes.unpad_block(aes.pad_block(message)), message)
        for invalid in (b"", bytes(16), b"A" * 14 + bytes((1, 2)), b"A" * 15 + b"\x11"):
            with self.assertRaises(ValueError):
                aes.unpad_block(invalid)
        with self.assertRaises(ValueError):
            aes.pad_block(bytes(16))
        self.assertEqual(aes.key_bytes("á" * 8, True), ("á" * 8).encode())
        for invalid in ("z" * 32, "ff " + "ff" * 14, "á" * 16):
            with self.assertRaises(ValueError):
                aes.key_bytes(invalid, invalid.startswith("á"))

    def test_gcm_authenticated_package(self):
        message = "ação e 🔐".encode()
        packet = aes.encrypt_gcm(message, KEY)
        again = aes.encrypt_gcm(message, KEY)
        self.assertNotEqual(packet.nonce, again.nonce)
        self.assertEqual(len(packet.nonce), 12)
        self.assertEqual(len(packet.tag), 16)
        self.assertEqual(aes.decrypt_gcm(packet, KEY), message)
        for changed, key in ((packet, flipped(KEY)), (replace(packet, tag=flipped(packet.tag)), KEY),
                             (replace(packet, ciphertext=flipped(packet.ciphertext)), KEY),
                             (replace(packet, nonce=flipped(packet.nonce)), KEY)):
            with self.assertRaisesRegex(ValueError, "autenticação"):
                aes.decrypt_gcm(changed, key)
        empty = aes.encrypt_gcm(b"", KEY)
        self.assertEqual(aes.decrypt_gcm(empty, KEY), b"")


class TestSHA(unittest.TestCase):
    def test_digest_and_trace(self):
        for message in (b"", b"abc", b"123", b"124", "mensagem à 🧪".encode(),
                        *(b"a" * size for size in (55, 56, 64, 128, 999))):
            with self.subTest(message=message[:16], length=len(message)):
                result = sha256.digest(message)
                self.assertEqual(result.digest, hashlib.sha256(message).digest())
                self.assertEqual(result.padded[len(message)], 0x80)
                self.assertEqual(int.from_bytes(result.padded[-8:], "big"), len(message) * 8)
                self.assertEqual(len(result.padded) % 64, 0)
                self.assertEqual(b"".join(b.data for b in result.blocks), result.padded)
                chain = sha256.INITIAL
                for block in result.blocks:
                    self.assertEqual(block.initial, chain)
                    self.assertEqual(block.steps[0].before, chain)
                    self.assertEqual(len(block.words), 64)
                    self.assertEqual(len(block.steps), 64)
                    self.assertEqual([r.after for r in block.steps[:-1]], [r.before for r in block.steps[1:]])
                    self.assertEqual(block.final, tuple((a + b) & sha256.MASK for a, b in zip(chain, block.steps[-1].after)))
                    chain = block.final
                self.assertEqual(b"".join(word.to_bytes(4, "big") for word in chain), result.digest)

    def test_hamming_bit_order(self):
        a, b = (sha256.digest(message).digest for message in (b"123", b"124"))
        grid = sha256.differences(a, b)
        self.assertEqual(len(grid), 256)
        self.assertEqual(sum(grid), 140)
        self.assertEqual(sum(grid) * 100 / 256, 54.6875)
        want = [x != y for x, y in zip(format(int.from_bytes(a, "big"), "0256b"),
                                      format(int.from_bytes(b, "big"), "0256b"))]
        self.assertEqual(list(grid), want)


class TestCaesar(unittest.TestCase):
    def test_key_bounds_and_wheel(self):
        source = "ENCONTRO: Z A abc Á, ç!"
        self.assertEqual(caesar.transform("ENCONTRO", 7)[0], "LUJVUAYV")
        self.assertEqual(caesar.transform("Z", 1)[0], "A")
        self.assertEqual(caesar.transform(source, 0)[0], source)
        self.assertEqual(caesar.transform("A", 25)[0], "Z")
        for key in range(26):
            encrypted, trace = caesar.transform(source, key)
            self.assertEqual(caesar.transform(encrypted, key, True)[0], source)
            wheel = dict(caesar.wheel(key))
            for item in trace:
                self.assertEqual(item.result, wheel.get(item.original, item.original))
            self.assertEqual(caesar.candidates(encrypted)[key], (key, source))
        with self.assertRaises(ValueError):
            caesar.wheel(26)


class TestRSA(unittest.TestCase):
    def test_examples_and_non_coprime_messages(self):
        key = rsa_math.keys(3, 11, 3)
        self.assertEqual((key.n, key.phi, key.d), (33, 20, 7))
        for i in range(key.n):
            cipher, steps = rsa_math.mod_power(i, key.e, key.n)
            self.assertEqual(cipher, pow(i, key.e, key.n))
            self.assertEqual(steps[-1].next_accumulator, cipher)
            if i == 4:
                self.assertEqual(cipher, 31)
            self.assertEqual(rsa_math.mod_power(cipher, key.d, key.n)[0], i)
        other = rsa_math.keys(7, 13, 5)
        self.assertEqual((other.n, other.phi, other.d), (91, 72, 29))
        for step in other.euclid:
            self.assertEqual(step.dividend, step.divisor * step.quotient + step.remainder)
            self.assertEqual(step.remainder, step.coefficient_phi * other.phi + step.coefficient_e * other.e)

    def test_validation(self):
        for p, q, e in ((3, 3, 3), (9, 13, 5), (3, 11, 2), (3, 11, 20), (3, 11, 1), (1009, 11, 3)):
            with self.assertRaises(ValueError):
                rsa_math.keys(p, q, e)
        for message in (-1, 33):
            with self.assertRaises(ValueError):
                rsa_math.mod_power(message, 3, 33)


class TestSignature(unittest.TestCase):
    def test_integer(self):
        self.assertEqual(signature.sign_integer(4)[0], 16)
        self.assertEqual(signature.verify_integer(4, 16)[:2], (True, 4))
        self.assertFalse(signature.verify_integer(5, 16)[0])
        self.assertFalse(signature.verify_integer(4, 17)[0])

    def test_pss_and_independent_openssl(self):
        message = "Ata fictícia".encode()
        private = signature.generate_key()
        result = signature.sign(private, message)
        self.assertEqual(private.key_size, 2048)
        self.assertTrue(signature.verify(result.public_key, message, result.signature))
        self.assertFalse(signature.verify(result.public_key, message + b".", result.signature))
        self.assertFalse(signature.verify(result.public_key, message, flipped(result.signature)))
        self.assertFalse(signature.verify(signature.generate_key().public_key(), message, result.signature))
        if not shutil.which("openssl"):
            self.skipTest("Verificação local concluída. CLI OpenSSL não disponível.")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "m").write_bytes(message)
            (path / "s").write_bytes(result.signature)
            (path / "pub").write_bytes(result.public_key.public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
            command = ["openssl", "dgst", "-sha256", "-verify", "pub",
                       "-signature", "s", "-sigopt", "rsa_padding_mode:pss",
                       "-sigopt", "rsa_pss_saltlen:32", "-sigopt", "rsa_mgf1_md:sha256", "m"]
            response = subprocess.run(command, cwd=path, capture_output=True, text=True)
            self.assertEqual(response.returncode, 0, response.stdout + response.stderr)


class TestLSB(unittest.TestCase):
    def test_round_trip_and_jpeg_from_file(self):
        message = "Encontro às 19h. 🧪"
        source_bytes = ASSET.read_bytes()
        source = lsb.open_rgb(ASSET)
        original_pixels = source.tobytes()
        insertion = lsb.insert(source, message)
        self.assertEqual(lsb.extract(insertion.image).message, message)
        self.assertEqual(source.tobytes(), original_pixels)
        comparison = lsb.compare(source, insertion.image)
        self.assertEqual(comparison.maximum, 1)
        self.assertEqual(sum(comparison.channels),
                         sum(a != b for a, b in zip(original_pixels, insertion.image.tobytes())))
        expected = b"LSB1" + len(message.encode()).to_bytes(4, "big") + zlib.crc32(message.encode()).to_bytes(4, "big")
        stream = bytes(sum((insertion.image.tobytes()[i + j] & 1) << (7 - j) for j in range(8))
                       for i in range(0, 96, 8))
        self.assertEqual(stream, expected)
        for index, c in enumerate(insertion.channels):
            self.assertEqual((c.x, c.y, c.channel), (index // 3 % source.width,
                             index // (3 * source.width), "RGB"[index % 3]))
            self.assertEqual(c.after, c.before - c.before % 2 + c.bit)
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            output, lossy = directory / "output.png", directory / "output.jpg"
            lsb.save(insertion.image, output, "PNG")
            reopened = lsb.open_rgb(output)
            self.assertEqual(lsb.extract(reopened).message, message)
            lsb.save(reopened, lossy, "JPEG")
            jpeg = lsb.open_rgb(lossy, ("JPEG",))
            extracted = lsb.extract(jpeg)
            if extracted.error is None:
                self.assertEqual(lsb.HEADER.unpack(extracted.header)[2], zlib.crc32(extracted.message.encode()))
            else:
                self.assertIsNone(extracted.message)
            self.assertGreater(lsb.compare(reopened, jpeg).pixels, 0)
        self.assertEqual(ASSET.read_bytes(), source_bytes)

    def test_capacity_and_corruption(self):
        image = Image.new("RGB", (12, 8))
        message = "a" * lsb.capacity(image)
        self.assertEqual(lsb.extract(lsb.insert(image, message).image).message, message)
        self.assertEqual(lsb.extract(lsb.insert(image, "").image).message, "")
        with self.assertRaises(ValueError):
            lsb.insert(image, message + "b")
        with self.assertRaises(ValueError):
            lsb.insert(Image.new("RGB", (1, 1)), "")
        self.assertIn("LSB1 ausente", lsb.extract(image).error)
        inserted = lsb.insert(image, "olá").image
        corrupted = Image.frombytes("RGB", image.size, flipped(inserted.tobytes(), 96))
        self.assertIn("CRC32", lsb.extract(corrupted).error)
        for payload, length, expected in ((b"\xff", 1, "UTF-8"), (b"", 100_000, "comprimento")):
            header = lsb.HEADER.pack(lsb.MAGIC, length, zlib.crc32(payload))
            data = bytearray(image.tobytes())
            for idx, bit in enumerate(lsb.bits(header + payload)):
                data[idx] = bit
            crafted = Image.frombytes("RGB", image.size, bytes(data))
            self.assertIn(expected, lsb.extract(crafted).error)


if __name__ == "__main__":
    unittest.main()
