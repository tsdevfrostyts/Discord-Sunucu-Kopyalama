import time
import tkinter as tk
from pathlib import Path

import customtkinter as ctk


COLORS = {
    "bg": "#0b1019", "sidebar": "#111925", "panel": "#1a2434", "input": "#101824",
    "border": "#41516b", "text": "#f7f9ff", "muted": "#b6c2d5", "accent": "#a7b7ff",
    "primary": "#454fb9", "primary_hover": "#505ac5", "subtle": "#283853", "success": "#90e2bd", "danger": "#a62d43",
    "danger_hover": "#b8334c", "warning": "#f3c786", "focus": "#a7b4ff",
}


class Motion:
    def __init__(self, root):
        self.root = root
        self.jobs = {}

    def animate(self, key, start, end, setter, duration=180):
        if key in self.jobs:
            self.root.after_cancel(self.jobs.pop(key))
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
        for job in tuple(self.jobs.values()):
            self.root.after_cancel(job)
        self.jobs.clear()


class ModernWindow(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        ctk.set_widget_scaling(1.0)
        ctk.set_window_scaling(1.0)
        super().__init__()
        self.asset_dir = Path(__file__).resolve().parent / "assets"
        try:
            self.iconbitmap(str(self.asset_dir / "app.ico"))
        except tk.TclError:
            pass
        self.title("Sunucu Kopyalayıcı")
        self.geometry(f"{min(1220, self.winfo_screenwidth() - 70)}x{min(870, self.winfo_screenheight() - 100)}")
        self.minsize(1000, 700)
        self.configure(fg_color=COLORS["bg"])
        self.motion = Motion(self)
        self.progress_target = 0
        self.active_stage = 0
        self.bind("<Escape>", lambda event: self.stop() if self.busy else None)

    def label(self, parent, text="", size=13, color="text", bold=False, **kwargs):
        return ctk.CTkLabel(parent, text=text, text_color=COLORS.get(color, color),
                            font=("Segoe UI", size, "bold" if bold else "normal"), anchor="w", **kwargs)

    def card(self, parent):
        return ctk.CTkFrame(parent, fg_color=COLORS["panel"], corner_radius=18,
                            border_width=1, border_color="#293247")

    def button(self, parent, text, command, variant="secondary", **kwargs):
        base = COLORS["primary"] if variant == "primary" else COLORS["danger"] if variant == "danger" else "#263047"
        hover = COLORS["primary_hover"] if variant == "primary" else COLORS["danger_hover"] if variant == "danger" else "#37445f"
        button = ctk.CTkButton(parent, text=text, command=command, height=kwargs.pop("height", 48), corner_radius=10,
                               fg_color=("#3c2433" if variant == "danger" else "#263047") if kwargs.get("state") == "disabled" else base,
                               hover=False, text_color=COLORS["text"],
                               text_color_disabled="#a0abc0", font=("Segoe UI", 13, "bold"), **kwargs)
        tk.Frame.configure(button, takefocus=True)
        def paint(target):
            current = button.cget("fg_color")
            if not isinstance(current, str) or not current.startswith("#"):
                current = base
            a = tuple(int(current[i:i + 2], 16) for i in (1, 3, 5))
            b = tuple(int(target[i:i + 2], 16) for i in (1, 3, 5))
            self.motion.animate(str(button), 0, 1, lambda t: button.configure(fg_color="#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))), 130)
        button.bind("<Enter>", lambda event: paint(hover) if button.cget("state") == "normal" else None)
        button.bind("<Leave>", lambda event: paint(base) if button.cget("state") == "normal" else None)
        for sequence in ("<Return>", "<space>"):
            tk.Misc.bind(button, sequence, lambda event, b=button: b.invoke(), add="+")
        tk.Misc.bind(button, "<FocusIn>", lambda event: button.configure(border_width=2, border_color=COLORS["focus"]), add="+")
        tk.Misc.bind(button, "<FocusOut>", lambda event: button.configure(border_width=0), add="+")
        return button

    def entry(self, parent, variable, placeholder="", **kwargs):
        field = ctk.CTkEntry(parent, textvariable=variable, placeholder_text=placeholder,
                             height=48, corner_radius=10, fg_color=COLORS["input"],
                             border_color=COLORS["border"], border_width=1,
                             text_color=COLORS["text"], font=("Segoe UI", 14), **kwargs)
        field.bind("<FocusIn>", lambda event: field.configure(border_color=COLORS["focus"], border_width=2))
        field.bind("<FocusOut>", lambda event: field.configure(border_color=COLORS["border"], border_width=1))
        return field

    def build_ui(self, demo):
        is_bot = getattr(self, "auth_mode", "user") == "bot"
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        header = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)
        logo = ctk.CTkFrame(header, width=52, height=52, corner_radius=14, fg_color=COLORS["sidebar"])
        logo.grid(row=0, column=0, rowspan=2, padx=(24, 14), pady=18)
        logo.grid_propagate(False)
        self.logo_image = tk.PhotoImage(file=str(self.asset_dir / "logo.png"))
        self.logo_label = tk.Label(logo, image=self.logo_image, bg=COLORS["sidebar"], borderwidth=0)
        self.logo_label.place(relx=.5, rely=.5, anchor="center")
        self.label(header, "SUNUCU KOPYALAMA", size=11, color="accent", bold=True).grid(row=0, column=1, sticky="sw", pady=(13, 0))
        self.label(header, "Aktarım merkezi", size=26, bold=True).grid(row=1, column=1, sticky="nw", pady=(0, 13))
        mode = "BOT MODU" if is_bot else "KULLANICI MODU"
        self.label(header, mode, size=12, color="muted", bold=True).grid(row=0, column=2, rowspan=2, padx=12)
        self.backup_button = self.button(header, "Yapı yedekleri", self.open_backups, width=150)
        self.terminal_button = self.button(header, "Terminal", self.open_terminal, width=112,
                                           state="disabled" if demo else "normal")
        self.terminal_button.grid(row=0, column=3, rowspan=2, padx=(0, 10), pady=16)
        self.backup_button.grid(row=0, column=4, rowspan=2, padx=(0, 24), pady=16)

        flow = ctk.CTkFrame(self, fg_color="transparent")
        flow.grid(row=1, column=0, sticky="ew", padx=24, pady=(18, 10))
        flow.grid_columnconfigure((0, 1, 2), weight=1, uniform="flow")
        self.steps = []
        for i, (title, description) in enumerate((("Bağlantı", "Kimlik ve sunucular"), ("Önizleme", "Kontrol ve uyarılar"), ("Aktarım", "Uygula ve doğrula"))):
            row = ctk.CTkFrame(flow, fg_color=COLORS["panel"], corner_radius=12, border_width=1, border_color=COLORS["border"])
            row.grid(row=0, column=i, sticky="ew", padx=(0, 10 if i < 2 else 0))
            number = self.label(row, f"0{i + 1}", size=15, color="muted", bold=True, width=38)
            number.grid(row=0, column=0, rowspan=2, padx=(12, 4), pady=13)
            heading = self.label(row, title, size=15, bold=True)
            heading.grid(row=0, column=1, sticky="w", pady=(9, 0))
            self.label(row, description, size=11, color="muted").grid(row=1, column=1, sticky="w", pady=(0, 9))
            self.steps.append((row, number, heading))

        self.content = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0,
                                              scrollbar_button_color=COLORS["border"])
        self.content.grid(row=2, column=0, sticky="nsew", padx=(24, 18), pady=(0, 8))
        self.content.grid_columnconfigure(0, weight=3, uniform="body")
        self.content.grid_columnconfigure(1, weight=2, uniform="body")
        connection = self.card(self.content)
        connection.grid(row=0, column=0, sticky="nsew", padx=(0, 14), pady=(0, 14))
        connection.grid_columnconfigure(0, weight=1)

        self.label(connection, "Bağlantı bilgileri", size=20, bold=True).grid(sticky="w", padx=22, pady=(20, 3))
        self.label(connection, "Yalnızca yetkili olduğun sunucuları seç.", color="muted", size=12).grid(sticky="w", padx=22, pady=(0, 18))
        self.label(connection, "Bot token’i" if is_bot else "Hesap token’i", size=13, bold=True).grid(sticky="w", padx=22)
        self.token_entry = self.entry(connection, self.token, "Bot token’i" if is_bot else "Kullanıcı token’i", show="•")
        self.token_entry.grid(sticky="ew", padx=22, pady=(6, 8))
        self.show_token = tk.BooleanVar()
        self.token_toggle = ctk.CTkCheckBox(connection, text="Token’i göster", variable=self.show_token,
             command=lambda: self.token_entry.configure(show="" if self.show_token.get() else "•"),
             font=("Segoe UI", 12), text_color=COLORS["muted"], checkbox_width=20, checkbox_height=20,
             corner_radius=5, border_width=1, fg_color=COLORS["primary"], border_color=COLORS["border"])
        self.token_toggle.grid(sticky="w", padx=22, pady=(2, 16))
        servers = ctk.CTkFrame(connection, fg_color="transparent")
        servers.grid(sticky="ew", padx=22)
        servers.grid_columnconfigure((0, 1), weight=1, uniform="servers")
        self.fields = [self.token_entry]
        for i, (title, var, placeholder) in enumerate((("KAYNAK SUNUCU", self.source, "Kopyalanacak sunucu ID"),
                                                        ("HEDEF SUNUCU", self.target, "Yapının taşınacağı sunucu ID"))):
            self.label(servers, title, size=12, color="accent" if i == 0 else "warning", bold=True).grid(row=0, column=i, sticky="w", padx=(0 if i == 0 else 10, 0))
            field = self.entry(servers, var, placeholder)
            field.grid(row=1, column=i, sticky="ew", padx=(0 if i == 0 else 10, 0), pady=(5, 12))
            self.fields.append(field)
        connection_hint = ("Bot iki sunucuda da üye olmalı. Kaynakta kanalları görme, hedefte yönetici yetkisi gerekir."
                           if is_bot else "Token dosyaya kaydedilmez. Bot modu tavsiye edilir.")
        self.connection_hint = self.label(connection, connection_hint, size=12, color="muted", wraplength=450, justify="left")
        self.connection_hint.grid(sticky="ew", padx=22, pady=(2, 16))
        self.preview_button = self.button(connection, "Sunucuları incele", self.inspect, "primary")
        self.preview_button.grid(sticky="ew", padx=22, pady=(0, 20))

        review = self.card(self.content)
        review.grid(row=0, column=1, sticky="nsew", pady=(0, 14))
        review.grid_columnconfigure(0, weight=1)
        review.grid_rowconfigure(4, weight=1)
        self.label(review, "Aktarım planı", size=20, bold=True).grid(row=0, column=0, sticky="w", padx=22, pady=(20, 3))
        self.preview_caption = self.label(review, "Önizleme bekleniyor", size=12, color="muted", wraplength=310, justify="left")
        self.preview_caption.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 16))
        metrics = ctk.CTkFrame(review, fg_color="transparent")
        metrics.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 12))
        metrics.grid_columnconfigure((0, 1, 2), weight=1, uniform="metric")
        self.metrics = []
        for i, name in enumerate(("ROL", "KATEGORİ", "KANAL")):
            tile = ctk.CTkFrame(metrics, fg_color=COLORS["input"], corner_radius=10, border_width=1, border_color=COLORS["border"])
            tile.grid(row=0, column=i, sticky="nsew", padx=(0, 7 if i < 2 else 0))
            value = self.label(tile, "—", size=28, bold=True)
            value.pack(anchor="w", padx=9, pady=(10, 0))
            self.label(tile, name, size=10, color="muted", bold=True).pack(anchor="w", padx=9, pady=(0, 10))
            self.metrics.append(value)
        self.label(review, "ÖNİZLEME AYRINTILARI", size=12, color="accent", bold=True).grid(row=3, column=0, sticky="w", padx=22, pady=(4, 7))
        self.summary = ctk.CTkTextbox(review, height=148, fg_color=COLORS["input"], text_color=COLORS["text"],
                  font=("Segoe UI", 13), wrap="word", corner_radius=10, border_width=1, border_color=COLORS["border"],
                  scrollbar_button_color=COLORS["border"], state="disabled")
        self.summary.grid(row=4, column=0, sticky="nsew", padx=22, pady=(0, 20))
        self.set_text(self.summary, "Henüz sunucular incelenmedi.\n\nBağlantı bilgilerini gir ve önizleme oluştur. Bu işlem yalnızca okuma yapar.")

        approval = self.card(self.content)
        approval.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        approval.grid_columnconfigure(0, weight=1)
        self.label(approval, "Hedef sunucuyu değiştir", size=18, bold=True).grid(row=0, column=0, sticky="w", padx=22, pady=(16, 3))
        self.warning_label = self.label(approval, "Mevcut rol ve kanallar silinebilir. Silinen kanalların mesajları geri getirilemez.", size=13,
                    color="warning", wraplength=680, justify="left")
        self.warning_label.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 16))
        self.copy_button = self.button(approval, "Hedefi sil ve kopyala", self.copy, "danger", width=220, state="disabled")
        self.copy_button.grid(row=0, column=1, rowspan=2, sticky="e", padx=(8, 22), pady=16)

        activity = self.card(self.content)
        activity.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        activity.grid_columnconfigure(0, weight=1)
        self.label(activity, "İşlem günlüğü", size=18, bold=True).grid(row=0, column=0, sticky="w", padx=22, pady=(17, 0))
        self.percent = self.label(activity, "%0", size=14, color="accent", bold=True)
        self.percent.grid(row=0, column=1, sticky="e", padx=22, pady=(17, 0))
        self.bar = ctk.CTkProgressBar(activity, height=7, corner_radius=4, fg_color=COLORS["border"], progress_color=COLORS["accent"], mode="determinate")
        self.bar.set(0)
        self.bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=22, pady=(12, 8))
        self.status_label = self.label(activity, textvariable=self.status, color="muted", size=12, wraplength=680, justify="left")
        self.status_label.grid(row=2, column=0, sticky="ew", padx=22)
        self.stop_button = self.button(activity, "Durdur", self.stop, width=108, state="disabled")
        self.stop_button.grid(row=2, column=1, sticky="e", padx=22)
        self.log_view = ctk.CTkTextbox(activity, height=250, fg_color=COLORS["input"], text_color=COLORS["text"],
                                      font=("Consolas", 12), corner_radius=10, border_width=1, border_color=COLORS["border"],
                                      wrap="word", state="disabled")
        self.log_view.grid(row=3, column=0, columnspan=2, sticky="ew", padx=22, pady=(10, 18))
        self.log_view.tag_config("error", foreground="#ff6b7d")
        self.footer_notice = self.label(self.content,
            "Yedek yalnızca sunucu yapısını içerir. Mesajları veya üyeleri geri yüklemez." if is_bot else
            "Kullanıcı token’i otomasyonu Discord kurallarına aykırıdır; bot modunu kullanın.",
            size=12, color="muted", wraplength=820, justify="left")
        self.footer_notice.grid(row=3, column=0, columnspan=2, sticky="ew", padx=4, pady=(0, 8))

        footer = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], corner_radius=0)
        footer.grid(row=3, column=0, sticky="ew")
        footer.grid_columnconfigure(0, weight=1)
        self.label(footer, text="Önizleme salt okunur  ·  Token yerelde saklanmaz", size=12, color="muted").grid(row=0, column=0, sticky="w", padx=24, pady=12)
        self.badge = ctk.CTkLabel(footer, text="Hazır", height=30, width=135, corner_radius=8,
            fg_color=COLORS["subtle"], text_color=COLORS["success"], font=("Segoe UI", 12, "bold"))
        self.badge.grid(row=0, column=1, sticky="e", padx=24, pady=7)
        self.show_stage(0)
        self.bind_all("<FocusIn>", self.ensure_focus_visible, add="+")
        def adapt(_=None):
            if not self.winfo_exists():
                return
            available = max(760, self.content._parent_canvas.winfo_width())
            self.connection_hint.configure(wraplength=max(200, int(available * .60) - 70))
            self.preview_caption.configure(wraplength=max(175, int(available * .40) - 65))
            self.warning_label.configure(wraplength=max(260, available - 315))
            self.status_label.configure(wraplength=max(260, available - 195))
            self.footer_notice.configure(wraplength=max(280, available - 40))
        self.content._parent_canvas.bind("<Configure>", adapt, add="+")
        self.after_idle(adapt)
        if demo:
            self.token.set("demo-token-no-network")
            self.source.set("111111111111111111")
            self.target.set("222222222222222222")
            for widget, value in zip(self.metrics, (12, 4, 18)):
                widget.configure(text=str(value))
            self.preview_caption.configure(text="Örnek önizleme · Ağ bağlantısı kapalı")
            self.set_text(self.summary, "KAYNAK · Topluluk Sunucum\nHEDEF · Yeni Sunucum\n\n3 rol ve 2 kanal için silme denenecek.\nKategoriler, rol bazlı kanal izinleri ve rol sırası aktarılır.")
            self.show_stage(1, "Örnek")

    def show_stage(self, index, state="Hazır"):
        self.active_stage = index
        for i, (row, number, heading) in enumerate(self.steps):
            row.configure(fg_color=COLORS["subtle"] if i == index else COLORS["panel"], border_color=COLORS["accent"] if i == index else COLORS["border"])
            number.configure(text="✓" if i < index else f"0{i + 1}", text_color=COLORS["success"] if i < index else COLORS["accent"] if i == index else COLORS["muted"])
        self.badge.configure(text=state, fg_color="#1a2b29" if state in ("Hazır", "Tamamlandı") else COLORS["subtle"], text_color=COLORS["success"] if state in ("Hazır", "Tamamlandı") else COLORS["text"])

    def ensure_focus_visible(self, event):
        if str(event.widget).startswith(str(self.content) + "."):
            self.scroll_to_widget(event.widget)

    def scroll_to_widget(self, widget):
        canvas = self.content._parent_canvas
        y = widget.winfo_rooty() - canvas.winfo_rooty()
        bottom = y + widget.winfo_height()
        delta = y - 12 if y < 12 else bottom - canvas.winfo_height() + 12 if bottom > canvas.winfo_height() - 12 else 0
        if delta:
            canvas.yview_moveto((canvas.canvasy(0) + delta) / max(1, self.content.winfo_height()))

    def update_metrics(self, plan):
        channels = plan.get("copy_channels", plan["source"]["channels"])
        categories = sum(c["type"] == 4 for c in channels)
        values = (len(plan["source"]["roles"]) - 1, categories, len(channels) - categories)
        for widget, value in zip(self.metrics, values):
            widget.configure(text=str(value))
        self.preview_caption.configure(text="Kaynak sunucudan aktarılacak yapı")

    def animate_progress(self, fraction):
        self.progress_target = max(0, min(1, fraction))
        self.percent.configure(text=f"%{round(self.progress_target * 100)}")
        self.motion.animate("progress", self.bar.get(), self.progress_target, self.bar.set, 220)

    def reveal(self):
        self.motion.animate("reveal", .86, 1, lambda opacity: self.attributes("-alpha", opacity), 240)
