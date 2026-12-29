"""Compact two-state workstation. Discord calls and transfer safety live in app/copier."""
import time
import tkinter as tk
from pathlib import Path

import customtkinter as ctk

from i18n_ui import DEMO_TR, EN
from win_icon import prepare_app_identity, apply_window_icon


COLORS = {
    "bg": "#181b1a", "panel": "#181b1a", "input": "#222624",
    "border": "#535b56", "line": "#383e3a", "text": "#f4f4eb",
    "muted": "#bbc1b9", "accent": "#c4d8a6", "primary": "#354935",
    "primary_hover": "#40573e", "danger": "#8b3439", "danger_hover": "#9c3a40",
    "disabled": "#343936", "warning": "#f1c6a8", "focus": "#c4d8a6",
}


class Motion:
    def __init__(self, root):
        self.root = root
        self.jobs = {}

    def animate(self, key, start, end, setter, duration=180):
        self.cancel(key)
        began = time.monotonic()

        def tick():
            t = min(1, (time.monotonic() - began) * 1000 / duration)
            setter(start + (end - start) * (1 - (1 - t) ** 3))
            if t < 1:
                self.jobs[key] = self.root.after(16, tick)
            else:
                self.jobs.pop(key, None)
        tick()

    def cancel(self, key):
        if key in self.jobs:
            self.root.after_cancel(self.jobs.pop(key))

    def finish(self):
        for key in tuple(self.jobs):
            self.cancel(key)


