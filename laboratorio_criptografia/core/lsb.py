"""Protocolo LSB1 em raster RGB, com validação antes da decodificação."""
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
import struct
import zlib

from PIL import Image, ImageChops, UnidentifiedImageError

MAGIC = b"LSB1"
HEADER = struct.Struct(">4sII")
MAX_PIXELS = 4_000_000
MAX_PAYLOAD = 8192
PREVIEW_BYTES = 32


@dataclass(frozen=True)
class Channel:
    x: int
    y: int
    channel: str
    before: int
    after: int
    bit: int


@dataclass(frozen=True)
class Insertion:
    image: Image.Image
    header: bytes
    payload: bytes
    channels: tuple


@dataclass(frozen=True)
class Extraction:
    header: bytes
    payload: bytes
    channels: tuple
    message: str | None
    error: str | None


@dataclass(frozen=True)
class Comparison:
    pixels: int
    channels: tuple
    maximum: int
    map_image: Image.Image


def open_rgb(path, formats=("PNG",)):
    try:
        with Image.open(path) as opened:
            if opened.format not in formats:
                raise ValueError("O formato do arquivo é incompatível com esta operação.")
            if opened.width * opened.height > MAX_PIXELS:
                raise ValueError("A imagem excede o limite de 4 milhões de pixels.")
            return opened.convert("RGB")
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError):
        raise ValueError("Não foi possível abrir a imagem. Verifique o arquivo e seu formato.") from None


def save(image, path, format_name):
    destination = Path(path)
    temporary = None
    try:
        with NamedTemporaryFile(dir=destination.parent, prefix=".lsb-", delete=False) as handle:
            temporary = Path(handle.name)
            options = {"quality": 75} if format_name == "JPEG" else {}
            image.save(handle, format=format_name, **options)
        temporary.replace(destination)
    except OSError:
        raise ValueError(f"Não foi possível gravar {destination.name}. Verifique o destino.") from None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def capacity(image):
    return max(0, 3 * image.width * image.height // 8 - HEADER.size)


def bits(data):
    for value in data:
        for shift in range(7, -1, -1):
            yield (value >> shift) & 1


def sample(image, index, before, after, bit):
    pixel, channel = divmod(index, 3)
    y, x = divmod(pixel, image.width)
    return Channel(x, y, "RGB"[channel], before, after, bit)


def insert(image, message):
    image = image.convert("RGB")
    payload = message.encode("utf-8")
    if 3 * image.width * image.height < HEADER.size * 8:
        raise ValueError("A imagem não comporta o cabeçalho de 12 bytes.")
    if len(payload) > capacity(image):
        raise ValueError(f"Mensagem de {len(payload)} bytes excede a capacidade de {capacity(image)} bytes.")
    if len(payload) > MAX_PAYLOAD:
        raise ValueError(f"O laboratório aceita até {MAX_PAYLOAD} bytes UTF-8 por mensagem.")
    header = HEADER.pack(MAGIC, len(payload), zlib.crc32(payload))
    data = bytearray(image.tobytes())
    channels = []
    for index, bit in enumerate(bits(header + payload)):
        before = data[index]
        data[index] = before - before % 2 + bit
        if index < (HEADER.size + PREVIEW_BYTES) * 8:
            channels.append(sample(image, index, before, data[index], bit))
    return Insertion(Image.frombytes("RGB", image.size, bytes(data)), header, payload, tuple(channels))


def extract(image):
    image = image.convert("RGB")
    data = image.tobytes()
    channels = []

    def read(offset, size):
        result = bytearray()
        for start in range(offset * 8, (offset + size) * 8, 8):
            value = 0
            for index in range(start, start + 8):
                bit = data[index] % 2
                value = (value << 1) | bit
                if index < (HEADER.size + PREVIEW_BYTES) * 8:
                    channels.append(sample(image, index, data[index], data[index], bit))
            result.append(value)
        return bytes(result)

    if len(data) < HEADER.size * 8:
        return Extraction(b"", b"", (), None, "Imagem pequena demais para o cabeçalho.")
    header = read(0, HEADER.size)
    magic, length, crc = HEADER.unpack(header)
    payload = b""
    message = None
    error = None
    if magic != MAGIC:
        error = "Identificador LSB1 ausente. Mensagem impossível de validar."
    elif length > capacity(image):
        error = "O comprimento declarado excede a capacidade da imagem."
    elif length > MAX_PAYLOAD:
        error = "O comprimento declarado excede o limite didático."
    else:
        payload = read(HEADER.size, length)
        if zlib.crc32(payload) != crc:
            error = "CRC32 incompatível. Mensagem impossível de validar."
        else:
            try:
                message = payload.decode("utf-8", errors="strict")
            except UnicodeDecodeError:
                error = "O payload não contém UTF-8 válido."
    return Extraction(header, payload, tuple(channels), message, error)


def compare(before, after):
    delta = ImageChops.difference(before, after)
    planes = delta.split()
    changed = [plane.point([0] + [255] * 255) for plane in planes]
    counts = tuple(plane.histogram()[255] for plane in changed)
    union = ImageChops.lighter(ImageChops.lighter(*changed[:2]), changed[2])
    return Comparison(union.histogram()[255], counts,
                      max(plane.getextrema()[1] for plane in planes),
                      Image.merge("RGB", changed))
