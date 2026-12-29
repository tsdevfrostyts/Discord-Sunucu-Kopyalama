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
from i18n_engine import translate_engine
from i18n_ui import DEMO_TR, EN, read_language, save_language, ui_text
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
    def __init__(self, demo=False, auth_mode="user", persist_language=False):
        if auth_mode not in ("user", "bot"):
            raise ValueError("Unknown authentication mode")
        self.auth_mode = auth_mode
        self.preference_file = BASE / "ui-language.txt" if persist_language and not demo else None
        self.language = read_language(self.preference_file) if self.preference_file else "tr"
        self.status_source = "Hazır"
        self.log_history = []
        super().__init__()
        self.demo = demo
        self.update_title()
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.api = self.plan = None
        self.busy = False
        self.mutating = False
        self.token, self.source, self.target = [tk.StringVar() for _ in range(3)]
        self.status = tk.StringVar(value=self.t(self.status_source))
        self.build_ui(demo)
        for var in (self.token, self.source, self.target):
            var.trace_add("write", self.invalidate)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._poll_job = self.after(100, self.poll)
        if not demo:
            self.token_entry.focus_set()

    def t(self, text, **values):
        return ui_text(text, self.language, **values)

    def translated_event(self, text, values=None):
        if text in EN:
            return self.t(text, **(values or {}))
        return translate_engine(text, self.language)

    def update_title(self):
        self.title(self.t("Sunucu Kopyalayıcı") + " · " + self.t("Bot" if self.auth_mode == "bot" else "Kullanıcı"))

    def set_status(self, source):
        self.status_source = source
        self.status.set(self.t(source))

    def toggle_language(self):
        self.set_language("en" if self.language == "tr" else "tr")

    def set_language(self, language):
        if self.busy or language not in ("en", "tr") or language == self.language:
            return
        self.language = language
        if self.preference_file:
            save_language(self.preference_file, language)
        self.update_title()
        self.localized_widgets[:] = [(widget, source) for widget, source in self.localized_widgets if widget.winfo_exists()]
        for widget, source in self.localized_widgets:
            widget.configure(text=self.t(source))
        self.language_button.configure(text="EN" if language == "tr" else "TR")
        self.sync_token_mask()
        self.log_toggle.configure(text=self.t("Günlüğü gizle  −" if self.log_expanded else "İşlem günlüğü  +"))
        self.set_status(self.status_source)
        if self.preview_visible and self.plan is not None:
            self.render_plan(self.plan)
        elif self.preview_visible and self.demo:
            self.set_text(self.summary, self.t(DEMO_TR))
        if self.percent.cget("text") not in ("", "—"):
            self.percent.configure(text=self.progress_text())
        # Keep raw messages and severity; switching languages is never a new event.
        scroll = self.log_view.yview()
        self.log_view.configure(state="normal")
        try:
            self.log_view.delete("1.0", "end")
            for source, important, values in self.log_history:
                self.write_log_line(source, important, values)
        finally:
            self.log_view.configure(state="disabled")
        if scroll:
            self.log_view.yview_moveto(scroll[0])

    def set_text(self, widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", text)
        widget.configure(state="disabled")

    def write_log_line(self, source, important, values):
        self.log_view.insert("end", self.translated_event(source, values) + "\n", ("error",) if important else ())

    def append_log(self, text, error=False, **values):
        important = error or text.startswith(("SİLİNEMEDİ |", "İZİN AKTARILAMADI |", "GÜVENLİK UYARISI |"))
        self.log_history.append((text, important, values))
        if important:
            self.set_log_expanded(True)
        self.log_view.configure(state="normal")
        self.write_log_line(text, important, values)
        self.log_view.see("end")
        self.log_view.configure(state="disabled")

    def invalidate(self, *_):
        self.plan = None
        self.refresh_copy()
        if not self.busy and not getattr(self, "_clearing_token", False):
            self.set_preview_visible(False)
            self.set_text(self.summary, "")
            self.set_status("Hazır")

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
        self.set_status("Sunucular inceleniyor…" if kind == "preview" else "Kopyalanıyor · Lütfen pencereyi açık tut")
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
        self.language_button.configure(state=state)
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
            self.set_status("Önizleme başlatılamadı")
            self.append_log(str(exc), error=True)
            messagebox.showerror(self.t("Kontrol edilemedi"), self.translated_event(str(exc)), parent=self)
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

    def render_plan(self, value):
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
        lines = [
            self.t("Kaynak: {name} ({id}) · {roles} rol, {categories} kategori, {channels} kanal",
                   name=s["guild"]["name"], id=value["source_id"], roles=len(s["roles"]) - 1,
                   categories=categories, channels=len(copy_channels) - categories),
            self.t("Hedef: {name} ({id}) · {roles} rol ve {channels} kanal için silme denenecek",
                   name=t["guild"]["name"], id=value["target_id"], roles=deleted_roles, channels=len(t["channels"])),
            self.t("Yalnızca rol bazlı kanal izinleri aktarılır. Kişisel izinler ve sunucu ayarları aktarılmaz."),
        ]
        if kept_hierarchy_roles:
            lines.append(self.t("Rol hiyerarşisi nedeniyle {count} hedef rol değiştirilmeyecek; diğer işlemler devam edecek.",
                                count=kept_hierarchy_roles))
        if skipped_channels:
            lines.append(self.t("Kopyalanmayacak özel kanallar: {count} (tür 20 ve bağlı kanallar)", count=len(skipped_channels)))
        lines.extend("• " + self.translated_event(warning) for warning in value["warnings"])
        self.set_text(self.summary, "\n".join(lines))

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
                        self.set_status("Alanlar değişti; tekrar incele.")
                        self.set_preview_visible(False)
                        self.refresh_copy()
                        continue
                    self.plan = value
                    self.set_preview_visible(True)
                    self.render_plan(value)
                    self.set_status("Önizleme hazır · Değişiklik yapılmadı")
                    self.append_log("Önizleme hazır. Henüz hiçbir şey değiştirilmedi.")
                    self.edit_button.focus_set()
                elif kind == "done":
                    self.plan = None
                    self.animate_progress(1)
                    self.set_preview_visible(False)
                    self.set_status("Tamamlandı · Son yapı ve izin kontrolü geçti")
                    self.append_log("Kopyalama tamamlandı. Yapı yedeği: {backup}", backup=value["backup"])
                    self.clear_token()
                    if value["deletion_failures"] or value.get("permission_failures", 0):
                        self.set_status("Aktarım tamamlandı · Silme veya kanal izinleriyle ilgili uyarılar var")
                        if value["deletion_failures"]:
                            self.append_log("Uyarı: {count} silme adımı başarısız oldu. Hedefte {roles} eski rol ve {channels} eski kanal kaldı.", error=True,
                                            count=value["deletion_failures"], roles=value["remaining_roles"], channels=value["remaining_channels"])
                        if value.get("permission_failures", 0):
                            self.append_log("Uyarı: {count} kanal rol izni uygulanamadı. Güvenlik için ilgili kanallarda @everyone VIEW_CHANNEL engeli korunmuş olabilir.", error=True,
                                            count=value["permission_failures"])
                else:
                    self.plan = None
                    self.set_preview_visible(False)
                    self.set_status("İşlem durdu · Yeniden incelemeden devam edilmez")
                    self.append_log(value, error=True)
                    messagebox.showerror(self.t("İşlem durdu"), self.translated_event(value), parent=self)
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
        self.set_status("Durdurma istendi · Devam eden isteğin bitmesi bekleniyor")

    def open_terminal(self):
        if self.busy or self.demo:
            return
        try:
            if getattr(sys, "frozen", False):
                executable = Path(sys.executable).with_name("Sunucu-Kopyalama_v1.1.0_CLI.exe")
                if not executable.is_file():
                    messagebox.showinfo(self.t("Terminal modu"), self.t("CLI EXE dosyasını Bot EXE ile aynı klasöre koy ve tekrar dene."), parent=self)
                    return
                command = [str(executable)]
            else:
                command = [sys.executable, str(Path(__file__).with_name("cli.py"))]
            subprocess.Popen(command, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        except OSError:
            messagebox.showerror(self.t("Terminal açılamadı"), self.t("Terminal sürümünü ayrı bir CMD penceresinden çalıştırabilirsin."), parent=self)

    def open_backups(self):
        try:
            (BASE / "backups").mkdir(parents=True, exist_ok=True)
            os.startfile(BASE / "backups")
        except OSError:
            messagebox.showerror(self.t("Klasör açılamadı"), str(BASE / "backups"), parent=self)

    def close(self):
        if self.busy:
            self.stop()
            messagebox.showinfo(self.t("Durduruluyor"), self.t("Durdurma istendi. Tamamlanan silme/oluşturma işlemleri geri alınmaz. İstek bittikten sonra pencereyi kapatabilirsin."), parent=self)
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
        # Verify the same controls, sample IDs and masked token survive both locales.
        sample_inputs = (app.token.get(), app.source.get(), app.target.get())
        summary_tr = app.summary.get("1.0", "end")
        assert app.language == "tr" and app.preference_file is None
        app.append_log("Önizleme hazır. Henüz hiçbir şey değiştirilmedi.")
        app.language_button.invoke()
        app.update()
        assert app.language == "en" and "Server Copier" in app.title()
        assert app.preview_button.cget("text") == "Preview"
        assert "Source: " in app.summary.get("1.0", "end")
        assert "Preview ready." in app.log_view.get("1.0", "end")
        assert app.preview_panel.winfo_ismapped() and not app.connection_form.winfo_ismapped()
        assert app.copy_button.cget("state") == "disabled"
        assert (app.token.get(), app.source.get(), app.target.get()) == sample_inputs
        assert app.token_entry.cget("show") == "•"
        app.language_button.invoke()
        app.update()
        assert app.language == "tr" and app.preview_button.cget("text") == "Önizle"
        assert app.summary.get("1.0", "end") == summary_tr
        assert (app.token.get(), app.source.get(), app.target.get()) == sample_inputs
        assert "Önizleme hazır." in app.log_view.get("1.0", "end")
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
            path.write_text(json.dumps({"gui": "ok", "auth_mode": auth_mode, "token_masked": True, "copy_disabled": True, "animations": "enabled", "extra_confirmation": "removed", "logo": "ok", "collapsible_log": True, "languages": ["tr", "en"], "network": "not used"}), encoding="utf-8")
        return
    App(demo="--demo" in sys.argv, auth_mode=auth_mode, persist_language=True).mainloop()


if __name__ == "__main__":
    main()