class ModernWindow(ctk.CTk):
    def __init__(self):
        prepare_app_identity()
        ctk.set_appearance_mode("dark")
        super().__init__()
        self.asset_dir = Path(__file__).resolve().parent / "assets"
        apply_window_icon(self, self.asset_dir)
        self.localized_widgets = []
        self.minsize(650, 510)
        self.geometry("736x560")
        self.configure(fg_color=COLORS["bg"])
        self.motion = Motion(self)
        self.progress_target = 0
        self.log_expanded = False
        self.disclosure_slots = {}
        self.bind("<Escape>", lambda event: self.stop() if self.busy else None)

    def label(self, parent, text="", size=14, color="text", bold=False, **kwargs):
        widget = ctk.CTkLabel(parent, text=self.t(text), height=22, text_color=COLORS[color],
                            font=("Segoe UI", size, "bold" if bold else "normal"),
                            anchor="w", **kwargs)

        if text in EN:
            self.localized_widgets.append((widget, text))
        return widget

    def frame(self, parent):
        return ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)

    def line(self, parent, row):
        ctk.CTkFrame(parent, height=1, corner_radius=0, fg_color=COLORS["line"]).grid(
            row=row, column=0, columnspan=3, sticky="ew")

    def button(self, parent, text, command, variant="quiet", **kwargs):
        fg, hover, border, weight = {
            "quiet": ("transparent", COLORS["input"], 0, "normal"),
            "outline": ("transparent", COLORS["input"], 1, "normal"),
            "primary": (COLORS["primary"], COLORS["primary_hover"], 1, "bold"),
            "danger": (COLORS["danger"], COLORS["danger_hover"], 0, "bold"),
        }[variant]
        edge = COLORS["focus"] if variant == "primary" else COLORS["border"]
        button = ctk.CTkButton(parent, text=self.t(text), command=command,
                               width=kwargs.pop("width", 100), height=kwargs.pop("height", 44),
                               font=("Segoe UI", 14, weight), corner_radius=6,
                               text_color=COLORS["text"], text_color_disabled="#aab0a7",
                               fg_color=fg, hover_color=hover, border_width=border, border_color=edge, **kwargs)
        if text in EN:
            self.localized_widgets.append((button, text))
        tk.Frame.configure(button, takefocus=True)

        def activate(_):
            button.invoke()
            return "break"

        for sequence in ("<Return>", "<space>"):
            tk.Misc.bind(button, sequence, activate, add="+")
        tk.Misc.bind(button, "<FocusIn>", lambda _: button.configure(border_width=2, border_color=COLORS["focus"]), add="+")
        tk.Misc.bind(button, "<FocusOut>", lambda _: button.configure(border_width=border, border_color=edge), add="+")
        return button

    def entry(self, parent, variable, **kwargs):
        field = ctk.CTkEntry(parent, textvariable=variable, height=46, corner_radius=6,
                             fg_color=COLORS["input"], text_color=COLORS["text"],
                             border_width=1, border_color=COLORS["border"], font=("Consolas", 15), **kwargs)
        field.bind("<FocusIn>", lambda _: field.configure(border_color=COLORS["focus"]))
        field.bind("<FocusOut>", lambda _: field.configure(border_color=COLORS["border"]))
        return field

    def disclosure(self, widget, **slot):
        # Keep unscaled grid geometry. CTk replays its last placement at a
        # monitor/DPI change; native Tk grid_remove() alone unmasks such widgets.
        self.disclosure_slots[widget] = slot
        widget.grid(**slot)

    def set_visible(self, widget, visible):
        if visible:
            widget.grid(**self.disclosure_slots[widget])
        else:
            widget.grid_forget()

    def build_ui(self, demo):
        is_bot = self.auth_mode == "bot"
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = self.frame(self)
        header.grid(row=0, column=0, sticky="ew", padx=26, pady=(12, 10))
        header.grid_columnconfigure(1, weight=1)
        self.logo_image = tk.PhotoImage(file=str(self.asset_dir / "logo-32.png"), master=self)
        self.logo_label = tk.Label(header, image=self.logo_image, bg=COLORS["bg"], bd=0)
        self.logo_label.grid(row=0, column=0, padx=(0, 10))
        self.label(header, "Sunucu Kopyalayıcı", size=16, bold=True).grid(row=0, column=1, sticky="w")
        self.terminal_button = self.button(header, "Terminal", self.open_terminal, width=82,
                                          state="disabled" if demo else "normal")
        self.terminal_button.grid(row=0, column=2, padx=(0, 4))
        self.backup_button = self.button(header, "Yedekler", self.open_backups, width=82)
        self.backup_button.grid(row=0, column=3)
        # The button names the available alternative; it never rebuilds the form.
        self.language_button = self.button(header, "", self.toggle_language, variant="outline", width=48, height=34)
        self.language_button.configure(text="EN" if self.language == "tr" else "TR")
        self.language_button.grid(row=0, column=4, padx=(8, 0))
        self.line(self, 1)

        self.content = ctk.CTkScrollableFrame(self, corner_radius=0, fg_color="transparent",
                                              scrollbar_button_color=COLORS["line"],
                                              scrollbar_button_hover_color=COLORS["border"])
        self.content.grid(row=2, column=0, sticky="nsew", padx=(28, 12), pady=(3, 0))
        self.content.grid_columnconfigure(0, weight=1)
        # Reserve the scrollbar gutter so neither workspace shifts sideways on
        # disclosure. Show the thumb only when the page actually scrolls.
        scrollbar = self.content._scrollbar
        last_visible = None
        def sync_scrollbar(first, last):
            nonlocal last_visible
            scrollbar.set(first, last)
            visible = float(last) - float(first) < .999
            color = COLORS["line"] if visible else COLORS["bg"]
            if visible != last_visible:
                last_visible = visible
                scrollbar.configure(button_color=color, button_hover_color=COLORS["border"] if visible else color)
        self.content._parent_canvas.configure(yscrollcommand=sync_scrollbar)
        form = self.connection_form = self.frame(self.content)
        self.disclosure(form, row=0, column=0, sticky="ew", padx=(0, 7), pady=(14, 16))
        form.grid_columnconfigure(0, weight=1)
        self.label(form, "Sunucuları seç", size=27, bold=True).grid(row=0, column=0, sticky="w")
        hint = ("Bot kaynak kanalları görebilmeli ve hedef sunucuda yönetici olmalı."
                if is_bot else "Kullanıcı hesabı otomasyonu yerine bot modunu kullanın.")
        self.label(form, hint, color="muted", wraplength=540, justify="left").grid(
            row=1, column=0, sticky="w", pady=(3, 17))
        self.label(form, "Bot token’i" if is_bot else "Hesap token’i", bold=True).grid(row=2, column=0, sticky="w")
        token_row = self.frame(form)
        token_row.grid(row=3, column=0, sticky="ew", pady=(5, 15))
        token_row.grid_columnconfigure(0, weight=1)
        self.token_entry = self.entry(token_row, self.token, show="•")
        self.token_entry.grid(row=0, column=0, sticky="ew")
        self.show_token = tk.BooleanVar(value=False)
        self.token_toggle = self.button(token_row, "Göster", self.toggle_token, variant="outline", width=73, height=46)
        self.token_toggle.grid(row=0, column=1, padx=(8, 0))
        # These are ids, not names. The middle marker is decoration, never an action.
        route = self.frame(form)
        route.grid(row=4, column=0, sticky="ew")
        route.grid_columnconfigure((0, 2), weight=1, uniform="ids")
        self.fields = [self.token_entry]
        for col, title, variable in ((0, "Kaynak sunucu ID’si", self.source), (2, "Hedef sunucu ID’si", self.target)):
            self.label(route, title, bold=True).grid(row=0, column=col, sticky="w")
            field = self.entry(route, variable)
            field.grid(row=1, column=col, sticky="ew", pady=(5, 0))
            self.fields.append(field)
        self.label(route, "→", size=20, color="accent").grid(row=1, column=1, padx=11)
        actions = self.frame(form)
        actions.grid(row=5, column=0, sticky="ew", pady=(22, 0))
        actions.grid_columnconfigure(1, weight=1)
        self.preview_button = self.button(actions, "Önizle", self.inspect, "primary", width=126, height=48)
        self.preview_button.grid(row=0, column=0)
        self.label(actions, "Bu adım sunucuları değiştirmez.", size=13, color="muted").grid(
            row=0, column=1, sticky="w", padx=14)

        review = self.preview_panel = self.frame(self.content)
        self.disclosure(review, row=0, column=0, sticky="ew", padx=(0, 7), pady=(14, 16))
        review.grid_columnconfigure(0, weight=1)
        self.label(review, "Aktarım önizlemesi", size=27, bold=True).grid(row=0, column=0, sticky="w")
        self.summary = ctk.CTkTextbox(review, height=135, fg_color=COLORS["bg"], text_color=COLORS["text"],
                                      font=("Segoe UI", 14), border_width=0, corner_radius=0, border_spacing=0,
                                      wrap="word", state="disabled", scrollbar_button_color=COLORS["border"])
        self.summary.grid(row=1, column=0, sticky="ew", pady=(12, 14))
        self.line(review, 2)
        self.warning_label = self.label(review, "Silinen kanalların mesajları geri alınamaz. Yedek yalnızca sunucu yapısını içerir.",
                                        color="warning", size=14, wraplength=550, justify="left")
        self.warning_label.grid(row=3, column=0, sticky="w", pady=(12, 11))
        approval = self.frame(review)
        approval.grid(row=4, column=0, sticky="ew")
        approval.grid_columnconfigure(1, weight=1)
        self.edit_button = self.button(approval, "Bilgileri düzenle", self.edit_inputs, "outline", width=140, height=48)
        self.edit_button.grid(row=0, column=0, sticky="w")
        self.copy_button = self.button(approval, "Hedefi sil ve kopyala", self.copy, "danger",
                                       width=185, height=48, state="disabled")
        self.copy_button.configure(fg_color=COLORS["disabled"])
        self.copy_button.grid(row=0, column=1, sticky="e")
        self.set_preview_visible(False)

        self.line(self, 3)
        tray = self.frame(self)
        tray.grid(row=4, column=0, sticky="ew", padx=26, pady=(6, 9))
        tray.grid_columnconfigure(0, weight=1)
        self.status_label = self.label(tray, textvariable=self.status, size=13, color="muted", justify="left", wraplength=350)
        self.status_label.grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.stop_button = self.button(tray, "Durdur", self.stop, "outline", width=83, state="disabled")
        self.disclosure(self.stop_button, row=0, column=1, sticky="e", padx=(0, 6))
        self.log_toggle = self.button(tray, "İşlem günlüğü  +", self.toggle_log, width=136)
        self.log_toggle.grid(row=0, column=2, sticky="e")
        track = self.progress_strip = self.frame(tray)
        self.disclosure(track, row=1, column=0, columnspan=3, sticky="ew", pady=(2, 4))
        track.grid_columnconfigure(0, weight=1)
        self.bar = ctk.CTkProgressBar(track, height=5, progress_color=COLORS["accent"], fg_color=COLORS["line"])
        self.bar.set(0)
        self.bar.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.percent = self.label(track, "", size=12, color="muted")
        self.percent.grid(row=0, column=1)
        self.set_busy_chrome(False)
        self.log_view = ctk.CTkTextbox(tray, height=117, fg_color=COLORS["input"], text_color=COLORS["text"],
                                       font=("Consolas", 13), corner_radius=6, border_spacing=8,
                                       wrap="word", state="disabled", scrollbar_button_color=COLORS["border"])
        self.disclosure(self.log_view, row=2, column=0, columnspan=3, sticky="ew", pady=(5, 3))
        self.log_view.tag_config("error", foreground="#ff6b7d")
        self.set_visible(self.log_view, False)
        self.bind("<FocusIn>", self.ensure_focus_visible, add="+")
        if demo:
            self.token.set("demo-token-no-network")
            self.source.set("111111111111111111")
            self.target.set("222222222222222222")
            self.set_text(self.summary, self.t(DEMO_TR))
            self.set_preview_visible(True)
            self.set_status("Örnek önizleme · Ağ bağlantısı kapalı")

    def toggle_token(self):
        self.show_token.set(not self.show_token.get())
        self.sync_token_mask()

    def sync_token_mask(self):
        self.token_entry.configure(show="" if self.show_token.get() else "•")
        self.token_toggle.configure(text=self.t("Gizle" if self.show_token.get() else "Göster"))

    def set_preview_visible(self, visible):
        self.preview_visible = bool(visible)
        hidden, shown = ((self.connection_form, self.preview_panel) if visible
                         else (self.preview_panel, self.connection_form))
        self.set_visible(hidden, False)
        self.set_visible(shown, True)
        self.content._parent_canvas.yview_moveto(0)

    def toggle_log(self):
        self.set_log_expanded(not self.log_expanded)

    def set_log_expanded(self, expanded):
        self.log_expanded = bool(expanded)
        if self.log_expanded:
            self.set_visible(self.log_view, True)
            self.log_view.see("end")
        else:
            self.set_visible(self.log_view, False)
        self.log_toggle.configure(text=self.t("Günlüğü gizle  −" if expanded else "İşlem günlüğü  +"))

    def set_busy_chrome(self, busy):
        self.set_visible(self.stop_button, busy)
        self.set_visible(self.progress_strip, busy)

    def ensure_focus_visible(self, event):
        if str(event.widget).startswith(str(self.content) + "."):
            self.scroll_to_widget(event.widget)

    def scroll_to_widget(self, widget):
        if not widget.winfo_ismapped():
            return
        canvas = self.content._parent_canvas
        y = widget.winfo_rooty() - canvas.winfo_rooty()
        bottom = y + widget.winfo_height()
        delta = y - 6 if y < 6 else bottom - canvas.winfo_height() + 6 if bottom > canvas.winfo_height() - 6 else 0
        if delta:
            canvas.yview_moveto((canvas.canvasy(0) + delta) / max(1, self.content.winfo_height()))

    def animate_progress(self, fraction):
        self.progress_target = max(0, min(1, fraction))
        self.percent.configure(text=self.progress_text())
        self.motion.animate("progress", self.bar.get(), self.progress_target, self.bar.set, 180)

    def progress_text(self):
        n = round(self.progress_target * 100)
        return f"{n}%" if self.language == "en" else f"%{n}"
