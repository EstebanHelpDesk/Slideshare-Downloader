#!/usr/bin/env python3
"""
Interfaz gráfica de la herramienta de descarga de SlideShare

Permite ejecutar los dos pasos (extraer URLs y descargar presentaciones) desde una
ventana, sin escribir comandos. Internamente ejecuta 1_get_urls.py y 2_download_slide.py
y muestra su salida en tiempo real.

Uso:
    python gui.py
"""

import importlib.util
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
URL_DIR = os.path.join(BASE_DIR, "output_url")
FILES_DIR = os.path.join(BASE_DIR, "output_files")


def load_constants():
    """Carga constants.py directamente (sin importar selenium) para obtener las categorías."""
    path = os.path.join(BASE_DIR, "slideshare_scraper", "constants.py")
    spec = importlib.util.spec_from_file_location("ss_constants", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def missing_dependencies():
    """Devuelve la lista de dependencias que no están instaladas."""
    modules = {"selenium": "selenium", "webdriver_manager": "webdriver-manager",
               "requests": "requests", "PIL": "Pillow"}
    return [pkg for mod, pkg in modules.items() if importlib.util.find_spec(mod) is None]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Descargador de SlideShare")
        self.geometry("860x680")
        self.minsize(760, 560)

        consts = load_constants()
        self.categories = ["all"] + list(consts.SUPPORTED_CATEGORIES)
        self.sections = ["all"] + list(consts.SUPPORTED_SECTIONS)

        self.process = None
        self.output_queue = queue.Queue()
        self.pending_steps = []

        self._build_ui()
        self.after(100, self._poll_output)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        missing = missing_dependencies()
        if missing:
            self._log(f"⚠️  Faltan dependencias: {', '.join(missing)}\n"
                      "   Pulse «Instalar dependencias» antes de empezar.\n\n")

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        pad = {"padx": 6, "pady": 4}
        main = ttk.Frame(self, padding=8)
        main.pack(fill="both", expand=True)

        # --- Paso 1 ---
        step1 = ttk.LabelFrame(main, text="Paso 1: extraer URLs de SlideShare", padding=8)
        step1.pack(fill="x")

        self.category = tk.StringVar(value="business")
        self.section = tk.StringVar(value="featured")
        self.num = tk.IntVar(value=10)
        self.parallel1 = tk.IntVar(value=3)

        ttk.Label(step1, text="Categoría:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Combobox(step1, textvariable=self.category, values=self.categories,
                     state="readonly", width=32).grid(row=0, column=1, sticky="w", **pad)
        ttk.Label(step1, text="Sección:").grid(row=0, column=2, sticky="w", **pad)
        ttk.Combobox(step1, textvariable=self.section, values=self.sections,
                     state="readonly", width=12).grid(row=0, column=3, sticky="w", **pad)

        ttk.Label(step1, text="Cantidad:").grid(row=1, column=0, sticky="w", **pad)
        ttk.Spinbox(step1, from_=1, to=1000, textvariable=self.num, width=8).grid(
            row=1, column=1, sticky="w", **pad)
        ttk.Label(step1, text="Ventanas en paralelo:").grid(row=1, column=2, sticky="w", **pad)
        ttk.Spinbox(step1, from_=1, to=10, textvariable=self.parallel1, width=6).grid(
            row=1, column=3, sticky="w", **pad)
        ttk.Label(step1, text="(solo se usa con «all»)", foreground="gray").grid(
            row=1, column=4, sticky="w")

        # --- Paso 2 ---
        step2 = ttk.LabelFrame(main, text="Paso 2: descargar presentaciones", padding=8)
        step2.pack(fill="x", pady=(8, 0))

        self.source = tk.StringVar(value="latest")
        self.folder = tk.StringVar()
        self.csv_file = tk.StringVar()
        self.filter_category = tk.BooleanVar(value=True)
        self.delay = tk.DoubleVar(value=1.0)
        self.retries = tk.IntVar(value=3)
        self.parallel2 = tk.IntVar(value=1)

        ttk.Radiobutton(step2, text="Lo más reciente", variable=self.source,
                        value="latest", command=self._update_source).grid(
            row=0, column=0, sticky="w", **pad)
        ttk.Checkbutton(step2, text="Solo la categoría y sección del paso 1",
                        variable=self.filter_category).grid(
            row=0, column=1, columnspan=3, sticky="w", **pad)

        ttk.Radiobutton(step2, text="Carpeta:", variable=self.source,
                        value="folder", command=self._update_source).grid(
            row=1, column=0, sticky="w", **pad)
        self.folder_combo = ttk.Combobox(step2, textvariable=self.folder, state="disabled", width=70)
        self.folder_combo.grid(row=1, column=1, columnspan=3, sticky="we", **pad)
        ttk.Button(step2, text="↻", width=3, command=self._refresh_folders).grid(
            row=1, column=4, **pad)

        ttk.Radiobutton(step2, text="Archivo CSV:", variable=self.source,
                        value="csv", command=self._update_source).grid(
            row=2, column=0, sticky="w", **pad)
        self.csv_entry = ttk.Entry(step2, textvariable=self.csv_file, state="disabled", width=72)
        self.csv_entry.grid(row=2, column=1, columnspan=3, sticky="we", **pad)
        self.csv_button = ttk.Button(step2, text="…", width=3, command=self._choose_csv,
                                     state="disabled")
        self.csv_button.grid(row=2, column=4, **pad)

        opts = ttk.Frame(step2)
        opts.grid(row=3, column=0, columnspan=5, sticky="w")
        ttk.Label(opts, text="Pausa entre imágenes (s):").pack(side="left", **pad)
        ttk.Spinbox(opts, from_=0, to=10, increment=0.5, textvariable=self.delay,
                    width=6).pack(side="left")
        ttk.Label(opts, text="Reintentos:").pack(side="left", **pad)
        ttk.Spinbox(opts, from_=1, to=10, textvariable=self.retries, width=5).pack(side="left")
        ttk.Label(opts, text="Hilos en paralelo:").pack(side="left", **pad)
        ttk.Spinbox(opts, from_=1, to=5, textvariable=self.parallel2, width=5).pack(side="left")
        step2.columnconfigure(1, weight=1)

        # --- Opciones generales y botones ---
        general = ttk.Frame(main)
        general.pack(fill="x", pady=(8, 0))
        self.headless = tk.BooleanVar(value=True)
        ttk.Checkbutton(general, text="Ocultar el navegador (modo headless)",
                        variable=self.headless).pack(side="left")

        buttons = ttk.Frame(main)
        buttons.pack(fill="x", pady=8)
        self.run_buttons = [
            ttk.Button(buttons, text="▶ Ejecutar paso 1", command=lambda: self._start(["1"])),
            ttk.Button(buttons, text="▶ Ejecutar paso 2", command=lambda: self._start(["2"])),
            ttk.Button(buttons, text="▶▶ Ejecutar ambos", command=lambda: self._start(["1", "2"])),
            ttk.Button(buttons, text="Instalar dependencias", command=lambda: self._start(["pip"])),
        ]
        for b in self.run_buttons:
            b.pack(side="left", padx=(0, 6))
        self.stop_button = ttk.Button(buttons, text="■ Detener", command=self._stop, state="disabled")
        self.stop_button.pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="📁 Abrir descargas",
                   command=self._open_downloads).pack(side="right")

        # --- Salida ---
        out = ttk.LabelFrame(main, text="Progreso", padding=4)
        out.pack(fill="both", expand=True)
        self.text = tk.Text(out, wrap="word", height=12, state="disabled",
                            font=("Consolas", 9))
        scroll = ttk.Scrollbar(out, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.status = tk.StringVar(value="Listo")
        ttk.Label(main, textvariable=self.status, anchor="w").pack(fill="x")

        self._refresh_folders()

    # ------------------------------------------------------------ helpers
    def _update_source(self):
        src = self.source.get()
        self.folder_combo.configure(state="readonly" if src == "folder" else "disabled")
        self.csv_entry.configure(state="normal" if src == "csv" else "disabled")
        self.csv_button.configure(state="normal" if src == "csv" else "disabled")

    def _refresh_folders(self):
        folders = []
        if os.path.isdir(URL_DIR):
            folders = sorted((d for d in os.listdir(URL_DIR)
                              if os.path.isdir(os.path.join(URL_DIR, d))), reverse=True)
        self.folder_combo.configure(values=folders)
        if folders and self.folder.get() not in folders:
            self.folder.set(folders[0])

    def _choose_csv(self):
        path = filedialog.askopenfilename(
            title="Elegir archivo CSV", filetypes=[("CSV", "*.csv")],
            initialdir=URL_DIR if os.path.isdir(URL_DIR) else BASE_DIR)
        if path:
            self.csv_file.set(path)

    def _open_downloads(self):
        os.makedirs(FILES_DIR, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(FILES_DIR)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", FILES_DIR])
        else:
            subprocess.Popen(["xdg-open", FILES_DIR])

    def _log(self, text):
        self.text.configure(state="normal")
        self.text.insert("end", text)
        self.text.see("end")
        self.text.configure(state="disabled")

    # ------------------------------------------------------ command build
    def _build_command(self, step):
        py = [sys.executable, "-u"]
        if step == "pip":
            return py + ["-m", "pip", "install", "-r", "requirements.txt"]
        if step == "1":
            cmd = py + ["1_get_urls.py", "-c", self.category.get(), "-s", self.section.get(),
                        "-n", str(self.num.get()), "-p", str(self.parallel1.get())]
        else:
            cmd = py + ["2_download_slide.py"]
            src = self.source.get()
            if src == "latest":
                cmd.append("--from-latest")
                if self.filter_category.get():
                    if self.category.get() != "all":
                        cmd += ["-c", self.category.get()]
                    if self.section.get() != "all":
                        cmd += ["-s", self.section.get()]
            elif src == "folder":
                if not self.folder.get():
                    raise ValueError("Elija una carpeta (ejecute primero el paso 1).")
                cmd += ["--folder", self.folder.get()]
            else:
                if not self.csv_file.get():
                    raise ValueError("Elija un archivo CSV.")
                cmd += ["--csv-file", self.csv_file.get()]
            cmd += ["-d", str(self.delay.get()), "-r", str(self.retries.get()),
                    "-p", str(self.parallel2.get())]
        if self.headless.get():
            cmd.append("--headless")
        return cmd

    # ------------------------------------------------------------ running
    def _start(self, steps):
        if self.process:
            return
        if any(s in ("1", "2") for s in steps) and missing_dependencies():
            if not messagebox.askyesno(
                    "Faltan dependencias",
                    "Faltan paquetes necesarios. ¿Instalarlos ahora?"):
                return
            steps = ["pip"] + steps
        self.pending_steps = list(steps)
        self._set_running(True)
        self._run_next()

    def _run_next(self):
        if not self.pending_steps:
            self._set_running(False)
            self.status.set("Listo")
            self._refresh_folders()
            return
        step = self.pending_steps.pop(0)
        try:
            cmd = self._build_command(step)
        except (ValueError, tk.TclError) as e:
            messagebox.showerror("Revise los datos", str(e))
            self.pending_steps = []
            self._set_running(False)
            return

        names = {"1": "Paso 1: extrayendo URLs", "2": "Paso 2: descargando presentaciones",
                 "pip": "Instalando dependencias"}
        self.status.set(names[step] + "...")
        shown = " ".join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd))
        self._log(f"\n===== {names[step]} =====\n$ {shown}\n")

        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self.process = subprocess.Popen(
            cmd, cwd=BASE_DIR, env=env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=flags)
        # Si el paso 1 pregunta si reintentar tareas fallidas, se responde «no» automáticamente
        try:
            self.process.stdin.write(b"n\n")
            self.process.stdin.close()
        except OSError:
            pass
        threading.Thread(target=self._reader, args=(self.process,), daemon=True).start()

    def _reader(self, proc):
        for raw in iter(proc.stdout.readline, b""):
            self.output_queue.put(raw.decode("utf-8", errors="replace"))
        proc.wait()
        self.output_queue.put(("__done__", proc.returncode))

    def _poll_output(self):
        try:
            while True:
                item = self.output_queue.get_nowait()
                if isinstance(item, tuple):
                    code = item[1]
                    self.process = None
                    if code == 0:
                        self._log("✅ Terminado.\n")
                        self._run_next()
                    else:
                        self._log(f"❌ El proceso terminó con código {code}.\n")
                        self.pending_steps = []
                        self._set_running(False)
                        self.status.set("Terminado con errores (ver el progreso)")
                        self._refresh_folders()
                else:
                    self._log(item)
        except queue.Empty:
            pass
        self.after(100, self._poll_output)

    def _stop(self):
        if not self.process:
            return
        self.pending_steps = []
        self._log("\n⏹️  Deteniendo...\n")
        if sys.platform == "win32":
            # Cerrar también los navegadores y drivers abiertos por el proceso
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.process.pid)],
                           capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            self.process.terminate()

    def _set_running(self, running):
        for b in self.run_buttons:
            b.configure(state="disabled" if running else "normal")
        self.stop_button.configure(state="normal" if running else "disabled")

    def _on_close(self):
        if self.process:
            if not messagebox.askyesno("Salir", "Hay una tarea en curso. ¿Detenerla y salir?"):
                return
            self._stop()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
