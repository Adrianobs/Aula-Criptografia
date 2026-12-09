"""Cifra de César e RSA elementar."""
from math import cos, pi, sin

from core import caesar, rsa_math
from .common import GREEN, INK, LINE, RED, Module, Result, Stage, canvas, label, table


class CaesarPage(Module):
    heading = "Cifra de César"
    description = "Substituição modular de A–Z. Minúsculas, acentos, espaços e pontuação são preservados."

    def build(self):
        row = self.line()
        self.field(row, "texto", "Texto claro", "ENCONTRO")
        self.field(row, "cifrado", "Texto cifrado", "LUJVUAYV")
        self.field(row, "k", "Chave k", "7", width=5)
        self.action("Cifrar", lambda: self.run(lambda: self.transform(False)), True)
        self.action("Decifrar", lambda: self.run(lambda: self.transform(True)))
        self.action("Testar 26 chaves", lambda: self.run(self.brute))

    def transform(self, decrypt):
        input_name = "cifrado" if decrypt else "texto"
        self.byte_text(input_name, 512)
        source = self.get(input_name)
        key = self.number("k", 25)
        output, rows = caesar.transform(source, key, decrypt)
        wheel = caesar.wheel(key, decrypt)
        operation = "Decifragem" if decrypt else "Cifragem"
        formula = "M = (C − k) mod 26" if decrypt else "C = (M + k) mod 26"
        summary = f"{operation} · {output!r}"
        stages = [
            Stage("Tabela por caractere", f"{summary}\n{formula} · k = {key}. "
                  "Selecione uma linha da tabela ou abra uma posição no seletor de etapas.",
                  lambda p: self.draw_characters(p, wheel, rows, key, decrypt), "Visão geral"),
            Stage("Frequências A–Z", "As contagens deslocam-se com a substituição. "
                  "Barra preenchida = entrada. Barra com contorno = saída.",
                  lambda p: self.draw_frequency(p, caesar.frequencies(source), caesar.frequencies(output)),
                  "Visão geral"),
        ]
        for index, row in enumerate(rows, 1):
            detail = self.row_detail(row)
            stages.append(Stage(f"Posição {index} · {row.original!r} → {row.result!r}", f"{formula}\n{detail}",
                                lambda p, r=row: self.draw_wheel(p, wheel, r, key, decrypt), "Por caractere"))
        self.put(**{"texto" if decrypt else "cifrado": output})
        return Result(summary, stages, f"César · {operation}, k = {key}\nEntrada · {source!r}\nSaída · {output!r}")

    @staticmethod
    def row_detail(row):
        return ("Caractere preservado, fora de A–Z." if row.index is None else
                f"({row.index} {row.offset:+d}) mod 26 = {row.result_index} → {row.result}.")

    def brute(self):
        self.byte_text("cifrado", 512)
        source = self.get("cifrado")
        rows = caesar.candidates(source)
        return Result("26 candidatos calculados.", [Stage("Força bruta", "Decifre o mesmo texto para cada k de 0 a 25.",
                         lambda p: table(p, ("Chave k", "Candidato"), rows, (60, 570), height=11))],
                      f"Texto cifrado · {source!r}\n" + "\n".join(f"k={k} · {v!r}" for k, v in rows))

    def draw_characters(self, parent, mapping, rows, key, decrypt):
        tree = table(parent, ("Pos.", "Original", "Índice", "Operação modular", "Índice final", "Saída"),
                     [(i, repr(r.original), r.index if r.index is not None else "—",
                       self.row_detail(r), r.result_index if r.result_index is not None else "—", repr(r.result))
                      for i, r in enumerate(rows, 1)], (54, 80, 67, 240, 98, 60), height=5)
        holder = self.line(parent)

        def selected(index):
            for child in holder.winfo_children():
                child.destroy()
            self.draw_wheel(holder, mapping, rows[index] if rows else None, key, decrypt)

        tree.bind("<<TreeviewSelect>>", lambda _: selected(tree.index(tree.selection()[0])) if tree.selection() else None)
        selected(0)

    @staticmethod
    def draw_wheel(parent, mapping, row, key, decrypt):
        panel = canvas(parent, 322, 298)
        x, y = 151, 147
        for radius in (128, 96, 69):
            panel.create_oval(x - radius, y - radius, x + radius, y + radius, outline=LINE)
        movement = "−" if decrypt else "+"
        panel.create_text(x, y, text=f"{movement}{key}\nmod 26", justify="center", fill=INK, font="LabHeading")
        for index, (outer, inner) in enumerate(mapping):
            angle = index * 2 * pi / 26 - pi / 2
            selected = row is not None and row.index == index
            for radius, char in ((113, outer), (83, inner)):
                px, py = x + radius * cos(angle), y + radius * sin(angle)
                if selected:
                    panel.create_oval(px - 10, py - 10, px + 10, py + 10,
                                      outline=RED if outer != inner else INK, width=2)
                panel.create_text(px, py, text=char, fill=INK, font="TkDefaultFont")
        label(parent, "Anel externo = entrada. Anel interno = saída. Círculos marcam o par selecionado.")

    @staticmethod
    def draw_frequency(parent, before, after):
        panel = canvas(parent, 630, 190)
        ceiling = max(1, *before, *after)
        for i, (letter, a, b) in enumerate(zip(caesar.ALPHABET, before, after)):
            x = 8 + i * 23
            panel.create_rectangle(x, 144 - 115 * a / ceiling, x + 8, 144, fill=GREEN, outline=GREEN)
            panel.create_rectangle(x + 9, 144 - 115 * b / ceiling, x + 17, 144, outline=INK)
            panel.create_text(x + 8, 160, text=letter, fill=INK, font="TkDefaultFont")
        panel.create_text(8, 177, text=f"Escala · 0 a {ceiling} ocorrências", fill=INK, anchor="w", font="TkDefaultFont")
        table(parent, ("Letra", "Entrada", "Saída"), list(zip(caesar.ALPHABET, before, after)))


