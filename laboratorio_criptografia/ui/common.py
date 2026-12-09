"""Componentes compartilhados pela janela e pelas trilhas."""
from dataclasses import dataclass, field
import tkinter as tk
from tkinter import font, ttk

BG = "#f3f7f7"
INK = "#16363d"
MUTED = "#436068"
GREEN = "#176a55"
RED = "#9c302b"
LINE = "#d0dfe0"
WHITE = "#ffffff"


@dataclass
class Stage:
    title: str
    detail: str
    draw: object = None
    group: str = ""


@dataclass
class Result:
    text: str
    stages: list[Stage] = field(default_factory=list)
    report: str = ""
    error: bool = False


def configure(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=INK, font="TkDefaultFont")
    style.configure("TButton", padding=(9, 6), bordercolor=LINE)
    style.map("TButton", background=[("active", "#dce9e7")])
    style.configure("Accent.TButton", background=GREEN, foreground=WHITE, bordercolor=GREEN)
    style.map("Accent.TButton", background=[("active", "#125844"), ("disabled", MUTED)])
    style.configure("TEntry", fieldbackground=WHITE, padding=5)
    style.configure("TCombobox", padding=5)
    style.configure("Side.TFrame", background=INK)
    style.configure("Side.TLabel", background=INK, foreground=WHITE)
    style.configure("Side.TButton", background=INK, foreground=WHITE, anchor="w", bordercolor=INK)
    style.map("Side.TButton", background=[("active", "#27515a")])
    style.configure("Selected.Side.TButton", background=GREEN, foreground=WHITE, anchor="w", bordercolor=GREEN)
    style.configure("Title.TLabel", font="LabTitle")
    style.configure("Heading.TLabel", font="LabHeading")
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Error.TLabel", foreground=RED)
    style.configure("Good.TLabel", foreground=GREEN)
    families = {name.casefold(): name for name in font.families(root)}
    root.lab_sans = next((families[name] for name in ("dejavu sans", "nimbus sans l", "helvetica")
                          if name in families), font.nametofont("TkDefaultFont", root).actual("family"))
    root.lab_mono = next((families[name] for name in ("dejavu sans mono", "nimbus mono l", "courier")
                          if name in families), font.nametofont("TkFixedFont", root).actual("family"))
    root.lab_fonts = []
    for name, size, weight in (("LabTitle", 22, "bold"), ("LabHeading", 13, "bold")):
        root.lab_fonts.append(font.Font(root=root, name=name, family=root.lab_sans, size=size, weight=weight))
    set_font(root, 0)


def set_font(root, adjustment):
    for name, family, size in (("TkDefaultFont", root.lab_sans, 11),
                               ("TkTextFont", root.lab_sans, 11),
                               ("TkFixedFont", root.lab_mono, 11),
                               ("LabTitle", root.lab_sans, 22),
                               ("LabHeading", root.lab_sans, 13)):
        font.nametofont(name, root).configure(family=family, size=size + adjustment)
    ttk.Style(root).configure("Treeview", rowheight=27 + adjustment * 2)


def label(parent, value, style=None, margin=(0, 5)):
    widget = ttk.Label(parent, text=value, style=style, justify="left",
                       wraplength=max(100, parent.winfo_width() - 12) if parent.winfo_width() > 1 else 670)
    widget.pack(fill="x", pady=margin)
    parent.bind("<Configure>", lambda e: widget.configure(wraplength=max(100, e.width - 12))
                if widget.winfo_exists() else None, add="+")
    return widget


def table(parent, headings, rows, widths=None, height=7):
    frame = ttk.Frame(parent)
    frame.pack(fill="x", pady=(4, 8))
    ids = [str(i) for i in range(len(headings))]
    tree = ttk.Treeview(frame, columns=ids, show="headings", height=min(height, max(1, len(rows))))
    for index, heading in enumerate(headings):
        tree.heading(ids[index], text=heading)
        tree.column(ids[index], width=(widths or [135] * len(ids))[index], minwidth=52)
    for row in rows:
        tree.insert("", "end", values=row)
    vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    frame.columnconfigure(0, weight=1)
    return tree


def canvas(parent, width, height):
    panel = tk.Canvas(parent, width=width, height=height, bg=BG, highlightthickness=0)
    panel.pack(anchor="w", pady=4)
    return panel


def hex_bytes(value, limit=64):
    suffix = f" … (prévia de {limit} de {len(value)} bytes)" if len(value) > limit else ""
    return (value[:limit].hex(" ").upper() or "∅") + suffix


def words(values):
    return " ".join(f"{item:08x}" for item in values)


