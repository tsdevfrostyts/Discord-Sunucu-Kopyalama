import ctypes
import json
import os
import queue
import sys
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from copier import CopyError, DiscordAPI, execute, preview
from modern_ui import COLORS, ModernWindow


BASE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SunucuKopyalayici"


def detect_auth_mode(argv=None, executable=None):
    """Prefer the official bot API; keep the explicitly named legacy build recognizable."""
    argv = sys.argv if argv is None else argv
    executable = sys.argv[0] if executable is None else executable
    if "--bot-mode" in argv:
        return "bot"
    if Path(executable).stem.lower().endswith(("_kullanıcı", "_kullanici")):
        return "user"
    return "bot"


class App(ModernWindow):
    def __init__(self, demo=False, auth_mode="user"):
        if auth_mode not in ("user", "bot"):
            raise ValueError("Unknown authentication mode")
        self.auth_mode = auth_mode
        super().__init__()
        self.demo = demo
        self.title("Sunucu Kopyalayıcı · " + ("Bot" if auth_mode == "bot" else "Kullanıcı"))
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.api = self.plan = None
        self.busy = False
        self.mutating = False
        self.token, self.source, self.target = [tk.StringVar() for _ in range(3)]
        self.status = tk.StringVar(value="Hazır")
        self.build_ui(demo)
        for var in (self.token, self.source, self.target):
            var.trace_add("write", self.invalidate)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._poll_job = self.after(100, self.poll)
        if not demo:
            self.token_entry.focus_set()

    def set_text(self, widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", text)
        widget.configure(state="disabled")

    def append_log(self, text, error=False):
        important = error or text.startswith(("SİLİNEMEDİ |", "İZİN AKTARILAMADI |", "GÜVENLİK UYARISI |"))
        if important:
            self.set_log_expanded(True)
        self.log_view.configure(state="normal")
        self.log_view.insert("end", text + "\n", ("error",) if important else ())
        self.log_view.see("end")
        self.log_view.configure(state="disabled")

    def invalidate(self, *_):
        self.plan = None
        self.refresh_copy()
        if not self.busy and not getattr(self, "_clearing_token", False):
            self.set_preview_visible(False)
            self.set_text(self.summary, "")
            self.status.set("Hazır")

    def edit_inputs(self):
        if self.busy:
            return
        self.invalidate()
        self.token_entry.focus_set()

    def refresh_copy(self, *_):
        enabled = self.plan is not None and not self.busy
        self.copy_button.configure(state="normal" if enabled else "disabled", fg_color=COLORS["danger"] if enabled else COLORS["disabled"])

    def work(self, function, kind):
        self.busy = True
        self.set_inputs_enabled(False)
        self.preview_button.configure(state="disabled")
        self.edit_button.configure(state="disabled")
        self.copy_button.configure(state="disabled", fg_color=COLORS["disabled"])
        self.set_busy_chrome(True)
        self.stop_button.configure(state="normal")
        self.cancel.clear()
        self.bar.stop()
        self.bar.configure(mode="determinate")
        self.animate_progress(0)
        self.awaiting_progress = True
        self.percent.configure(text="—")
        self.bar.configure(mode="indeterminate")
        self.motion.cancel("progress")
        self.bar.start()
        self.status.set("Sunucular inceleniyor…" if kind == "preview" else "Kopyalanıyor · Lütfen pencereyi açık tut")
        if kind != "preview":
            self.set_log_expanded(True)
        def worker():
            try:
                result = function()
                self.events.put((kind, result))
            except CopyError as exc:
                self.events.put(("error", str(exc)))
            except Exception:
                self.events.put(("error", "Beklenmeyen hata nedeniyle işlem durdu. Kısmi değişiklik olabilir; yeniden önizleyin. Token hiçbir hata kaydına yazılmadı."))
        threading.Thread(target=worker, daemon=True).start()

    def set_inputs_enabled(self, enabled):
        state = "normal" if enabled else "disabled"
        for field in self.fields:
            field.configure(state=state)
        self.token_toggle.configure(state=state)
        self.terminal_button.configure(state="disabled" if self.demo or not enabled else "normal")

    def inspect(self):
        if self.busy or self.demo:
            return
        self.plan = None
        self.refresh_copy()
        try:
            self.api = DiscordAPI(self.token.get(), self.cancel,
                                  lambda text: self.events.put(("log", text)),
                                  auth_mode=self.auth_mode)
        except CopyError as exc:
            self.status.set("Önizleme başlatılamadı")
            self.append_log(str(exc), error=True)
            messagebox.showerror("Kontrol edilemedi", str(exc), parent=self)
            return
        source, target = self.source.get(), self.target.get()
        self.inspected_inputs = (self.token.get(), source, target)
        self.work(lambda: preview(self.api, source, target), "preview")

    def copy(self):
        if self.busy or self.plan is None or self.demo:
            return
        plan = self.plan
        self.mutating = True
        self.work(lambda: execute(self.api, plan, BASE / "backups", lambda text: self.events.put(("log", text)), lambda done, total: self.events.put(("progress", (done, total)))), "done")

    def poll(self):
        if getattr(self, "_poll_job", None):
            self.after_cancel(self._poll_job)
            self._poll_job = None
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.append_log(value)
                    continue
                if kind == "progress":
                    self.awaiting_progress = False
                    self.bar.stop()
                    self.bar.configure(mode="determinate")
                    self.animate_progress(value[0] / max(1, value[1]))
                    continue
                self.busy = self.mutating = False
                self.set_inputs_enabled(True)
                self.motion.cancel("progress")
                self.bar.stop()
                self.bar.configure(mode="determinate")
                self.bar.set(self.progress_target)
                self.preview_button.configure(state="normal")
                self.stop_button.configure(state="disabled")
                self.edit_button.configure(state="normal")
                self.set_busy_chrome(False)
                if kind == "preview":
                    if self.inspected_inputs != (self.token.get(), self.source.get(), self.target.get()):
                        self.status.set("Alanlar değişti; tekrar incele.")
                        self.set_preview_visible(False)
                        self.refresh_copy()
                        continue
                    self.plan = value
                    self.set_preview_visible(True)
                    s, t = value["source"], value["target"]
                    copy_channels = value["copy_channels"]
                    skipped_channels = value["skipped_channels"]
                    categories = sum(c["type"] == 4 for c in copy_channels)
                    protected_role_ids = set(value.get("protected_role_ids", []))
                    protected_role_ids.update(value.get("unmanageable_role_ids", []))
                    deleted_roles = sum(
                        r["id"] != value["target_id"] and not r.get("managed")
                        and r["id"] not in protected_role_ids
                        for r in t["roles"]
                    )
                    kept_hierarchy_roles = len(value.get("unmanageable_role_ids", []))
                    text = f"Kaynak: {s['guild']['name']} ({value['source_id']}) · {len(s['roles']) - 1} rol, {categories} kategori, {len(copy_channels) - categories} kanal\nHedef: {t['guild']['name']} ({value['target_id']}) · {deleted_roles} rol ve {len(t['channels'])} kanal için silme denenecek\nYalnızca rol bazlı kanal izinleri aktarılır. Kişisel izinler ve sunucu ayarları aktarılmaz."
                    if kept_hierarchy_roles:
                        text += f"\nRol hiyerarşisi nedeniyle {kept_hierarchy_roles} hedef rol değiştirilmeyecek; diğer işlemler devam edecek."
                    if skipped_channels:
                        text += f"\nKopyalanmayacak özel kanallar: {len(skipped_channels)} (tür 20 ve bağlı kanallar)"
                    if value["warnings"]:
                        text += "\n" + "\n".join("• " + warning for warning in value["warnings"])
                    self.set_text(self.summary, text)
                    self.status.set("Önizleme hazır · Değişiklik yapılmadı")
                    self.append_log("Önizleme hazır. Henüz hiçbir şey değiştirilmedi.")
                    self.edit_button.focus_set()
                elif kind == "done":
                    self.plan = None
                    self.animate_progress(1)
                    self.set_preview_visible(False)
                    self.status.set("Tamamlandı · Son yapı ve izin kontrolü geçti")
                    self.append_log(f"Kopyalama tamamlandı. Yapı yedeği: {value['backup']}")
                    self.clear_token()
                    if value["deletion_failures"] or value.get("permission_failures", 0):
                        self.status.set("Aktarım tamamlandı · Silme veya kanal izinleriyle ilgili uyarılar var")
                        if value["deletion_failures"]:
                            self.append_log(f"Uyarı: {value['deletion_failures']} silme adımı başarısız oldu. Hedefte {value['remaining_roles']} eski rol ve {value['remaining_channels']} eski kanal kaldı.", error=True)
                        if value.get("permission_failures", 0):
                            self.append_log(f"Uyarı: {value['permission_failures']} kanal rol izni uygulanamadı. Güvenlik için ilgili kanallarda @everyone VIEW_CHANNEL engeli korunmuş olabilir.", error=True)
                else:
                    self.plan = None
                    self.set_preview_visible(False)
                    self.status.set("İşlem durdu · Yeniden incelemeden devam edilmez")
                    self.append_log(value, error=True)
                    messagebox.showerror("İşlem durdu", value, parent=self)
                self.refresh_copy()
        except queue.Empty:
            pass
        self._poll_job = self.after(100, self.poll)

    def clear_token(self):
        self._clearing_token = True
        self.token.set("")
        self._clearing_token = False
        self.api = None
        self.inspected_inputs = None
        self.show_token.set(False)
        self.sync_token_mask()

    def stop(self):
        self.cancel.set()
        self.stop_button.configure(state="disabled")
        self.status.set("Durdurma istendi · Devam eden isteğin bitmesi bekleniyor")

    def open_terminal(self):
        if self.busy or self.demo:
            return
        try:
            if getattr(sys, "frozen", False):
                executable = Path(sys.executable).with_name("Sunucu-Kopyalama_v1.1.0_CLI.exe")
                if not executable.is_file():
                    messagebox.showinfo("Terminal modu", "CLI EXE dosyasını Bot EXE ile aynı klasöre koy ve tekrar dene.", parent=self)
                    return
                command = [str(executable)]
            else:
                command = [sys.executable, str(Path(__file__).with_name("cli.py"))]
            subprocess.Popen(command, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        except OSError:
            messagebox.showerror("Terminal açılamadı", "Terminal sürümünü ayrı bir CMD penceresinden çalıştırabilirsin.", parent=self)

    def open_backups(self):
        try:
            (BASE / "backups").mkdir(parents=True, exist_ok=True)
            os.startfile(BASE / "backups")
        except OSError:
            messagebox.showerror("Klasör açılamadı", str(BASE / "backups"), parent=self)

    def close(self):
        if self.busy:
            self.stop()
            messagebox.showinfo("Durduruluyor", "Durdurma istendi. Tamamlanan silme/oluşturma işlemleri geri alınmaz. İstek bittikten sonra pencereyi kapatabilirsin.", parent=self)
            return
        self.clear_token()
        if getattr(self, "_poll_job", None):
            self.after_cancel(self._poll_job)
            self._poll_job = None
        self.motion.finish()
        self.destroy()


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    auth_mode = detect_auth_mode()
    if "--self-check" in sys.argv:
        app = App(demo=True, auth_mode=auth_mode)
        app.update()
        assert app.copy_button.cget("state") == "disabled"
        assert app.token_entry.cget("show") == "•"
        assert app.summary.winfo_width() > 100
        assert app.copy_button.winfo_width() >= 170
        app.animate_progress(.6)
        assert "progress" in app.motion.jobs
        assert not hasattr(app, "confirm_entry")
        assert not hasattr(app, "motion_switch")
        assert (app.logo_image.width(), app.logo_image.height()) == (32, 32)
        assert not app.log_expanded and not app.log_view.winfo_ismapped()
        assert app.preview_panel.winfo_ismapped() and not app.connection_form.winfo_ismapped()
        app.toggle_log()
        app.update()
        assert app.log_view.winfo_ismapped()
        app.toggle_log()
        app.edit_inputs()
        app.update()
        assert app.connection_form.winfo_ismapped() and not app.preview_panel.winfo_ismapped()
        assert app.preview_button.cget("height") >= 48
        app.motion.finish()
        app.destroy()
        if "--report" in sys.argv:
            path = Path(sys.argv[sys.argv.index("--report") + 1])
            path.write_text(json.dumps({"gui": "ok", "auth_mode": auth_mode, "token_masked": True, "copy_disabled": True, "animations": "enabled", "extra_confirmation": "removed", "logo": "ok", "collapsible_log": True, "network": "not used"}), encoding="utf-8")
        return
    App(demo="--demo" in sys.argv, auth_mode=auth_mode).mainloop()


if __name__ == "__main__":
    main()
