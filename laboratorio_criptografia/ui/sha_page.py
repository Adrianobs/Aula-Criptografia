"""Comparação de resumos e navegação pela compressão SHA-256."""
from core import sha256
from .common import INK, LINE, RED, WHITE, Module, Result, Stage, canvas, hex_bytes, label, table, words


class SHAPage(Module):
    heading = "SHA-256"
    description = "Função hash. Compare os 256 bits dos resumos e acompanhe a compressão de cada bloco."

    def build(self):
        row = self.line()
        self.field(row, "A", "Mensagem A", "123")
        self.field(row, "B", "Mensagem B", "124")
        self.action("Calcular e comparar", self.calculate, True)
        self.action("Exemplo de 1 bit", self.one_bit)

    def one_bit(self):
        self.put(A="0", B="1")
        self.calculate()

    def calculate(self):
        self.run(self.operation)

    def operation(self):
        messages = [self.byte_text(key, 1024) for key in ("A", "B")]
        results = [sha256.digest(message) for message in messages]
        left, right = (result.digest for result in results)
        grid = sha256.differences(left, right)
        changed = sum(grid)
        percent = f"{changed * 100 / 256:.4f}".replace(".", ",")
        summary = f"{changed} / 256 bits diferentes · {percent}%"
        stages = [Stage("Comparação dos resumos", f"A · {left.hex()}\nB · {right.hex()}\n"
                        f"{summary}\nMudar um caractere pode alterar vários bits de entrada. "
                        "Um teste isolado não demonstra o efeito avalanche. Um resumo isolado não autentica a origem.",
                        lambda p: self.draw_grid(p, grid))]
        for key, message, result in zip(("A", "B"), messages, results):
            zero_count = len(result.padded) * 8 - len(message) * 8 - 1 - 64
            first_group = f"{key} · preparação"
            stages.append(Stage(f"{key} · codificação e padding",
                                f"UTF-8 · {hex_bytes(message)}\nComprimento original · {len(message) * 8} bits. "
                                f"Anexar o bit 1, {zero_count} zeros e 64 bits big-endian "
                                f"({result.padded[-8:].hex()}). Total · {len(result.blocks)} bloco(s) de 512 bits.",
                                group=first_group))
            stages.append(Stage(f"{key} · estado inicial", f"Palavras H0–H7 · {words(sha256.INITIAL)}",
                                group=first_group))
            for i, block in enumerate(result.blocks, 1):
                group = f"{key} · bloco {i}"
                stages.append(Stage(f"{group} · expansão W0–W63",
                                    f"Bloco · {hex_bytes(block.data)}\n"
                                    "W0–W15 são palavras big-endian. Para t ≥ 16, Wt = σ₁(Wt−2) + Wt−7 + "
                                    "σ₀(Wt−15) + Wt−16, módulo 2³². σ₀ = ROTR7 ⊕ ROTR18 ⊕ SHR3. "
                                    "σ₁ = ROTR17 ⊕ ROTR19 ⊕ SHR10.",
                                    lambda p, b=block: table(p, ("Palavra", "Hexadecimal"),
                                                             [(f"W{t}", f"{v:08x}") for t, v in enumerate(b.words)]),
                                    group))
                for t, step in enumerate(block.steps):
                    stages.append(Stage(f"{group} · rodada {t}",
                                        f"W{t} = {block.words[t]:08x}  ·  K{t} = {sha256.K[t]:08x}\n"
                                        f"Ch = {step.ch:08x}   Maj = {step.maj:08x}   "
                                        f"Σ₀ = {step.big0:08x}   Σ₁ = {step.big1:08x}\n"
                                        f"T1 = h + Σ₁(e) + Ch(e,f,g) + Kt + Wt = {step.t1:08x}\n"
                                        f"T2 = Σ₀(a) + Maj(a,b,c) = {step.t2:08x}. Somas módulo 2³².",
                                        lambda p, s=step: self.draw_round(p, s), group))
                stages.append(Stage(f"{group} · encadeamento",
                                    f"H de entrada · {words(block.initial)}\n"
                                    f"a–h da última rodada · {words(block.steps[-1].after)}\n"
                                    f"H de saída · {words(block.final)}\n"
                                    "Somar, posição a posição, módulo 2³². Concatenar as oito palavras do último bloco.",
                                    group=group))
        report = (f"SHA-256\nMensagem A · {self.get('A')!r}\n{left.hex()}\n"
                  f"Mensagem B · {self.get('B')!r}\n{right.hex()}\n{summary}")
        return Result(summary, stages, report)

    @staticmethod
    def draw_grid(parent, grid):
        label(parent, "MSB primeiro. = bit igual · × bit diferente. Cada linha representa 32 bits.")
        c = canvas(parent, 608, 160)
        for i, different in enumerate(grid):
            row, col = divmod(i, 32)
            x, y = 2 + col * 18, 2 + row * 19
            c.create_rectangle(x, y, x + 17, y + 18, outline=LINE, fill="#fce9e6" if different else WHITE)
            c.create_text(x + 8, y + 9, text="×" if different else "=", fill=RED if different else INK,
                          font="TkDefaultFont")

    @staticmethod
    def draw_round(parent, step):
        table(parent, ("Registrador", "Entrada", "Saída", "Alteração"),
              [(name, f"{a:08x}", f"{b:08x}", "Mudou" if a != b else "Igual")
               for name, a, b in zip("abcdefgh", step.before, step.after)],
              (110, 130, 130, 100), height=8)
        label(parent, "Ch(e,f,g) = (e ∧ f) ⊕ (¬e ∧ g). Maj(a,b,c) = (a ∧ b) ⊕ (a ∧ c) ⊕ (b ∧ c).\n"
              "Σ₀ = ROTR2 ⊕ ROTR13 ⊕ ROTR22. Σ₁ = ROTR6 ⊕ ROTR11 ⊕ ROTR25.\n"
              "a′ = T1 + T2, e′ = d + T1. Os demais registradores recebem os valores vizinhos.")