class Scroll(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.panel = tk.Canvas(self, background=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.panel.yview)
        self.panel.configure(yscrollcommand=scroll.set)
        self.panel.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.body = ttk.Frame(self.panel, padding=(0, 5, 10, 12))
        self.window = self.panel.create_window(0, 0, anchor="nw", window=self.body)
        self.body.bind("<Configure>", lambda _: self.panel.configure(scrollregion=self.panel.bbox("all")))
        self.panel.bind("<Configure>", lambda e: self.panel.itemconfigure(self.window, width=e.width))

    def wheel(self, event):
        if isinstance(event.widget, (ttk.Treeview, tk.Text, ttk.Combobox)):
            return
        if str(event.widget).startswith(str(self.panel)):
            up = event.num == 4 if event.num in (4, 5) else event.delta > 0
            self.panel.yview_scroll(-3 if up else 3, "units")


class Module:
    """Campos editáveis, resultado copiável e navegação de uma única execução."""
    heading = ""
    description = ""

    def __init__(self, app):
        self.app = app
        self.root = app.root
        self.page = ttk.Frame(app.content, padding=(18, 10, 12, 6))
        self.values = {}
        self.example_values = {}
        self.selectors = set()
        self.action_buttons = []
        self.revision = 0
        self.result = None
        self.visible_stages = []
        self.index = 0
        self.busy = False
        self.editing = False

        top = ttk.Frame(self.page)
        top.pack(fill="x")
        ttk.Label(top, text=self.heading, style="Title.TLabel").pack(side="left")
        self.toggle = ttk.Button(top, text="Recolher entradas", command=self.toggle_inputs)
        self.toggle.pack(side="right")
        self.inputs = ttk.Frame(self.page)
        self.inputs.pack(fill="x", after=top)
        label(self.inputs, self.description, "Muted.TLabel")
        self.fields = ttk.Frame(self.inputs)
        self.fields.pack(fill="x")
        self.actions = ttk.Frame(self.inputs)
        self.actions.pack(fill="x", pady=(4, 4))
        self.action("Exemplo", self.example)
        self.action("Limpar", self.clear)
        self.status = label(self.page, "Carregue um exemplo ou informe os dados.", "Muted.TLabel", (2, 4))
        self.nav = ttk.Frame(self.page)
        self.nav.pack(fill="x")
        self.copy_button = ttk.Button(self.nav, text="Copiar resultado", command=self.copy, state="disabled", width=0)
        self.prev = ttk.Button(self.nav, text="Anterior", command=lambda: self.select(self.index - 1), width=0)
        self.next = ttk.Button(self.nav, text="Próxima", command=lambda: self.select(self.index + 1), width=0)
        self.index_label = ttk.Label(self.nav, width=8)
        self.all_button = ttk.Button(self.nav, text="Tabela", command=self.show_all, width=0)
        for column, widget in enumerate((self.copy_button, self.prev, self.next, self.index_label, self.all_button)):
            widget.grid(row=0, column=column, sticky="w", padx=(0, 4))
        self.groups = ttk.Frame(self.page)
        self.groups.pack(fill="x", pady=(3, 0))
        self.group_picker = ttk.Combobox(self.groups, state="readonly", width=19)
        self.group_picker.bind("<<ComboboxSelected>>", lambda _: self.filter())
        self.stage_picker = ttk.Combobox(self.groups, state="readonly", width=18)
        self.stage_picker.pack(fill="x", side="left", expand=True)
        self.stage_picker.bind("<<ComboboxSelected>>", lambda _: self.select(self.stage_picker.current()))
        self.scroll = Scroll(self.page)
        self.scroll.pack(fill="both", expand=True)
        self.root.bind("<Button-4>", self.scroll.wheel, add="+")
        self.root.bind("<Button-5>", self.scroll.wheel, add="+")
        self.root.bind("<MouseWheel>", self.scroll.wheel, add="+")
        self.build()
        self.example()

    def action(self, title, command, accent=False, parent=None):
        button = ttk.Button(parent or self.actions, text=title, command=command,
                            style="Accent.TButton" if accent else "TButton")
        button.pack(side="left", padx=(0, 4), pady=1)
        self.action_buttons.append(button)
        return button

    def line(self, frame=None):
        row = ttk.Frame(frame or self.fields)
        row.pack(fill="x", pady=2)
        return row

    def field(self, row, key, title, sample="", choices=None, width=11):
        group = ttk.Frame(row)
        group.pack(side="left", fill="x", expand=choices is None, padx=(0, 6))
        ttk.Label(group, text=title).pack(anchor="w")
        variable = tk.StringVar(self.root, value=sample)
        self.values[key] = variable
        self.example_values[key] = sample
        if choices is None:
            widget = ttk.Entry(group, textvariable=variable, width=width)
        else:
            self.selectors.add(key)
            widget = ttk.Combobox(group, textvariable=variable, width=width, values=choices, state="readonly")
        widget.pack(fill="x")
        variable.trace_add("write", lambda *_: self.changed())
        return widget

    def get(self, key):
        return self.values[key].get()

    def put(self, **values):
        self.editing = True
        try:
            for key, value in values.items():
                self.values[key].set(value)
        finally:
            self.editing = False

    def byte_text(self, key, limit):
        value = self.get(key).encode("utf-8")
        if len(value) > limit:
            raise ValueError(f"A entrada aceita até {limit} bytes UTF-8.")
        return value

    def number(self, key, maximum=1_000_000):
        value = self.get(key).strip()
        if not (1 <= len(value) <= 10 and value.isascii() and value.isdecimal()):
            raise ValueError(f"Informe um inteiro não negativo de até {maximum} no campo {key}.")
        value = int(value)
        if value > maximum:
            raise ValueError(f"O campo {key} aceita até {maximum}.")
        return value

    def changed(self):
        if not self.editing:
            self.invalidate("Entradas alteradas. Execute a operação para atualizar a trilha.")

    def invalidate(self, message):
        self.revision += 1
        self.publish(None, message)

    def example(self):
        self.put(**self.example_values)
        self.reset()
        self.invalidate("Exemplo carregado. Escolha uma operação.")

    def clear(self):
        self.put(**{key: "" for key in self.values if key not in self.selectors})
        self.reset()
        self.invalidate("Entradas limpas.")

    def reset(self):
        pass

    def toggle_inputs(self):
        if self.inputs.winfo_manager():
            self.inputs.pack_forget()
            self.toggle.configure(text="Mostrar entradas")
        else:
            self.inputs.pack(fill="x", after=self.toggle.master)
            self.toggle.configure(text="Recolher entradas")

    def run(self, operation):
        try:
            self.publish(operation())
        except ValueError as error:
            self.publish(Result(str(error), error=True))

    def worker(self, task, finish=lambda result: result):
        if self.busy:
            return
        self.busy = True
        buttons = [widget for widget in self.action_buttons
                   if widget.cget("text") not in ("Exemplo", "Limpar")]
        for button in buttons:
            button.state(["disabled"])
        self.invalidate("Processando…")
        revision = self.revision
        future = self.app.pool.submit(task)

        def poll():
            if not future.done():
                self.root.after(40, poll)
                return
            self.busy = False
            for button in buttons:
                button.state(["!disabled"])
            if self.revision == revision:
                self.run(lambda: finish(future.result()))
        self.root.after(40, poll)

    def publish(self, result, message=""):
        self.result = result
        text = message if result is None else result.text
        display = text if len(text) <= 145 else text[:142] + "… (prévia)"
        self.status.configure(text=display, style="Error.TLabel" if result and result.error else
                              "Good.TLabel" if result else "Muted.TLabel")
        self.copy_button.configure(state="normal" if result else "disabled")
        names = list(dict.fromkeys(stage.group for stage in result.stages if stage.group)) if result else []
        self.group_picker.pack_forget()
        if names:
            self.group_picker.configure(values=("Todas as etapas", *names))
            self.group_picker.current(0)
            self.group_picker.pack(side="left", before=self.stage_picker, padx=(0, 5))
        self.filter()

    def filter(self):
        name = self.group_picker.get() if self.group_picker.winfo_manager() else ""
        self.visible_stages = [stage for stage in self.result.stages
                               if name in ("", "Todas as etapas", stage.group)] if self.result else []
        labels = [f"{i + 1}. {step.title}" for i, step in enumerate(self.visible_stages)]
        self.stage_picker.configure(values=labels, state="readonly" if labels else "disabled")
        self.stage_picker.set("")
        self.select(0)

    def copy(self):
        if self.result:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.result.report or self.result.text)

    def clean_body(self):
        body = self.scroll.body
        body.unbind("<Configure>")
        body.bind("<Configure>", lambda _: self.scroll.panel.configure(scrollregion=self.scroll.panel.bbox("all")))
        for child in body.winfo_children():
            child.destroy()
        self.scroll.panel.yview_moveto(0)
        return body

    def select(self, index):
        length = len(self.visible_stages)
        self.index = min(max(index, 0), max(0, length - 1))
        self.index_label.configure(text=f"{self.index + 1} / {length}" if length else "0 / 0")
        self.prev.configure(state="normal" if self.index > 0 else "disabled")
        self.next.configure(state="normal" if self.index + 1 < length else "disabled")
        self.all_button.configure(state="normal" if length else "disabled")
        body = self.clean_body()
        if not length:
            return
        self.stage_picker.current(self.index)
        stage = self.visible_stages[self.index]
        label(body, stage.title, "Heading.TLabel")
        label(body, stage.detail)
        if stage.draw:
            stage.draw(body)

    def show_all(self):
        if not self.visible_stages:
            return
        body = self.clean_body()
        label(body, "Etapas da execução", "Heading.TLabel")
        label(body, "Selecione uma linha com duplo clique para abrir sua visualização.")
        # A tabela é um índice com prévias. O detalhe mantém a descrição completa.
        tree = table(body, ("Etapa", "Operação", "Entrada e saída · prévia"),
                     [(i + 1, stage.title, " ".join(stage.detail.split())[:210])
                      for i, stage in enumerate(self.visible_stages)], (65, 225, 480), height=11)
        tree.bind("<Double-1>", lambda _: self.select(tree.index(tree.selection()[0])) if tree.selection() else None)

    def build(self):
        raise NotImplementedError
