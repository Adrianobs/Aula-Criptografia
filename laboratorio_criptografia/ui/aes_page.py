"""Visões de bloco isolado e AES-GCM."""
from secrets import token_bytes
import tkinter as tk
from tkinter import ttk

from core import aes
from .common import INK, LINE, RED, WHITE, Module, Result, Stage, canvas, hex_bytes, label, table

KEY = "000102030405060708090a0b0c0d0e0f"


def matrices(parent, sections):
    cell_w, cell_h = 42, 29
    stride = cell_w * 4 + 19
    panel = canvas(parent, len(sections) * stride, 4 * cell_h + 35)
    for section, (title, values, changed) in enumerate(sections):
        start = section * stride + 3
        panel.create_text(start, 11, anchor="w", text=title, fill=INK, font="TkDefaultFont")
        for i, value in enumerate(values):
            row, col = i % 4, i // 4
            x, y = start + col * cell_w, 27 + row * cell_h
            marked = i in changed
            panel.create_rectangle(x, y, x + cell_w, y + cell_h, outline=RED if marked else LINE,
                                   fill="#fce9e6" if marked else WHITE, width=2 if marked else 1)
            panel.create_text(x + cell_w / 2, y + cell_h / 2, fill=RED if marked else INK,
                              text=f"{value:02X}{'*' if marked else ''}", font="TkFixedFont")


def describe_step(step):
    name, before, after = step.operation, step.before, step.after
    if name == "AddRoundKey":
        j = next((i for i, value in enumerate(step.key) if value), 0)
        return f"XOR na posição [{j % 4},{j // 4}] · {before[j]:02X} ⊕ {step.key[j]:02X} = {after[j]:02X}."
    if "SubBytes" in name:
        a = before[0]
        named = "S-box inversa" if name.startswith("Inv") else "S-box"
        return (f"{named}[{a:02X}] = {after[0]:02X}. Leia a linha {a >> 4:X} e a coluna "
                f"{a & 15:X} da tabela de substituição.")
    if "ShiftRows" in name:
        direction = "direita" if name.startswith("Inv") else "esquerda"
        return f"A linha r gira r posições para a {direction}. A linha 0 permanece fixa."
    coefficients = aes.INV_MIX if name.startswith("Inv") else aes.MIX
    terms = " ⊕ ".join(f"({a:02X} · {b:02X})" for a, b in zip(coefficients, before[:4]))
    products = " ⊕ ".join(f"{aes.mul(a, b):02X}" for a, b in zip(coefficients, before[:4]))
    return f"Primeira coluna, linha 0 · {terms} = {products} = {after[0]:02X}. Produtos em GF(2⁸), redução por 0x11B."


def draw_step(parent, step):
    changed = {i for i, (a, b) in enumerate(zip(step.before, step.after)) if a != b}
    matrices(parent, (("Entrada", step.before, ()), (f"Subchave K{step.round}", step.key, ()),
                      ("Saída", step.after, changed)))
    label(parent, "* e contorno vermelho indicam byte alterado. Os índices da matriz começam em 0.", "Muted.TLabel")