def power_stage(title, base, exponent, modulus, output, steps):
    rows = [(step.exponent, step.base, "Sim" if step.used else "Não",
             f"{step.accumulator} → {step.next_accumulator}",
             f"{step.base}² mod {modulus} = {step.square}") for step in steps]
    return Stage(title, f"{base}^{exponent} mod {modulus} = {output}. Se o expoente restante é ímpar, "
                 "multiplique acumulador pela base e reduza módulo n. A cada passo, eleve a base ao quadrado "
                 "módulo n e divida o expoente inteiro por 2.",
                 lambda p: table(p, ("Expoente restante", "Base", "Usa base?", "Acumulador", "Quadrado reduzido"),
                                 rows, (145, 65, 90, 145, 190)))


class RSAPage(Module):
    heading = "RSA elementar"
    description = "Exponenciação modular sem OAEP. Os parâmetros pequenos servem exclusivamente à demonstração."

    def build(self):
        row = self.line()
        for key, title, sample in [("p", "Primo p", "3"), ("q", "Primo q", "11"), ("e", "Expoente e", "3")]:
            self.field(row, key, title, sample)
        row = self.line()
        self.field(row, "M", "Texto claro M · inteiro", "4")
        self.field(row, "C", "Texto cifrado C · inteiro", "31")
        self.action("Cifrar e recuperar", lambda: self.run(lambda: self.operation(False)), True)
        self.action("Decifrar C", lambda: self.run(lambda: self.operation(True)))
        self.action("Exemplo 7 × 13", self.alternate)

    def alternate(self):
        self.put(p="7", q="13", e="5", M="4", C="")
        self.run(lambda: self.operation(False))

    def operation(self, decrypt):
        p, q = (self.number(name, rsa_math.PRIME_LIMIT) for name in ("p", "q"))
        e = self.number("e")
        key = rsa_math.keys(p, q, e)
        parameters = (f"n = {p} · {q} = {key.n}    φ = ({p} − 1)({q} − 1) = {key.phi}\n"
                      f"mdc({e}, {key.phi}) = 1.\nChave pública (n, e) = ({key.n}, {e})\n"
                      f"Chave privada didática (n, d) = ({key.n}, {key.d})")
        stages = [Stage("Parâmetros e chaves", parameters),
                  Stage("Euclides estendido", f"Cada resto r = sφ + te. No último resto não nulo r = 1, "
                        f"reduza t módulo φ para obter d = {key.d}.",
                        lambda parent: table(parent, ("Dividendo", "Divisor", "Quociente", "Resto", "s", "t"),
                                             [(s.dividend, s.divisor, s.quotient, s.remainder,
                                               s.coefficient_phi, s.coefficient_e) for s in key.euclid],
                                             (106, 92, 108, 80, 64, 64)))]
        if decrypt:
            cipher = self.number("C", key.n - 1)
        else:
            message = self.number("M", key.n - 1)
            cipher, steps = rsa_math.mod_power(message, e, key.n)
            self.put(C=str(cipher))
            stages.append(power_stage("Cifrar · M^e mod n", message, e, key.n, cipher, steps))
        recovered, steps = rsa_math.mod_power(cipher, key.d, key.n)
        stages.append(power_stage("Decifrar · C^d mod n", cipher, key.d, key.n, recovered, steps))
        summary = f"n = {key.n}, φ = {key.phi}, d = {key.d} · C = {cipher} · M recuperado = {recovered}."
        return Result(summary, stages, f"RSA elementar\n{parameters}\n{summary}")
