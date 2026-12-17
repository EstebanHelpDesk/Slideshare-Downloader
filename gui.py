#!/usr/bin/env python3
"""
Descargador simple de una presentación de SlideShare (interfaz gráfica guiada)

Pasos:
  1. Pegar la URL de la presentación y pulsar «Analizar».
  2. Elegir la carpeta donde guardar.
  3. Pulsar «Descargar».

Se guardan todas las diapositivas como imágenes (máxima resolución disponible) y un
archivo .txt con el texto de cada diapositiva (el «alt» de las imágenes), en orden.

No necesita Chrome ni Selenium. Si Pillow está instalado, las imágenes se guardan
como JPG; si no, se guardan en el formato original (WebP).

Uso:
    python gui.py
"""

import html
import json
import os
import queue
import random
import re
import threading
import time
import tkinter as tk
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from tkinter import filedialog, messagebox, ttk

try:
    from PIL import Image
except ImportError:  # Pillow es opcional
    Image = None

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
PARALLEL_DOWNLOADS = 2           # Descargas simultáneas
RANDOM_PAUSE = (0.5, 1.5)        # Pausa aleatoria (segundos) tras cada imagen, para no saturar


# ---------------------------------------------------------------- lógica
def http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Referer": "https://www.slideshare.net/",
        "Accept-Language": "es,en;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def normalize_url(url):
    url = url.strip()
    if url and not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    return url


def fetch_presentation(url):
    """Lee la página de la presentación y devuelve título, URLs de imágenes y textos."""
    if "slideshare.net" not in url.lower():
        raise ValueError("La dirección no parece ser de SlideShare.\n"
                         "Ejemplo: https://es.slideshare.net/slideshow/nombre/123456")
    try:
        page = http_get(url).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ValueError("No se encontró la presentación (error 404). Revise la URL.")
        raise ValueError(f"SlideShare respondió con un error ({e.code}). Inténtelo más tarde.")
    except urllib.error.URLError as e:
        raise ValueError(f"No se pudo conectar con SlideShare. Revise su conexión.\n({e.reason})")

    # Forma principal: los datos estructurados que trae la página (__NEXT_DATA__)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if m:
        try:
            ss = json.loads(m.group(1))["props"]["pageProps"]["slideshow"]
            slides = ss["slides"]
            total = int(ss["totalSlides"])
            best = max(slides["imageSizes"], key=lambda s: s["width"])
            base = f'{slides["host"]}/{slides["imageLocation"]}/{best["quality"]}/{slides["title"]}'
            images = [f"{base}-{n}-{best['width']}.jpg" for n in range(1, total + 1)]
            texts = list(ss.get("transcript") or [])
            texts += [""] * (total - len(texts))
            if total > 0:
                return {"title": ss.get("title") or slides["title"], "images": images,
                        "texts": texts[:total], "url": url}
        except (KeyError, TypeError, ValueError):
            pass  # Se intenta la forma alternativa

    # Forma alternativa: leer las etiquetas <img> de las diapositivas
    found = {}
    for tag in re.findall(r"<img\b[^>]*>", page):
        src = re.search(r'\bsrc="([^"]+)"', tag)
        if not src or "slidesharecdn.com" not in src.group(1):
            continue
        num = re.search(r"-(\d+)-(\d+)\.(?:jpg|webp|png)", src.group(1))
        if not num:
            continue
        n = int(num.group(1))
        alt = re.search(r'\balt="([^"]*)"', tag)
        found.setdefault(n, (src.group(1), html.unescape(alt.group(1)) if alt else ""))
    if not found:
        raise ValueError("No se encontraron diapositivas en esa página.\n"
                         "Puede que la presentación sea privada o que la URL no sea de una presentación.")
    title_m = re.search(r"<title>(.*?)</title>", page, re.S)
    title = html.unescape(title_m.group(1)).split("|")[0].strip() if title_m else "presentacion"
    nums = sorted(found)
    return {"title": title, "images": [found[n][0] for n in nums],
            "texts": [found[n][1] for n in nums], "url": url}


def safe_name(name, max_len=80):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = re.sub(r"\s+", " ", name).strip(" ._")
    return (name[:max_len].rstrip(" ._")) or "presentacion"


def clean_text(text):
    text = html.unescape(text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines).strip()
    return re.sub(r"\n{3,}", "\n\n", text)


def write_text_file(info, folder):
    path = os.path.join(folder, safe_name(info["title"]) + ".txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{info['title']}\n")
        f.write(f"Fuente: {info['url']}\n")
        f.write(f"Diapositivas: {len(info['texts'])}\n")
        for i, text in enumerate(info["texts"], 1):
            f.write(f"\n===== Diapositiva {i} =====\n")
            f.write((clean_text(text) or "(sin texto)") + "\n")
    return path


