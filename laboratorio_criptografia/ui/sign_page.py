"""Demonstração de assinatura RSA e uso de RSA-PSS com SHA-256."""
from core import signature
from .classic_pages import power_stage
from .common import Module, Result, Stage, hex_bytes, label


class SignaturePage(Module):
    heading = "Assinatura digital"
    description = "Assinaturas apoiam a verificação da origem e da integridade. A mensagem continua legível."

    def build(self):
        self.private = None
        self.alternate = None
        self.signed = None
        self.field(self.line(), "modo", "Visão", "RSA didático", ("RSA didático", "RSA-PSS"), width=15)
        self.numeric = self.line()
        self.field(self.numeric, "h", "Resumo h", "4")
        self.field(self.numeric, "recebido", "Resumo recebido", "4")
        self.field(self.numeric, "sigma", "Assinatura σ recebida", "16")
        self.practical = self.line()
        self.field(self.practical, "mensagem", "Mensagem UTF-8", "Documento de exemplo.")
        self.public_field = self.field(self.practical, "publica", "Chave para verificar", "Do signatário",
                                       ("Do signatário", "Outra chave"), width=15)
        self.action("Assinar", self.sign, True)
        self.action("Verificar", self.verify)
        self.key_button = self.action("Gerar par RSA", self.new_key)
        self.values["modo"].trace_add("write", lambda *_: self.refresh())

    def reset(self):
        self.private = self.alternate = self.signed = None
        self.refresh()

    def refresh(self):
        if self.get("modo") == "RSA-PSS":
            self.numeric.pack_forget()
            if not self.practical.winfo_manager():
                self.practical.pack(fill="x", pady=2)
            if not self.key_button.winfo_manager():
                self.key_button.pack(side="left", padx=(0, 4))
        else:
            self.practical.pack_forget()
            self.key_button.pack_forget()
            if not self.numeric.winfo_manager():
                self.numeric.pack(fill="x", pady=2)

    def sign(self):
        if self.get("modo") == "RSA-PSS":
            self.practical_sign()
        else:
            self.run(lambda: self.didactic(False))

    def verify(self):
        if self.get("modo") == "RSA-PSS":
            self.practical_verify()
        else:
            self.run(lambda: self.didactic(True))

    def didactic(self, verify):
        stages = []
        interpretation = "O resumo numérico foi fornecido artificialmente. A exponenciação modular é a operação RSA."
        if verify:
            h = self.number("recebido", 32)
            sigma = self.number("sigma", 32)
        else:
            h = self.number("h", 32)
            sigma, steps = signature.sign_integer(h)
            self.put(recebido=str(h), sigma=str(sigma))
            stages.append(power_stage("Assinar · σ = h^d mod n", h, signature.D, signature.N, sigma, steps))
            stages.append(Stage("Transmitir a mensagem e σ", f"Assinatura enviada · {sigma}. {interpretation}"))
        valid, recovered, steps = signature.verify_integer(h, sigma)
        stages.append(power_stage("Recuperar · h′ = σ^e mod n", sigma, signature.E, signature.N, recovered, steps))
        verdict = "Assinatura válida" if valid else "Assinatura inválida"
        summary = f"{verdict} · σ = {sigma}, h′ = {recovered}, h recebido = {h}."
        stages.append(Stage("Comparar os resumos", f"{summary} {interpretation}"))
        return Result(summary, stages, f"Assinatura RSA didática\n(n,d) = (33,7), (n,e) = (33,3)\n{summary}", not valid)

    def new_key(self):
        def finish(key):
            self.private = key
            fingerprint = signature.fingerprint(key.public_key())
            preserved = (" Uma assinatura anterior permanece vinculada à sua chave pública original."
                         if self.signed else "")
            detail = f"Par RSA de 2048 bits gerado em memória.{preserved}\nFingerprint SHA-256 · {fingerprint}"
            return Result("Par RSA de 2048 bits gerado.", [Stage("Gerar par local", detail)], detail)
        self.worker(signature.generate_key, finish)

    def practical_sign(self):
        try:
            message = self.byte_text("mensagem", 16384)
        except ValueError as error:
            self.publish(Result(str(error), error=True))
            return
        private = self.private

        def task():
            private_key = private or signature.generate_key()
            return private_key, signature.sign(private_key, message)

        def finish(data):
            self.private, self.signed = data
            self.put(publica="Do signatário")
            signed = self.signed
            return self.practical_result(signed, message, signed.public_key,
                                         signature.verify(signed.public_key, message, signed.signature), False)
        self.worker(task, finish)

    def practical_verify(self):
        if self.signed is None:
            self.publish(Result("Assine uma mensagem antes de verificar.", error=True))
            return
        try:
            message = self.byte_text("mensagem", 16384)
        except ValueError as error:
            self.publish(Result(str(error), error=True))
            return
        signed, existing = self.signed, self.alternate
        other = self.get("publica") == "Outra chave"

        def task():
            alternate = existing
            if other and alternate is None:
                alternate = signature.generate_key().public_key()
            public = alternate if other else signed.public_key
            return alternate, public, signature.verify(public, message, signed.signature)

        def finish(data):
            self.alternate, public, valid = data
            return self.practical_result(signed, message, public, valid, True)
        self.worker(task, finish)

    @staticmethod
    def practical_result(signed, message, public, valid, verifying):
        digest = signature.digest(message)
        signer = signature.fingerprint(signed.public_key)
        verifier = signature.fingerprint(public)
        summary = ("Assinatura válida." if valid else "Assinatura inválida.") if verifying else "Assinatura RSA-PSS gerada e conferida."
        stages = [Stage("Resultado RSA-PSS", f"{summary}\nResumo SHA-256 da entrada · {digest}\n"
                        f"Fingerprint da chave pública de verificação · {verifier}\n"
                        "A autenticidade pressupõe um vínculo confiável entre chave pública e identidade."),
                  Stage("Codificar a mensagem", f"UTF-8 · {len(message)} bytes\n{hex_bytes(message)}"),
                  Stage("Calcular SHA-256", f"Resumo · {digest}"),
                  Stage("Chave pública", f"Fingerprint da chave de assinatura · {signer}\n"
                        f"Fingerprint da chave de verificação · {verifier}\n"
                        "SHA-256 do DER SubjectPublicKeyInfo. O material privado fica em memória."),
                  Stage("Assinatura transmitida", "RSA-PSS com SHA-256, MGF1/SHA-256 e sal de 32 bytes. "
                        "A biblioteca executa o preenchimento e as primitivas RSA.",
                        lambda p: label(p, signed.base64)),
                  Stage("Verificar", f"Aplicar RSA-PSS/SHA-256 à mensagem e à assinatura com a chave pública. {summary}")]
        report = (f"RSA-PSS · {summary}\nMensagem examinada · {message.decode('utf-8')!r}\n"
                  f"SHA-256 · {digest}\nChave de origem · {signer}\nChave de verificação · {verifier}\n"
                  f"Assinatura Base64 · {signed.base64}")
        return Result(summary, stages, report, not valid)
