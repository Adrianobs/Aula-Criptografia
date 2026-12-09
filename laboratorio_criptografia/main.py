"""Ponto de entrada do Laboratório de Criptografia."""
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import ttk

from ui.aes_page import AESPage
from ui.classic_pages import CaesarPage, RSAPage
from ui.common import configure, set_font
from ui.lsb_page import LSBPage
from ui.sha_page import SHAPage
from ui.sign_page import SignaturePage


class Application:
    def __init__(self, root):
        self.root = root
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.font_adjustment = 0
        self.fullscreen = False
        root.title("Laboratório de Criptografia")
        root.minsize(960, 620)
        root.geometry(f"{min(1180, root.winfo_screenwidth() - 20)}x{min(720, root.winfo_screenheight() - 45)}")
        configure(root)
        sidebar = ttk.Frame(root, style="Side.TFrame", padding=(10, 17, 10, 12))
        sidebar.pack(side="left", fill="y")
        ttk.Label(sidebar, text="Laboratório de\nCriptografia", style="Side.TLabel",
                  font="LabHeading", justify="left").pack(anchor="w", pady=(2, 19))
        self.content = ttk.Frame(root)
        self.content.pack(side="left", fill="both", expand=True)
        self.pages, self.buttons = {}, {}
        modules = (("César", CaesarPage), ("AES", AESPage), ("RSA", RSAPage), ("SHA-256", SHAPage),
                   ("Assinatura digital", SignaturePage), ("Esteganografia LSB", LSBPage))
        for name, page in modules:
            self.pages[name] = page(self)
            button = ttk.Button(sidebar, text=name, style="Side.TButton", command=lambda n=name: self.show(n))
            button.pack(fill="x", pady=(0, 5))
            self.buttons[name] = button
        bottom = ttk.Frame(sidebar, style="Side.TFrame")
        bottom.pack(side="bottom", fill="x")
        ttk.Button(bottom, text="Tela cheia · F11", command=self.toggle_fullscreen).pack(fill="x", pady=(0, 5))
        sizes = ttk.Frame(bottom, style="Side.TFrame")
        sizes.pack(fill="x")
        for title, delta in (("A−", -1), ("A+", 1)):
            ttk.Button(sizes, text=title, width=3, command=lambda d=delta: self.scale(d)).pack(side="left", padx=(0, 4))
        self.current = None
        self.show("César")
        root.bind("<F2>", lambda _: self.current.example())
        root.bind("<F11>", lambda _: self.toggle_fullscreen())
        root.bind("<Escape>", lambda _: self.toggle_fullscreen() if self.fullscreen else None)
        root.bind("<Control-plus>", lambda _: self.scale(1))
        root.bind("<Control-minus>", lambda _: self.scale(-1))
        root.protocol("WM_DELETE_WINDOW", self.close)

    def show(self, name):
        if self.current:
            self.current.page.pack_forget()
        for key, button in self.buttons.items():
            button.configure(style="Selected.Side.TButton" if name == key else "Side.TButton")
        self.current = self.pages[name]
        self.current.page.pack(fill="both", expand=True)

    def scale(self, change):
        self.font_adjustment = min(3, max(0, self.font_adjustment + change))
        set_font(self.root, self.font_adjustment)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def main():
    try:
        root = tk.Tk()
    except tk.TclError as error:
        raise SystemExit(f"Não foi possível abrir a janela Tk. Execute em uma sessão gráfica.\n{error}") from None
    Application(root)
    root.mainloop()


if __name__ == "__main__":
    main()