def download_slide(url, base_path):
    """Descarga una diapositiva. Devuelve (ruta guardada, si se descargó). Omite si ya existe."""
    for ext in (".jpg", ".webp", ".png"):
        if os.path.exists(base_path + ext):
            return base_path + ext, False
    last_error = None
    for attempt in range(3):
        try:
            data = http_get(url)
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_error = e
            time.sleep(2 * (attempt + 1) + random.uniform(0, 1))  # Esperar más antes de reintentar
    else:
        raise last_error
    if Image is not None:
        try:
            img = Image.open(BytesIO(data))
            if img.mode != "RGB":
                img = img.convert("RGB")
            img.save(base_path + ".jpg", "JPEG", quality=95)
            return base_path + ".jpg", True
        except Exception:
            pass
    ext = ".webp" if data[8:12] == b"WEBP" else ".png" if data[:4] == b"\x89PNG" else ".jpg"
    with open(base_path + ext, "wb") as f:
        f.write(data)
    return base_path + ext, True


# ------------------------------------------------------------- interfaz
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Descargar presentación de SlideShare")
        self.geometry("640x430")
        self.minsize(560, 400)

        self.info = None
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.working = False

        self.url = tk.StringVar()
        self.folder = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Downloads"))
        self.save_text = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="Paso 1: pegue la URL de la presentación y pulse «Analizar».")

        self._build()
        self._prefill_from_clipboard()
        self._update_steps()
        self.after(100, self._poll)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build(self):
        root = ttk.Frame(self, padding=14)
        root.pack(fill="both", expand=True)
        bold = ("Segoe UI", 10, "bold")

        # Paso 1
        ttk.Label(root, text="1. URL de la presentación", font=bold).pack(anchor="w")
        row = ttk.Frame(root)
        row.pack(fill="x", pady=(4, 2))
        self.url_entry = ttk.Entry(row, textvariable=self.url)
        self.url_entry.pack(side="left", fill="x", expand=True)
        self.url_entry.bind("<Return>", lambda e: self._analyze())
        self.url.trace_add("write", lambda *a: self._url_changed())
        self.analyze_btn = ttk.Button(row, text="Analizar", command=self._analyze)
        self.analyze_btn.pack(side="left", padx=(6, 0))
        self.info_label = ttk.Label(root, text="", foreground="#1a5e20", wraplength=580)
        self.info_label.pack(anchor="w", pady=(2, 10))

        # Paso 2
        ttk.Label(root, text="2. Carpeta donde guardar", font=bold).pack(anchor="w")
        row = ttk.Frame(root)
        row.pack(fill="x", pady=(4, 2))
        ttk.Entry(row, textvariable=self.folder, state="readonly").pack(
            side="left", fill="x", expand=True)
        self.folder_btn = ttk.Button(row, text="Elegir…", command=self._choose_folder)
        self.folder_btn.pack(side="left", padx=(6, 0))
        self.dest_label = ttk.Label(root, text="", foreground="gray", wraplength=580)
        self.dest_label.pack(anchor="w", pady=(2, 10))

        # Paso 3
        ttk.Label(root, text="3. Descargar", font=bold).pack(anchor="w")
        ttk.Checkbutton(root, text="Guardar también el texto de las diapositivas (.txt)",
                        variable=self.save_text).pack(anchor="w", pady=(4, 4))
        row = ttk.Frame(root)
        row.pack(fill="x")
        self.download_btn = ttk.Button(row, text="⬇ Descargar", command=self._download)
        self.download_btn.pack(side="left")
        self.cancel_btn = ttk.Button(row, text="Cancelar", command=self.cancel.set)
        self.open_btn = ttk.Button(row, text="📁 Abrir carpeta", command=self._open_folder)

        self.progress = ttk.Progressbar(root, mode="determinate")
        self.progress.pack(fill="x", pady=(12, 4))
        ttk.Label(root, textvariable=self.status, wraplength=580).pack(anchor="w")

    # ---------------------------------------------------------- pasos
    def _prefill_from_clipboard(self):
        try:
            clip = self.clipboard_get().strip()
        except tk.TclError:
            return
        if "slideshare.net" in clip and "\n" not in clip and len(clip) < 500:
            self.url.set(clip)

    def _url_changed(self):
        if self.info and normalize_url(self.url.get()) != self.info["url"]:
            self.info = None
            self.info_label.configure(text="")
            self.status.set("Paso 1: pulse «Analizar» para leer la nueva URL.")
            self._update_steps()

    def _destination(self):
        if not self.info:
            return None
        return os.path.join(self.folder.get(), safe_name(self.info["title"]))

    def _update_steps(self):
        busy = self.working
        self.analyze_btn.configure(state="disabled" if busy else "normal")
        self.folder_btn.configure(state="disabled" if busy else "normal")
        ready = self.info is not None and os.path.isdir(self.folder.get())
        self.download_btn.configure(state="normal" if ready and not busy else "disabled")
        dest = self._destination()
        self.dest_label.configure(text=f"Se guardará en: {dest}" if dest else "")
        if busy:
            self.cancel_btn.pack(side="left", padx=(6, 0))
        else:
            self.cancel_btn.pack_forget()

    def _analyze(self):
        url = normalize_url(self.url.get())
        if not url:
            messagebox.showinfo("Falta la URL", "Pegue primero la dirección de la presentación.\n"
                                "Ejemplo: https://es.slideshare.net/slideshow/nombre/123456")
            self.url_entry.focus_set()
            return
        self.url.set(url)
        self.info = None
        self.open_btn.pack_forget()
        self.working = True
        self.status.set("Leyendo la presentación…")
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        self._update_steps()
        threading.Thread(target=self._analyze_worker, args=(url,), daemon=True).start()

    def _analyze_worker(self, url):
        try:
            self.events.put(("analyzed", fetch_presentation(url)))
        except Exception as e:
            self.events.put(("error", str(e)))

    def _choose_folder(self):
        folder = filedialog.askdirectory(title="Elegir carpeta donde guardar",
                                         initialdir=self.folder.get() or os.path.expanduser("~"))
        if folder:
            self.folder.set(os.path.normpath(folder))
            self._update_steps()
            if self.info:
                self.status.set("Paso 3: pulse «Descargar».")

    def _download(self):
        dest = self._destination()
        try:
            os.makedirs(dest, exist_ok=True)
        except OSError as e:
            messagebox.showerror("No se pudo crear la carpeta", str(e))
            return
        self.cancel.clear()
        self.working = True
        self.open_btn.pack_forget()
        self.progress.configure(mode="determinate", maximum=len(self.info["images"]), value=0)
        self.status.set("Descargando…")
        self._update_steps()
        threading.Thread(target=self._download_worker,
                         args=(self.info, dest, self.save_text.get()), daemon=True).start()

    def _download_worker(self, info, dest, save_text):
        try:
            txt_path = write_text_file(info, dest) if save_text else None
            total = len(info["images"])
            digits = max(3, len(str(total)))
            failed = []

            def job(item):
                n, url = item
                if self.cancel.is_set():
                    return n, None
                try:
                    _, downloaded = download_slide(url, os.path.join(dest, f"{n:0{digits}d}"))
                    ok = True
                except Exception:
                    downloaded, ok = True, False
                if downloaded and not self.cancel.is_set():
                    time.sleep(random.uniform(*RANDOM_PAUSE))  # Pausa para no saturar el servidor
                return n, ok

            done = 0
            with ThreadPoolExecutor(PARALLEL_DOWNLOADS) as pool:
                for n, ok in pool.map(job, enumerate(info["images"], 1)):
                    if ok is False:
                        failed.append(n)
                    done += 1
                    self.events.put(("progress", done, total))
            self.events.put(("finished", dest, txt_path, failed, self.cancel.is_set()))
        except Exception as e:
            self.events.put(("error", f"Error al guardar: {e}"))

    # ------------------------------------------------------- eventos
    def _poll(self):
        try:
            while True:
                self._handle(self.events.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _handle(self, ev):
        kind = ev[0]
        if kind == "analyzed":
            self.info = ev[1]
            self._stop_busy()
            n = len(self.info["images"])
            with_text = sum(1 for t in self.info["texts"] if t.strip())
            self.info_label.configure(
                text=f"✔ «{self.info['title']}» — {n} diapositivas ({with_text} con texto)")
            self.status.set("Paso 2: elija la carpeta (o deje la sugerida) y pulse «Descargar».")
            self.progress.configure(value=0)
        elif kind == "progress":
            done, total = ev[1], ev[2]
            self.progress.configure(value=done)
            self.status.set(f"Descargando diapositiva {done} de {total}…")
        elif kind == "finished":
            dest, txt_path, failed, cancelled = ev[1:]
            self._stop_busy(keep_value=True)
            self.open_btn.pack(side="left", padx=(6, 0))
            if cancelled:
                self.status.set("Descarga cancelada. Si vuelve a pulsar «Descargar», continúa donde quedó.")
            elif failed:
                self.status.set(f"Terminado con {len(failed)} diapositivas sin descargar "
                                f"({', '.join(map(str, failed[:10]))}{'…' if len(failed) > 10 else ''}). "
                                "Pulse «Descargar» de nuevo para reintentarlas.")
            else:
                extra = f" y el texto en «{os.path.basename(txt_path)}»" if txt_path else ""
                self.status.set(f"✔ Listo: {len(self.info['images'])} imágenes{extra}.")
        elif kind == "error":
            self._stop_busy()
            self.status.set("Paso 1: corrija la URL y pulse «Analizar».")
            messagebox.showerror("No se pudo continuar", ev[1])

    def _stop_busy(self, keep_value=False):
        self.progress.stop()
        if not keep_value:
            self.progress.configure(mode="determinate", value=0)
        self.working = False
        self._update_steps()

    def _open_folder(self):
        dest = self._destination()
        if dest and os.path.isdir(dest):
            os.startfile(dest) if hasattr(os, "startfile") else None

    def _on_close(self):
        if self.working:
            if not messagebox.askyesno("Salir", "Hay una descarga en curso. ¿Cancelarla y salir?"):
                return
            self.cancel.set()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
