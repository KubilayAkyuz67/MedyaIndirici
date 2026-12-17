import io
import os
import sys
import threading
import traceback
import certifi
import yt_dlp

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
if not hasattr(sys.stdout, "write"):
    sys.stdout = io.StringIO()
if not hasattr(sys.stderr, "write"):
    sys.stderr = io.StringIO()


class _YdlLogger:
    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        pass
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton

Window.clearcolor = (0.06, 0.09, 0.16, 1)


class DownloadCancelled(Exception):
    pass


class MedyaIndiriciApp(App):
    def build(self):
        self.title = "Medya Indirici"
        self.downloading = False
        self.cancel_event = threading.Event()

        root = BoxLayout(orientation="vertical", padding=20, spacing=14)

        root.add_widget(
            Label(
                text="Medya Indirme Uygulamasi",
                font_size="22sp",
                bold=True,
                size_hint_y=None,
                height=44,
                color=(0.97, 0.98, 0.99, 1),
            )
        )

        self.txt_url = TextInput(
            hint_text="Video / muzik linkini buraya yapistirin...",
            multiline=True,
            size_hint_y=None,
            height=130,
            background_color=(0.12, 0.16, 0.23, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.58, 0.64, 0.72, 1),
            padding=[12, 12],
        )
        root.add_widget(self.txt_url)

        fmt_row = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=None, height=48)
        self.btn_mp4 = ToggleButton(
            text="Video (MP4)", group="fmt", state="down", allow_no_selection=False
        )
        self.btn_mp3 = ToggleButton(
            text="Ses (M4A/MP3)", group="fmt", allow_no_selection=False
        )
        fmt_row.add_widget(self.btn_mp4)
        fmt_row.add_widget(self.btn_mp3)
        root.add_widget(fmt_row)

        btn_row = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=None, height=54)
        self.btn_start = Button(
            text="INDIR",
            bold=True,
            background_color=(0.15, 0.39, 0.92, 1),
            background_normal="",
        )
        self.btn_start.bind(on_press=self.start_download)

        self.btn_stop = Button(
            text="DURDUR",
            bold=True,
            background_color=(0.86, 0.15, 0.15, 1),
            background_normal="",
            disabled=True,
        )
        self.btn_stop.bind(on_press=self.stop_download)

        btn_row.add_widget(self.btn_start)
        btn_row.add_widget(self.btn_stop)
        root.add_widget(btn_row)

        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=24)
        root.add_widget(self.progress)

        self.lbl_status = Label(
            text="Hazir. Link yapistirip INDIR'e basin.",
            font_size="14sp",
            size_hint_y=None,
            height=40,
            color=(0.58, 0.64, 0.72, 1),
        )
        root.add_widget(self.lbl_status)

        self.lbl_log = Label(
            text="",
            font_size="12sp",
            halign="left",
            valign="top",
            color=(0.8, 0.84, 0.88, 1),
        )
        self.lbl_log.bind(size=self.lbl_log.setter("text_size"))
        root.add_widget(self.lbl_log)

        return root

    def _get_download_dir(self):
        android_dl = "/storage/emulated/0/Download/MedyaIndirici"
        try:
            os.makedirs(android_dl, exist_ok=True)
            return android_dl
        except Exception:
            fallback = os.path.join(self.user_data_dir, "Indirilenler")
            os.makedirs(fallback, exist_ok=True)
            return fallback

    def _set_status(self, msg):
        Clock.schedule_once(lambda dt: setattr(self.lbl_status, "text", msg))

    def _set_progress(self, val):
        Clock.schedule_once(lambda dt: setattr(self.progress, "value", val))

    def _log(self, msg):
        def add(dt):
            lines = (self.lbl_log.text + "\n" + msg).strip().splitlines()[-10:]
            self.lbl_log.text = "\n".join(lines)

        Clock.schedule_once(add)

    def start_download(self, instance):
        if self.downloading:
            return
        links = [x.strip() for x in self.txt_url.text.splitlines() if x.strip()]
        if not links:
            self._set_status("Hata: Lutfen gecerli bir link girin.")
            return

        self.downloading = True
        self.cancel_event.clear()
        self.btn_start.disabled = True
        self.btn_stop.disabled = False
        self.progress.value = 0
        fmt = "audio" if self.btn_mp3.state == "down" else "video"

        t = threading.Thread(target=self._worker, args=(links, fmt), daemon=True)
        t.start()

    def stop_download(self, instance):
        if self.downloading:
            self.cancel_event.set()
            self.btn_stop.disabled = True
            self._set_status("Durduruluyor...")

    def _hook(self, d):
        if self.cancel_event.is_set():
            raise DownloadCancelled()
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            dl = d.get("downloaded_bytes", 0)
            pct = (dl / total * 100) if total > 0 else 0
            self._set_progress(pct)
            self._set_status(f"Indiriliyor: %{pct:.1f}")
        elif d.get("status") == "finished":
            self._set_progress(100)
            self._log(f"[OK] {os.path.basename(d.get('filename', 'dosya'))}")

    def _worker(self, links, fmt):
        if not hasattr(sys.stdout, "write"):
            sys.stdout = io.StringIO()
        if not hasattr(sys.stderr, "write"):
            sys.stderr = io.StringIO()

        dl_dir = self._get_download_dir()
        ydl_opts = {
            "ignoreerrors": False,
            "cachedir": False,
            "extractor_args": {"youtube": {"player_client": ["android_vr", "tv", "web"]}},
            "format": "bestaudio[ext=m4a]/bestaudio/18/best" if fmt == "audio" else "best[ext=mp4]/18/best",
            "outtmpl": os.path.join(dl_dir, "%(title)s.%(ext)s"),
            "progress_hooks": [self._hook],
            "logger": _YdlLogger(),
            "nocolor": True,
            "quiet": True,
            "no_warnings": True,
        }
        failed = 0
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                for i, url in enumerate(links, 1):
                    if self.cancel_event.is_set():
                        raise DownloadCancelled()
                    self._set_status(f"({i}/{len(links)}) Hazirlaniyor...")
                    self._log(f"[{i}/{len(links)}] {url}")
                    try:
                        ydl.download([url])
                    except DownloadCancelled:
                        raise
                    except Exception as e:
                        if self.cancel_event.is_set():
                            raise DownloadCancelled()
                        failed += 1
                        tb = traceback.format_exc().strip().splitlines()[-3:]
                        self._log(f"[HATA] {e}\n" + "\n".join(tb))
            if failed:
                self._set_status(f"Tamamlandi ({failed} hatali).")
            else:
                self._set_status(f"Tamamlandi! Klasor: {dl_dir}")
        except DownloadCancelled:
            self._set_status("Indirme durduruldu.")
            self._log("[DURDURULDU] Islem iptal edildi.")
        except Exception as e:
            self._set_status(f"Hata: {e}")
        finally:
            self.downloading = False
            Clock.schedule_once(lambda dt: self._reset_buttons())

    def _reset_buttons(self):
        self.btn_start.disabled = False
        self.btn_stop.disabled = True


if __name__ == "__main__":
    MedyaIndiriciApp().run()
