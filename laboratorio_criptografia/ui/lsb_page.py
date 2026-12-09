"""Operações locais sobre PNG e JPEG, com processamento em segundo plano."""
from pathlib import Path
from tkinter import filedialog, ttk
import zlib

from PIL import Image, ImageTk

from core import lsb
from .common import INK, Module, Result, Stage, canvas, hex_bytes, label, table

EXAMPLE = Path(__file__).resolve().parents[1] / "assets" / "paisagem.png"


def thumbnails(images):
    """Prévia com a mesma escala, fora da thread do Tk."""
    result = []
    for title, image, is_map in images:
        scale = min(1, 220 / image.width, 132 / image.height)
        size = max(1, round(image.width * scale)), max(1, round(image.height * scale))
        if is_map and size != image.size:
            preview = downsample_map(image, size)
        elif size != image.size:
            preview = image.resize(size, Image.Resampling.LANCZOS)
        else:
            preview = image
        result.append((title, preview))
    return result


def downsample_map(image, size):
    """Agrega cada canal por presença de alteração dentro de cada região."""
    width, height = size
    data = image.tobytes()
    output = bytearray(3 * width * height)
    columns = range(image.width)
    stride = image.width * 3
    for y in range(image.height):
        row = (y * height // image.height) * width * 3
        for channel in range(3):
            samples = data[y * stride + channel:(y + 1) * stride:3]
            for col, value in zip(columns, samples):
                if value:
                    output[row + (col * width // image.width) * 3 + channel] = value
    return Image.frombytes("RGB", size, bytes(output))


def draw_images(parent, images):
    panel = canvas(parent, 230 * len(images), 160)
    panel.photos = []
    for index, (title, image) in enumerate(images):
        x = index * 230 + 4
        photo = ImageTk.PhotoImage(image, master=panel)
        panel.photos.append(photo)
        panel.create_text(x, 11, text=title, anchor="w", fill=INK, font="TkDefaultFont")
        panel.create_image(x, 25, anchor="nw", image=photo)


def geometry(image):
    return f"{image.width} × {image.height} · RGB, 8 bits por canal · capacidade {lsb.capacity(image)} bytes"


def channel_stage(channels, insert):
    title = "Inserir nos canais RGB" if insert else "Ler os últimos bits dos canais RGB"
    detail = ("x′ = x − (x mod 2) + b. Exemplo isolado · 201, b = 0 → 200."
              if insert else "b = x′ mod 2. Reúna 8 bits MSB primeiro para recuperar cada byte.")
    detail += "\nRaster por linha, R → G → B. Prévia do cabeçalho e de até 32 bytes do payload."
    tags = ("Intensidade antes", "Intensidade depois") if insert else ("Intensidade lida", "Canal preservado")

    def draw(parent):
        rows = [(("Cabeçalho" if i < 96 else "Payload"), f"({s.x}, {s.y})", s.channel,
                 f"{s.before} · {s.before:08b}", f"{s.after} · {s.after:08b}", s.bit,
                 "Mudou" if s.before != s.after else "Igual")
                for i, s in enumerate(channels)]
        tree = table(parent, ("Parte", "(x, y)", "Canal", *tags, "Bit", "Diferença"), rows,
                     (94, 77, 61, 144, 145, 46, 79), height=8)
        if insert:
            tree.tag_configure("changed", foreground="#9c302b")
            for item, row in zip(tree.get_children(), rows):
                if row[-1] == "Mudou":
                    tree.item(item, tags=("changed",))
    return Stage(title, detail, draw)


def packet_stage(header, payload, insert):
    magic, length, crc = lsb.HEADER.unpack(header) if header else (b"", 0, 0)
    heading = "Montar cabeçalho LSB1" if insert else "Interpretar o cabeçalho"
    fields = (f"Bytes · {hex_bytes(header)}\nMagic · {magic!r}   Comprimento · {length} bytes   "
              f"CRC32 · {crc:08x}\nCampos de comprimento e CRC32 em uint32 big-endian. "
              "CRC32 detecta corrupção acidental.")
    return Stage(heading, fields, lambda p: packet_table(p, header, payload))


def packet_table(parent, header, payload):
    rows = [("Cabeçalho" if i < len(header) else "Payload", i, f"{b:02X}", f"{b:08b}")
            for i, b in enumerate(header + payload[:lsb.PREVIEW_BYTES])]
    label(parent, "Bits MSB primeiro · prévia de até 32 bytes do payload.")
    table(parent, ("Parte", "Byte no pacote", "Hex", "Binário"), rows, (100, 145, 90, 120))


def extraction_stages(extraction):
    stages = [packet_stage(extraction.header, extraction.payload, False),
              channel_stage(extraction.channels, False)]
    if extraction.payload or extraction.error is None:
        stages.append(Stage("Verificar CRC32", f"Payload · {hex_bytes(extraction.payload)}\n"
                            f"CRC32 calculado · {zlib.crc32(extraction.payload):08x}."))
    detail = (extraction.error or f"CRC32 compatível e UTF-8 válido. Texto recuperado · {extraction.message!r}")
    stages.append(Stage("Validar e decodificar", detail))
    return stages


class LSBPage(Module):
    heading = "Esteganografia LSB"
    description = "Oculte texto UTF-8 nos bits menos significativos de um PNG. A técnica não cifra a mensagem."

    def build(self):
        self.field(self.line(), "origem", "PNG de origem", str(EXAMPLE))
        self.field(self.line(), "mensagem", "Mensagem a inserir", "Encontro às 19h.")
        self.action("Abrir PNG", self.open_dialog)
        self.action("Inserir", self.insert, True)
        file_actions = ttk.Frame(self.inputs)
        file_actions.pack(fill="x", pady=(0, 4))
        self.action("Salvar PNG", self.save_png, parent=file_actions)
        self.action("Extrair arquivo", self.extract_dialog, parent=file_actions)
        self.action("Testar JPEG", self.jpeg_dialog, parent=file_actions)
        self.original = None
        self.insertion = None
        self.modified_source = None
        self.insertion_result = None
        self.values["origem"].trace_add("write", lambda *_: self.source_changed())
        self.values["mensagem"].trace_add("write", lambda *_: self.source_changed())

    def reset(self):
        self.original = None
        self.insertion = None
        self.insertion_result = None
        self.modified_source = None

    def source_changed(self):
        if not self.editing:
            self.reset()

    def open_dialog(self):
        path = filedialog.askopenfilename(parent=self.root, title="Abrir imagem de origem",
                                          filetypes=[("Imagem PNG", "*.png")])
        if path:
            self.open_image(path)

    def open_image(self, path):
        self.put(origem=path)
        self.reset()

        def task():
            image = lsb.open_rgb(path)
            return image, thumbnails([("Origem RGB", image, False)])

        def finish(result):
            self.original, preview = result
            summary = geometry(self.original)
            return Result(summary, [Stage("Imagem convertida para RGB", summary,
                                          lambda p: draw_images(p, preview))],
                          f"{Path(path).name}\n{summary}")
        self.worker(task, finish)

    def insert(self):
        if self.busy:
            return
        path, message = self.get("origem"), self.get("mensagem")
        self.insertion = None
        self.insertion_result = None

        def task():
            original = lsb.open_rgb(path)
            result = lsb.insert(original, message)
            compared = lsb.compare(original, result.image)
            preview = thumbnails([("Origem RGB", original, False), ("PNG modificado", result.image, False),
                                  ("Mapa por canal", compared.map_image, True)])
            return original, result, compared, preview

        def finish(data):
            self.original, self.insertion, compared, preview = data
            self.modified_source = path
            result = self.insertion
            summary = (f"{len(result.payload)} bytes inseridos · {compared.pixels} pixels e "
                       f"{sum(compared.channels)} canais alterados.")
            description = (f"{geometry(self.original)}\n{summary}\n"
                           f"Canais R/G/B · {compared.channels}. Variação máxima · {compared.maximum}.\n"
                           "Mapa colorido por canal em intensidade 255. Preto indica ausência de alteração. "
                           "Na redução, cada região realçada contém alterações.")
            stages = [Stage("Comparar origem e PNG modificado", description,
                            lambda p: draw_images(p, preview)),
                      Stage("Codificar UTF-8", f"{message!r}\nBytes · {hex_bytes(result.payload)}"),
                      packet_stage(result.header, result.payload, True),
                      channel_stage(result.channels, True)]
            self.insertion_result = Result(summary, stages, f"Inserção LSB1\nOrigem · {Path(path).name}\n"
                          f"Mensagem · {message!r}\n{description}\nCabeçalho · {result.header.hex()}\n"
                          f"Payload · {result.payload.hex()}")
            return self.insertion_result

        self.worker(task, finish)

    def target(self, suffix):
        return filedialog.asksaveasfilename(parent=self.root, defaultextension=suffix,
                                           filetypes=[("PNG", "*.png")] if suffix == ".png" else [("JPEG", "*.jpg")])

    @staticmethod
    def validate_target(path, source_path):
        if source_path is None:
            raise ValueError("Insira uma mensagem antes de salvar a imagem modificada.")
        source, output = Path(source_path), Path(path)
        if output.resolve() == source.resolve() or (output.exists() and source.exists() and output.samefile(source)):
            raise ValueError("Escolha um arquivo diferente do PNG de origem.")

    def save_png(self):
        if self.insertion is None:
            self.publish(Result("Insira uma mensagem antes de salvar o PNG.", error=True))
            return
        path = self.target(".png")
        if path:
            self.save_to(path)

    def save_to(self, path):
        previous = self.insertion_result
        source = self.modified_source
        image = self.insertion.image if self.insertion else None

        def task():
            self.validate_target(path, source)
            lsb.save(image, path, "PNG")
            return path

        def finish(saved):
            summary = f"PNG salvo · {Path(saved).name}. Use Extrair arquivo para reabri-lo."
            return Result(summary, previous.stages if previous else [],
                          (previous.report + "\n" if previous else "") + summary)
        self.worker(task, finish)

    def extract_dialog(self):
        path = filedialog.askopenfilename(parent=self.root, title="Extrair de arquivo salvo",
                                          filetypes=[("Imagens PNG ou JPEG", ("*.png", "*.jpg", "*.jpeg"))])
        if path:
            self.extract_file(path)

    def extract_file(self, path):
        def task():
            image = lsb.open_rgb(path, ("PNG", "JPEG"))
            return image, lsb.extract(image)

        def finish(data):
            image, extracted = data
            summary = extracted.error or f"Mensagem recuperada · {extracted.message!r}"
            stages = [Stage("Reabrir e extrair do arquivo", f"{Path(path).name}\n{geometry(image)}\n{summary}")]
            stages.extend(extraction_stages(extracted))
            report = (f"Extração LSB1 · {Path(path).name}\n{geometry(image)}\n{summary}\n"
                      f"Cabeçalho · {extracted.header.hex()}")
            return Result(summary, stages, report, bool(extracted.error))
        self.worker(task, finish)

    def jpeg_dialog(self):
        if self.insertion is None:
            self.publish(Result("Insira uma mensagem antes de testar JPEG.", error=True))
            return
        path = self.target(".jpg")
        if path:
            self.jpeg_to(path)

    def jpeg_to(self, path):
        source = self.modified_source
        image = self.insertion.image if self.insertion else None

        def task():
            self.validate_target(path, source)
            lsb.save(image, path, "JPEG")
            decoded = lsb.open_rgb(path, ("JPEG",))
            compared = lsb.compare(image, decoded)
            preview = thumbnails([("PNG modificado", image, False), ("JPEG reaberto", decoded, False),
                                  ("Mapa por canal", compared.map_image, True)])
            return lsb.extract(decoded), compared, preview

        def finish(data):
            extracted, compared, preview = data
            summary = extracted.error or f"JPEG · mensagem recuperada · {extracted.message!r}"
            detail = (f"JPEG salvo e reaberto · {Path(path).name}, qualidade 75.\n{summary}\n"
                      f"PNG modificado → JPEG · {compared.pixels} pixels alterados. Canais R/G/B · {compared.channels}. "
                      f"Variação máxima · {compared.maximum}.\n"
                      "A compressão com perdas pode alterar os LSB. O mapa mostra canais que mudaram.")
            stages = [Stage("Comparar PNG modificado e JPEG", detail, lambda p: draw_images(p, preview))]
            stages.extend(extraction_stages(extracted))
            return Result(summary, stages, detail, bool(extracted.error))
        self.worker(task, finish)