class AESPage(Module):
    heading = "AES-128"
    description = "Cifragem simétrica. Explore um bloco ou proteja uma mensagem com AES-GCM."

    def build(self):
        self.package = None
        row = self.line()
        self.field(row, "modo", "Visão", "Bloco didático", ("Bloco didático", "AES-GCM"), width=14)
        self.field(row, "formato", "Formato da chave", "Hexadecimal", ("Hexadecimal", "Texto UTF-8"))
        self.field(row, "mensagem", "Texto claro", "SENHA")
        self.message_count = ttk.Label(row, style="Muted.TLabel")
        self.message_count.pack(side="right", anchor="s", pady=(0, 7))
        row = self.line()
        self.field(row, "chave", "Chave · 16 bytes", KEY)
        self.key_count = ttk.Label(row, style="Muted.TLabel")
        self.key_count.pack(side="right", anchor="s", pady=(0, 7))
        self.block_group = self.line()
        self.field(self.block_group, "bloco", "Bloco cifrado · hexadecimal", "4b4eb939ef20094072e99c60192e1878")
        self.action("Cifrar", self.encrypt, True)
        self.action("Decifrar", self.decrypt)
        self.random_button = self.action("Gerar chave", self.random_key)
        for key in ("modo", "formato", "chave", "mensagem"):
            self.values[key].trace_add("write", lambda *_: self.refresh_inputs())

    def reset(self):
        self.package = None
        self.refresh_inputs()

    def refresh_inputs(self):
        is_gcm = self.get("modo") == "AES-GCM"
        if is_gcm:
            self.block_group.pack_forget()
            if not self.random_button.winfo_manager():
                self.random_button.pack(side="left", padx=(0, 4))
        else:
            if not self.block_group.winfo_manager():
                self.block_group.pack(fill="x", pady=2)
            self.random_button.pack_forget()
        key = self.get("chave")
        key_len = len(key.encode()) if self.get("formato") != "Hexadecimal" else len(key)
        key_unit = "dígitos" if self.get("formato") == "Hexadecimal" else "bytes"
        self.key_count.configure(text=f"{key_len} {key_unit}")
        self.message_count.configure(text=f"{len(self.get('mensagem').encode())} bytes")

    def random_key(self):
        self.put(formato="Hexadecimal", chave=token_bytes(16).hex())
        self.changed()

    def encrypt(self):
        self.run(lambda: self.operation(False))

    def decrypt(self):
        self.run(lambda: self.operation(True))

    def operation(self, decrypt):
        key = aes.key_bytes(self.get("chave"), self.get("formato") == "Texto UTF-8")
        if self.get("modo") == "AES-GCM":
            return self.gcm(key, decrypt)
        stages = []
        if decrypt:
            text = self.get("bloco")
            if len(text) != 32 or any(ch not in "0123456789abcdefABCDEF" for ch in text):
                raise ValueError("Informe um bloco cifrado com exatamente 32 dígitos hexadecimais.")
            block = bytes.fromhex(text)
        else:
            message = self.byte_text("mensagem", 16384)
            block = aes.pad_block(message)
            count = len(block) - len(message)
            characters = "  ".join(f"{char!r} → {hex_bytes(char.encode())}" for char in self.get("mensagem"))
            stages.append(Stage("Preparação e PKCS#7",
                                f"Caracteres e UTF-8 · {characters or 'mensagem vazia'}\n"
                                f"Bytes iniciais · {hex_bytes(message)}\n"
                                f"Preenchimento externo ao AES · {count:02X} repetido {count} vez(es). "
                                "S[r,c] = B[4c+r]. Demonstração de bloco isolado, sem autenticação.",
                                lambda p: matrices(p, (("Bloco preenchido", block, ()),)), "Preparação"))
        output, actual, expansion = aes.block_cipher(block, key, decrypt)
        stages.append(Stage("Expansão de chave · K0–K10",
                            "A cada grupo de quatro palavras, RotWord e SubWord transformam a última palavra. "
                            "A primeira recebe também Rcon. As demais palavras usam XOR com a palavra anterior.",
                            lambda p: table(p, ("K", "RotWord", "SubWord", "Rcon", "Subchave em hex"),
                                            [(0, "—", "—", "—", key.hex())] +
                                            [(i, s.rotated.hex(), s.substituted.hex(), f"{s.rcon:02x}", s.key.hex())
                                             for i, s in enumerate(expansion, 1)],
                                            (45, 110, 110, 62, 320), height=11), "Preparação"))
        for step in actual:
            stages.append(Stage(f"Rodada {step.round} · {step.operation}", describe_step(step),
                                lambda p, s=step: draw_step(p, s), f"Rodada {step.round}"))
        failed = False
        if decrypt:
            try:
                clear = aes.unpad_block(output)
                padding = f"PKCS#7 válido. Removidos {len(output) - len(clear)} bytes. "
            except ValueError:
                clear = None
                failed = True
                padding = "Preenchimento PKCS#7 inválido. "
            if clear is None:
                final = f"Bytes recuperados · {output.hex()}"
            else:
                try:
                    final = f"Texto recuperado · {clear.decode('utf-8')!r}"
                except UnicodeDecodeError:
                    failed = True
                    final = f"UTF-8 inválido · {clear.hex()}"
            summary = f"{padding}{final}"
            stages.append(Stage("Recuperação do texto", f"Bloco recuperado · {hex_bytes(output)}\n{summary}\n"
                                "A validade do padding não autentica a mensagem.", group="Saída"))
        else:
            self.put(bloco=output.hex())
            summary = f"Bloco cifrado · {output.hex()}"
            stages.append(Stage("Bloco cifrado", f"{summary}\nOs bytes são lidos coluna por coluna.",
                                lambda p: matrices(p, (("Bloco cifrado", output, ()),)), "Saída"))
        return Result(summary, stages, f"AES-128, bloco isolado\nChave (hex) · {key.hex()}\n"
                      f"Entrada (hex) · {block.hex()}\n{summary}", failed)

    def gcm(self, key, decrypt):
        if decrypt and self.package is None:
            raise ValueError("Cifre uma mensagem para criar o pacote antes de decifrar.")
        message = None if decrypt else self.byte_text("mensagem", 16384)
        package = self.package if decrypt else aes.encrypt_gcm(message, key)
        self.package = package
        packet = (("Nonce", package.nonce.hex()), ("Texto cifrado", package.ciphertext.hex()),
                  ("Tag", package.tag.hex()))
        failed = False
        if decrypt:
            try:
                message = aes.decrypt_gcm(package, key)
                final = f"Autenticação válida · {message.decode('utf-8')!r}"
            except ValueError as error:
                final = str(error)
                failed = True
        else:
            final = f"Pacote cifrado · {len(package.ciphertext)} bytes, nonce de 12 bytes e tag de 16 bytes."
        stages = [
            Stage("Pacote AES-GCM", f"{final}\nO pacote fica na memória para o teste com outra chave.",
                  lambda p: self.draw_packet(p, packet)),
            Stage("Chave AES-128", f"16 bytes · {key.hex()}"),
        ]
        if decrypt:
            stages.append(Stage("Autenticar e decifrar", f"{final}\nA biblioteca só libera a saída após verificar a tag."
                                + (f"\nBytes autenticados · {hex_bytes(message)}" if not failed else "")))
        else:
            stages[1:1] = [Stage("Codificar UTF-8", f"{len(message)} bytes · {hex_bytes(message)}. GCM dispensa padding.")]
            stages.extend([
                Stage("Gerar nonce", f"12 bytes aleatórios · {package.nonce.hex()}. Cifragens independentes "
                      "também podem diferir por causa do nonce."),
                Stage("Cifrar e autenticar", f"AESGCM produziu {len(package.ciphertext) + 16} bytes."),
                Stage("Separar saída e tag", f"Os últimos 16 bytes são a tag · {package.tag.hex()}",
                      lambda p: self.draw_packet(p, packet)),
            ])
        report = f"AES-128-GCM\nChave (hex) · {key.hex()}\n" + "\n".join(f"{n} · {v}" for n, v in packet)
        if message is not None:
            report += f"\nMensagem UTF-8 · {message.decode('utf-8')!r}"
        return Result(final, stages, report + "\n" + final, failed)

    @staticmethod
    def draw_packet(parent, packet):
        for name, value in packet:
            label(parent, f"{name} · hex", margin=(4, 1))
            widget = tk.Text(parent, height=1, wrap="none", font="TkFixedFont",
                             background=WHITE, foreground=INK, relief="flat", width=24)
            widget.insert("1.0", value)
            widget.configure(state="disabled")
            widget.pack(fill="x")
            # O campo é selecionável e o botão copia o componente completo.
            def copy_value(item=value):
                parent.clipboard_clear()
                parent.clipboard_append(item)
            ttk.Button(parent, text=f"Copiar {name.lower()}", command=copy_value).pack(anchor="w", pady=(2, 4))
