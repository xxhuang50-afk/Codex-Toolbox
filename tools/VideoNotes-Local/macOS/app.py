import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from engine import MODEL, prepare_model, process
from i18n import ASR_MODES, REPORT_LANGS, UI_LANGS, tr


def app_version():
    directory = Path(__file__).resolve().parent
    if not getattr(sys, "frozen", False):
        directory = directory.parent
    return (directory / "VERSION").read_text(encoding="ascii").strip()


VERSION = app_version()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"VideoNotes Local {VERSION} · macOS")
        self.geometry(
            f"{min(1000, self.winfo_screenwidth() - 40)}x{min(840, self.winfo_screenheight() - 90)}"
        )
        self.minsize(760, 580)
        self.configure(bg="#f2f5f9")
        self.q = queue.Queue()
        self.stop = threading.Event()
        self.result = None
        self.busy = False
        self.history = []
        self.ui = tk.StringVar(value="简体中文")
        self.asr = tk.StringVar(value=next(iter(ASR_MODES)))
        self.source = tk.StringVar()
        self.source.trace_add("write", lambda *_: self.online.set(False))
        self.output = tk.StringVar(value=str(Path.home() / "Documents" / "VideoNotes"))
        self.model_dir = tk.StringVar(value=str(MODEL))
        self.device = tk.StringVar(value="cpu")
        self.summary = tk.StringVar(value="extract")
        self.model = tk.StringVar(value="qwen3:4b")
        self.report = tk.StringVar(value="简体中文")
        self.force = tk.BooleanVar()
        self.words = tk.BooleanVar()
        self.online = tk.BooleanVar()
        self.correct = tk.BooleanVar()
        self.status = tk.StringVar(value=self.t("ready"))
        self.build()
        self.after(100, self.poll)

    def t(self, key):
        return tr(UI_LANGS[self.ui.get()], key)

    def build(self):
        for x in self.winfo_children():
            x.destroy()
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=("Helvetica Neue", 10))
        style.configure("TFrame", background="#f2f5f9")
        style.configure("Card.TFrame", background="white")
        style.configure("TLabel", background="#f2f5f9", foreground="#182b3b")
        style.configure("Card.TLabel", background="white")
        style.configure("TCheckbutton", background="white")
        style.configure("TRadiobutton", background="white")
        style.configure(
            "Go.TButton", background="#176c68", foreground="white", padding=(14, 7)
        )
        header = tk.Frame(self, bg="#102c3b")
        header.pack(fill="x")
        tk.Label(
            header,
            text=f"VideoNotes Local   /   {VERSION} · macOS",
            font=("Helvetica Neue", 22, "bold"),
            bg="#102c3b",
            fg="white",
        ).pack(anchor="w", padx=20, pady=(12, 0))
        tk.Label(header, text=self.t("tagline"), bg="#102c3b", fg="#c6e0df").pack(
            anchor="w", padx=20, pady=(3, 12)
        )
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        canvas = tk.Canvas(body, highlightthickness=0, bg="#f2f5f9")
        scroll = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        wrap = ttk.Frame(canvas, padding=(16, 10))
        panel = canvas.create_window((0, 0), window=wrap, anchor="nw")

        def layout(event):
            canvas.itemconfigure(
                panel,
                width=canvas.winfo_width(),
                height=max(canvas.winfo_height(), wrap.winfo_reqheight()),
            )
            canvas.configure(scrollregion=canvas.bbox("all"))

        canvas.bind("<Configure>", layout)
        wrap.bind("<Configure>", layout)
        self.bind(
            "<MouseWheel>",
            lambda event: (
                canvas.yview_scroll(-event.delta, "units")
                if event.widget.winfo_class() not in ("Text", "TCombobox")
                else None
            ),
        )
        topline = ttk.Frame(wrap)
        topline.pack(fill="x")
        ttk.Label(topline, text=self.t("ui")).pack(side="left")
        self.lang_ui = ttk.Combobox(
            topline,
            textvariable=self.ui,
            values=list(UI_LANGS),
            state="readonly",
            width=17,
        )
        self.lang_ui.pack(side="left", padx=8)
        self.lang_ui.bind("<<ComboboxSelected>>", self.switch_language)
        ttk.Label(topline, text=self.t("tip"), foreground="#64748b").pack(
            side="left", padx=10
        )
        card = ttk.Frame(wrap, style="Card.TFrame", padding=10)
        card.pack(fill="x", pady=8)
        card.columnconfigure(1, weight=1)

        def row(key, var, r, action, bkey):
            ttk.Label(card, text=self.t(key), style="Card.TLabel").grid(
                row=r, column=0, sticky="w", padx=(0, 10), pady=4
            )
            ttk.Entry(card, textvariable=var).grid(row=r, column=1, sticky="ew", pady=4)
            ttk.Button(card, text=self.t(bkey), command=action).grid(
                row=r, column=2, padx=(8, 0)
            )

        row("source", self.source, 0, self.browse, "browse")
        row("output", self.output, 1, lambda: self.choose_dir(self.output), "folder")
        row(
            "modelpath",
            self.model_dir,
            2,
            lambda: self.choose_dir(self.model_dir),
            "folder",
        )
        self.dl = ttk.Button(card, text=self.t("download"), command=self.download)
        self.dl.grid(row=3, column=1, sticky="w", pady=4)
        for i, (k, v) in enumerate(
            [
                ("allow", self.online),
                ("force", self.force),
                ("words", self.words),
                ("correct", self.correct),
            ],
            4,
        ):
            ttk.Checkbutton(card, text=self.t(k), variable=v).grid(
                row=i, column=0, columnspan=3, sticky="w", pady=2
            )
        opts = ttk.Frame(wrap, style="Card.TFrame", padding=10)
        opts.pack(fill="x")

        def combo(key, var, values, r, c, w):
            ttk.Label(opts, text=self.t(key), style="Card.TLabel").grid(
                row=r, column=c, sticky="w", pady=4
            )
            ttk.Combobox(
                opts, textvariable=var, values=values, state="readonly", width=w
            ).grid(row=r, column=c + 1, sticky="w", padx=(7, 16), pady=4)

        combo("recognition", self.asr, list(ASR_MODES), 0, 0, 28)
        combo("device", self.device, ["cpu"], 0, 2, 9)
        combo("report", self.report, list(REPORT_LANGS), 1, 0, 20)
        ttk.Label(opts, text=self.t("model"), style="Card.TLabel").grid(
            row=1, column=2, sticky="w"
        )
        ttk.Entry(opts, textvariable=self.model, width=20).grid(
            row=1, column=3, sticky="w", padx=7
        )
        ttk.Label(opts, text=self.t("summary"), style="Card.TLabel").grid(
            row=2, column=0, sticky="w", pady=4
        )
        radios = ttk.Frame(opts, style="Card.TFrame")
        radios.grid(row=2, column=1, columnspan=3, sticky="w")
        for name in ("extract", "ollama", "none"):
            ttk.Radiobutton(
                radios, text=self.t(name), variable=self.summary, value=name
            ).pack(side="left", padx=(0, 12))
        bar = ttk.Frame(wrap)
        bar.pack(fill="x", pady=10)
        self.go = ttk.Button(
            bar, text=self.t("start"), style="Go.TButton", command=self.start
        )
        self.go.pack(side="left")
        self.cancel = ttk.Button(
            bar, text=self.t("cancel"), state="disabled", command=self.stop.set
        )
        self.cancel.pack(side="left", padx=8)
        self.open = ttk.Button(
            bar,
            text=self.t("open"),
            state="normal" if self.result else "disabled",
            command=self.open_result,
        )
        self.open.pack(side="left")
        self.copy = ttk.Button(
            bar,
            text=self.t("copy"),
            state="normal" if self.result else "disabled",
            command=self.copy_prompt,
        )
        self.copy.pack(side="left", padx=8)
        ttk.Label(bar, textvariable=self.status).pack(side="right")
        self.progress = ttk.Progressbar(wrap, mode="indeterminate")
        self.progress.pack(fill="x")
        console = ttk.Frame(wrap, style="Card.TFrame", padding=8)
        console.pack(fill="both", expand=True, pady=(8, 0))
        ttk.Label(console, text=self.t("progress"), style="Card.TLabel").pack(
            anchor="w"
        )
        self.log = tk.Text(
            console,
            wrap="word",
            height=7,
            bg="#fff",
            fg="#20384a",
            font=("Menlo", 10),
            relief="flat",
        )
        self.log.pack(fill="both", expand=True, pady=(5, 0))
        self.log.insert("end", "\n".join(self.history))
        self.log.configure(state="disabled")

    def switch_language(self, event=None):
        self.status.set(self.t("done" if self.result else "ready"))
        self.report.set(self.ui.get())
        self.build()

    def browse(self):
        f = filedialog.askopenfilename(
            filetypes=[
                (
                    "Media/subtitles",
                    "*.mp4 *.mkv *.webm *.mov *.avi *.m4v *.mpeg *.mpg *.mp3 *.wav *.m4a *.aac *.flac *.ogg *.opus *.wma *.srt *.vtt *.json *.json3 *.txt".split(),
                ),
                ("All files", "*.*"),
            ]
        )
        if f:
            self.source.set(f)
            self.online.set(False)

    def choose_dir(self, var):
        p = filedialog.askdirectory()
        if p:
            var.set(p)

    def append(self, t):
        self.history.append(str(t))
        self.log.configure(state="normal")
        self.log.insert("end", str(t) + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def begin(self):
        self.busy = True
        self.stop.clear()
        for b in (self.go, self.dl, self.open, self.copy):
            b.configure(state="disabled")
        self.cancel.configure(state="normal")
        self.lang_ui.configure(state="disabled")
        self.status.set(self.t("working"))
        self.progress.start(12)

    def spawn(self, work, kind):
        def task():
            try:
                self.q.put((kind, work()))
            except Exception as e:
                self.q.put(("error", str(e)))

        threading.Thread(target=task, daemon=True).start()

    def download(self):
        if not self.model_dir.get().strip():
            return
        if not messagebox.askyesno("Whisper", self.t("confirm")):
            return
        folders = self.model_dir.get()
        self.begin()
        self.cancel.configure(state="disabled")
        self.spawn(
            lambda: prepare_model(folders, lambda s: self.q.put(("log", s))),
            "model_done",
        )

    def start(self):
        source = self.source.get().strip()
        if not source:
            messagebox.showinfo("VideoNotes", self.t("missing"))
            return
        if source.lower().startswith(("http://", "https://")) and not self.online.get():
            messagebox.showinfo("VideoNotes", self.t("neednet"))
            return
        if not self.output.get().strip():
            return
        self.result = None
        self.begin()
        lang, script = ASR_MODES[self.asr.get()]
        args = (
            source,
            self.output.get(),
            lang,
            self.device.get(),
            self.force.get(),
            self.words.get(),
            self.summary.get(),
            self.model.get(),
            lambda s: self.q.put(("log", s)),
            self.stop,
            self.online.get(),
            self.correct.get(),
            script,
            REPORT_LANGS[self.report.get()],
            self.model_dir.get(),
        )
        self.online.set(False)
        self.spawn(lambda: process(*args), "done")

    def poll(self):
        try:
            while True:
                k, v = self.q.get_nowait()
                if k == "log":
                    self.append(v)
                    continue
                self.busy = False
                self.progress.stop()
                self.go.configure(state="normal")
                self.dl.configure(state="normal")
                self.cancel.configure(state="disabled")
                self.lang_ui.configure(state="readonly")
                if k == "done":
                    self.result = v
                    self.status.set(self.t("done"))
                    self.open.configure(state="normal")
                    self.copy.configure(state="normal")
                elif k == "model_done":
                    self.status.set(self.t("ready"))
                else:
                    self.status.set(self.t("error"))
                    self.append(v)
                    messagebox.showwarning("VideoNotes", v)
                if self.result:
                    self.open.configure(state="normal")
                    self.copy.configure(state="normal")
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def open_result(self):
        if self.result:
            if os.name == "nt":
                os.startfile(self.result)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(self.result)])
            else:
                subprocess.Popen(["xdg-open", str(self.result)])

    def copy_prompt(self):
        if self.result:
            self.clipboard_clear()
            self.clipboard_append(
                (self.result / "GPT_prompt.txt").read_text(encoding="utf-8-sig")
            )
            self.append(self.t("copied"))


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    if getattr(sys, "frozen", False):
        import certifi
        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf8")
    if "--self-test" in sys.argv:
        from smoke_test import run_test

        sys.exit(run_test(App, sys.argv[1:]))
    App().mainloop()
