import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import yt_dlp


class DownloadCancelled(Exception):
    pass


class DownloaderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Medya İndirici")
        self.root.geometry("680x560")
        self.root.minsize(620, 500)
        self.root.configure(bg="#0f172a")

        self.downloading = False
        self.cancel_event = threading.Event()
        self.base_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
        self.asset_dir = getattr(sys, "_MEIPASS", self.base_dir)
        self.default_download_dir = os.path.join(self.base_dir, "Indirilenler")
        os.makedirs(self.default_download_dir, exist_ok=True)

        ico_path = os.path.join(self.asset_dir, "logo.ico")
        if os.path.exists(ico_path):
            try:
                self.root.iconbitmap(ico_path)
            except Exception:
                pass

        self.logo_img = None
        png_path = os.path.join(self.asset_dir, "logo.png")
        if os.path.exists(png_path):
            try:
                self.logo_img = tk.PhotoImage(file=png_path).subsample(3, 3)
            except Exception:
                self.logo_img = None

        self.format_var = tk.StringVar(value="mp4")
        self.quality_var = tk.StringVar(value="En İyi")
        self.folder_var = tk.StringVar(value=self.default_download_dir)
        self.status_var = tk.StringVar(value="Hazır. Linkleri yapıştırıp İndir'e basın.")

        self._setup_styles()
        self._build_ui()
        self._load_links_txt_if_any()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TProgressbar",
            troughcolor="#1e293b",
            background="#2563eb",
            bordercolor="#1e293b",
            lightcolor="#2563eb",
            darkcolor="#2563eb",
        )
        style.configure(
            "TCombobox",
            fieldbackground="#1e293b",
            background="#334155",
            foreground="#f8fafc",
            arrowcolor="#f8fafc",
        )

    def _build_ui(self):
        # Ust baslik
        header = tk.Frame(self.root, bg="#1e293b", padx=18, pady=14)
        header.pack(fill="x")
        if self.logo_img is not None:
            tk.Label(header, image=self.logo_img, bg="#1e293b").pack(side="left", padx=(0, 12))
        title_box = tk.Frame(header, bg="#1e293b")
        title_box.pack(side="left", fill="x")
        tk.Label(
            title_box,
            text="Medya İndirme Uygulaması",
            font=("Segoe UI", 14, "bold"),
            fg="#f8fafc",
            bg="#1e293b",
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text="YouTube ve desteklenen sitelerden MP4 video veya MP3 ses indirin",
            font=("Segoe UI", 9),
            fg="#94a3b8",
            bg="#1e293b",
        ).pack(anchor="w", pady=(2, 0))

        body = tk.Frame(self.root, bg="#0f172a", padx=18, pady=14)
        body.pack(fill="both", expand=True)

        # Link alani
        link_top = tk.Frame(body, bg="#0f172a")
        link_top.pack(fill="x")
        tk.Label(
            link_top,
            text="Video / Müzik Linkleri (her satıra 1 link):",
            font=("Segoe UI", 10, "bold"),
            fg="#e2e8f0",
            bg="#0f172a",
        ).pack(side="left")

        tk.Button(
            link_top,
            text="Temizle",
            command=lambda: self.txt_links.delete("1.0", "end"),
            bg="#334155",
            fg="#f8fafc",
            relief="flat",
            padx=10,
            pady=2,
            cursor="hand2",
            font=("Segoe UI", 9),
        ).pack(side="right")

        self.txt_links = scrolledtext.ScrolledText(
            body,
            height=6,
            bg="#1e293b",
            fg="#f8fafc",
            insertbackground="#f8fafc",
            relief="flat",
            font=("Consolas", 10),
            padx=8,
            pady=8,
        )
        self.txt_links.pack(fill="x", pady=(6, 12))

        # Format ve kalite satiri
        opts = tk.Frame(body, bg="#1e293b", padx=12, pady=10)
        opts.pack(fill="x", pady=(0, 12))

        tk.Label(
            opts,
            text="Format:",
            font=("Segoe UI", 10, "bold"),
            fg="#e2e8f0",
            bg="#1e293b",
        ).pack(side="left", padx=(0, 8))

        for text, val in [("Video (MP4)", "mp4"), ("Müzik (MP3)", "mp3")]:
            tk.Radiobutton(
                opts,
                text=text,
                variable=self.format_var,
                value=val,
                command=self._on_format_change,
                bg="#1e293b",
                fg="#f8fafc",
                selectcolor="#0f172a",
                activebackground="#1e293b",
                activeforeground="#f8fafc",
                font=("Segoe UI", 10),
            ).pack(side="left", padx=(0, 12))

        tk.Label(
            opts,
            text="Kalite:",
            font=("Segoe UI", 10, "bold"),
            fg="#e2e8f0",
            bg="#1e293b",
        ).pack(side="left", padx=(12, 6))

        self.cmb_quality = ttk.Combobox(
            opts,
            textvariable=self.quality_var,
            values=["En İyi", "1080p", "720p", "480p"],
            state="readonly",
            width=10,
        )
        self.cmb_quality.pack(side="left")

        # Klasor secimi
        folder_row = tk.Frame(body, bg="#0f172a")
        folder_row.pack(fill="x", pady=(0, 12))

        tk.Label(
            folder_row,
            text="Klasör:",
            font=("Segoe UI", 10, "bold"),
            fg="#e2e8f0",
            bg="#0f172a",
        ).pack(side="left", padx=(0, 8))

        tk.Entry(
            folder_row,
            textvariable=self.folder_var,
            state="readonly",
            readonlybackground="#1e293b",
            fg="#cbd5e1",
            relief="flat",
            font=("Segoe UI", 9),
        ).pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))

        tk.Button(
            folder_row,
            text="Gözat",
            command=self._choose_folder,
            bg="#334155",
            fg="#f8fafc",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            folder_row,
            text="Klasörü Aç",
            command=self._open_folder,
            bg="#334155",
            fg="#f8fafc",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            font=("Segoe UI", 9),
        ).pack(side="left")

        # Indir butonu ve progress
        action_row = tk.Frame(body, bg="#0f172a")
        action_row.pack(fill="x", pady=(0, 8))

        self.btn_download = tk.Button(
            action_row,
            text="İNDİRMEYİ BAŞLAT",
            command=self._start_download,
            bg="#2563eb",
            fg="#ffffff",
            activebackground="#1d4ed8",
            activeforeground="#ffffff",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=18,
            pady=8,
            cursor="hand2",
        )
        self.btn_download.pack(side="left")

        self.btn_stop = tk.Button(
            action_row,
            text="DURDUR",
            command=self._stop_download,
            bg="#dc2626",
            fg="#ffffff",
            activebackground="#b91c1c",
            activeforeground="#ffffff",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=8,
            cursor="hand2",
            state="disabled",
        )
        self.btn_stop.pack(side="left", padx=(8, 0))

        self.progress = ttk.Progressbar(action_row, mode="determinate", maximum=100)
        self.progress.pack(side="left", fill="x", expand=True, padx=(14, 0), ipady=4)

        tk.Label(
            body,
            textvariable=self.status_var,
            font=("Segoe UI", 9),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", pady=(0, 6))

        # Log alani
        self.txt_log = scrolledtext.ScrolledText(
            body,
            height=8,
            bg="#020617",
            fg="#cbd5e1",
            relief="flat",
            font=("Consolas", 9),
            state="disabled",
            padx=8,
            pady=8,
        )
        self.txt_log.pack(fill="both", expand=True)

    def _on_format_change(self):
        if self.format_var.get() == "mp3":
            self.cmb_quality.configure(state="disabled")
        else:
            self.cmb_quality.configure(state="readonly")

    def _load_links_txt_if_any(self):
        links_file = os.path.join(self.base_dir, "linkler.txt")
        if os.path.exists(links_file):
            with open(links_file, "r", encoding="utf-8") as f:
                content = f.read().strip()
            if content:
                self.txt_links.insert("1.0", content)

    def _choose_folder(self):
        selected = filedialog.askdirectory(initialdir=self.folder_var.get())
        if selected:
            self.folder_var.set(selected)

    def _open_folder(self):
        path = self.folder_var.get()
        os.makedirs(path, exist_ok=True)
        subprocess.Popen(["explorer", os.path.normpath(path)])

    def _log(self, msg: str):
        def append():
            self.txt_log.configure(state="normal")
            self.txt_log.insert("end", msg + "\n")
            self.txt_log.see("end")
            self.txt_log.configure(state="disabled")

        self.root.after(0, append)

    def _set_status(self, msg: str):
        self.root.after(0, lambda: self.status_var.set(msg))

    def _set_progress(self, val: float):
        self.root.after(0, lambda: self.progress.configure(value=val))

    def _start_download(self):
        if self.downloading:
            return

        raw = self.txt_links.get("1.0", "end").splitlines()
        links = [line.strip() for line in raw if line.strip() and not line.strip().startswith("#")]
        if not links:
            messagebox.showwarning("Uyarı", "Lütfen en az bir geçerli link girin.")
            return

        download_dir = self.folder_var.get()
        os.makedirs(download_dir, exist_ok=True)

        self.downloading = True
        self.cancel_event.clear()
        self.btn_download.configure(state="disabled", text="İNDİRİLİYOR...", bg="#475569")
        self.btn_stop.configure(state="normal")
        self._set_progress(0)
        self._log(f"--- {len(links)} link için indirme başlatıldı ---")

        t = threading.Thread(
            target=self._download_worker,
            args=(links, download_dir, self.format_var.get(), self.quality_var.get()),
            daemon=True,
        )
        t.start()

    def _stop_download(self):
        if self.downloading:
            self.cancel_event.set()
            self.btn_stop.configure(state="disabled")
            self._set_status("Durduruluyor...")
            self._log("[İPTAL] Durdurma isteği gönderildi...")

    def _progress_hook(self, d: dict):
        if self.cancel_event.is_set():
            raise DownloadCancelled()
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            pct = (downloaded / total * 100) if total > 0 else 0
            speed = d.get("_speed_str", "").strip()
            eta = d.get("_eta_str", "").strip()
            self._set_progress(pct)
            self._set_status(f"İndiriliyor: %{pct:.1f}  |  Hız: {speed}  |  Kalan: {eta}")
        elif status == "finished":
            filename = os.path.basename(d.get("filename", "dosya"))
            self._set_progress(100)
            self._log(f"[TAMAM] {filename}")

    def _download_worker(self, links, download_dir, fmt, quality):
        if fmt == "mp3":
            ydl_opts = {
                "ignoreerrors": False,
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
                "outtmpl": os.path.join(download_dir, "%(title)s.%(ext)s"),
                "progress_hooks": [self._progress_hook],
                "quiet": True,
                "no_warnings": True,
            }
        else:
            height_map = {"1080p": "[height<=1080]", "720p": "[height<=720]", "480p": "[height<=480]"}
            h = height_map.get(quality, "")
            ydl_opts = {
                "ignoreerrors": False,
                "format": f"bestvideo{h}[ext=mp4]+bestaudio[ext=m4a]/best{h}[ext=mp4]/best",
                "outtmpl": os.path.join(download_dir, "%(title)s.%(ext)s"),
                "progress_hooks": [self._progress_hook],
                "quiet": True,
                "no_warnings": True,
            }

        failed = []
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                for idx, url in enumerate(links, start=1):
                    if self.cancel_event.is_set():
                        raise DownloadCancelled()
                    self._set_status(f"({idx}/{len(links)}) Hazırlanıyor...")
                    self._log(f"[{idx}/{len(links)}] {url}")
                    try:
                        ydl.download([url])
                    except DownloadCancelled:
                        raise
                    except Exception as url_err:
                        if self.cancel_event.is_set():
                            raise DownloadCancelled()
                        failed.append(f"{url}\n  -> {url_err}")
                        self._log(f"[HATA] {url_err}")
                    if self.cancel_event.is_set():
                        raise DownloadCancelled()
            if failed:
                self._set_status(f"Tamamlandı ({len(failed)} hatalı).")
                err_text = "\n\n".join(failed[:3])
                self.root.after(
                    0,
                    lambda t=err_text, n=len(failed): messagebox.showerror(
                        "İndirme Hatası",
                        f"{n} link indirilemedi:\n\n{t}",
                    ),
                )
            else:
                self._set_status("Tamamlandı!")
                self._log("[BAŞARILI] Tüm indirmeler bitti.")
                self.root.after(
                    0,
                    lambda: messagebox.showinfo("Tamamlandı", f"İndirme tamamlandı!\nKlasör: {download_dir}"),
                )
        except DownloadCancelled:
            self._set_status("İndirme durduruldu.")
            self._log("[DURDURULDU] İşlem iptal edildi.")
            self.root.after(0, lambda: messagebox.showinfo("Durduruldu", "İndirme kullanıcı tarafından durduruldu."))
        except Exception as e:
            self._set_status("Hata oluştu.")
            self._log(f"[HATA] {e}")
            self.root.after(0, lambda: messagebox.showerror("Hata", str(e)))
        finally:
            self.downloading = False
            self.root.after(
                0,
                lambda: (
                    self.btn_download.configure(state="normal", text="İNDİRMEYİ BAŞLAT", bg="#2563eb"),
                    self.btn_stop.configure(state="disabled"),
                ),
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = DownloaderApp(root)
    root.mainloop()
