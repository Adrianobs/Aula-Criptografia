"""Teste de integração da janela em display real ou virtual."""
import os
from pathlib import Path
import tempfile
import time
import tkinter as tk
from tkinter import ttk
import unittest

from main import Application
from ui.aes_page import KEY
from ui.lsb_page import EXAMPLE


@unittest.skipUnless(os.environ.get("DISPLAY"), "Display X11 indisponível.")
class TestWindow(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.errors = []
        self.root.report_callback_exception = lambda cls, value, tb: self.errors.append(f"{cls.__name__}: {value}")
        self.app = Application(self.root)
        self.root.update()

    def tearDown(self):
        self.app.close()
        self.assertEqual(self.errors, [])

    def show(self, module):
        self.app.buttons[module].invoke()
        self.root.update()
        self.assertTrue(self.app.current.page.winfo_ismapped())
        return self.app.current

    def wait_for_result(self, page):
        deadline = time.monotonic() + 9
        while page.busy and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.02)
        self.assertFalse(page.busy)
        self.assertIsNotNone(page.result)

    def test_all_examples_and_navigation(self):
        results = [
            ("César", ("Cifrar",), "LUJVUAYV"),
            ("AES", ("Cifrar",), "4b4eb939ef20094072e99c60192e1878"),
            ("RSA", ("Cifrar e recuperar",), "M recuperado = 4"),
            ("SHA-256", ("Calcular e comparar",), "54,6875%"),
            ("Assinatura digital", ("Assinar",), "σ = 16"),
            ("Esteganografia LSB", ("Inserir",), "bytes inseridos"),
        ]
        for module, labels, expected in results:
            with self.subTest(module=module):
                page = self.show(module)
                page.example()
                for title in labels:
                    self.action(page, title)
                self.wait_for_result(page)
                self.assertIn(expected, page.result.text)
                page.next.invoke()
                self.root.update()
                self.assertGreater(page.index, 0)
                page.prev.invoke()
                self.assertEqual(page.index, 0)
                page.all_button.invoke()
                self.root.update()
                self.assertTrue(any(isinstance(w, ttk.Treeview) for w in descendants(page.scroll.body)))
                page.stage_picker.current(len(page.visible_stages) - 1)
                page.stage_picker.event_generate("<<ComboboxSelected>>")
                self.root.update()
                self.assertEqual(page.index, len(page.visible_stages) - 1)
                page.copy_button.invoke()
                self.assertIn(expected, self.root.clipboard_get())
                next(iter(page.values.values())).set("entrada editada")
                self.assertIsNone(page.result)
                self.assertIn("alteradas", page.status.cget("text"))

    def test_practical_flows(self):
        aes = self.show("AES")
        aes.values["modo"].set("AES-GCM")
        self.action(aes, "Cifrar")
        packet = aes.package
        aes.values["chave"].set("f" * 32)
        self.action(aes, "Decifrar")
        self.assertTrue(aes.result.error)
        self.assertIs(aes.package, packet)
        aes.values["chave"].set(KEY)
        self.action(aes, "Decifrar")
        self.assertIn("SENHA", aes.result.text)

        signing = self.show("Assinatura digital")
        signing.values["modo"].set("RSA-PSS")
        self.action(signing, "Gerar par RSA")
        self.wait_for_result(signing)
        self.action(signing, "Assinar")
        self.wait_for_result(signing)
        signed = signing.signed
        self.assertIn("conferida", signing.result.text)
        message = signing.get("mensagem")
        signing.values["mensagem"].set(message + "!")
        self.action(signing, "Verificar")
        self.wait_for_result(signing)
        self.assertTrue(signing.result.error)
        signing.values["mensagem"].set(message)
        signing.values["publica"].set("Outra chave")
        self.action(signing, "Verificar")
        self.wait_for_result(signing)
        self.assertTrue(signing.result.error)
        self.assertIs(signing.signed, signed)
        signing.values["publica"].set("Do signatário")
        self.action(signing, "Verificar")
        self.wait_for_result(signing)
        self.assertEqual(signing.result.text, "Assinatura válida.")

        hiding = self.show("Esteganografia LSB")
        hiding.open_image(str(EXAMPLE))
        self.wait_for_result(hiding)
        self.action(hiding, "Inserir")
        self.wait_for_result(hiding)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "teste.png"
            hiding.save_to(str(output))
            self.wait_for_result(hiding)
            self.assertTrue(output.is_file())
            hiding.extract_file(str(output))
            self.wait_for_result(hiding)
            self.assertIn(hiding.get("mensagem"), hiding.result.text)
            jpeg = Path(directory) / "teste.jpg"
            hiding.jpeg_to(str(jpeg))
            self.wait_for_result(hiding)
            self.assertTrue(jpeg.is_file())
            self.assertTrue(hiding.result.stages)
            self.assertIn("JPEG", hiding.result.stages[0].detail)

    def test_projection_layout(self):
        for size in ("1366x768", "1024x768"):
            self.root.geometry(size)
            for increment in (0, 3):
                self.app.scale(increment - self.app.font_adjustment)
                for module in self.app.pages:
                    with self.subTest(size=size, font=increment, module=module):
                        page = self.show(module)
                        self.root.update()
                        for widget in page.action_buttons:
                            if widget.winfo_manager():
                                self.assertTrue(widget.winfo_ismapped(), widget.cget("text"))
                        for widget in (page.copy_button, page.prev, page.next, page.stage_picker, page.all_button):
                            self.assertTrue(widget.winfo_ismapped(), str(widget))
                        self.assertGreater(page.scroll.panel.winfo_height(), 100)
                        self.assertGreaterEqual(page.page.winfo_width(), 715)
                        page.toggle_inputs()
                        self.root.update()
                        self.assertFalse(page.inputs.winfo_ismapped())
                        page.toggle_inputs()
                        self.root.update()

    @staticmethod
    def action(page, title):
        button = next(button for button in page.action_buttons if button.cget("text") == title)
        button.invoke()


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)
