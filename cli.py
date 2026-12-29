"""Consent-gated terminal interface for the official Discord bot API."""
import argparse
import getpass
import json
import os
import sys
import threading
import unicodedata
import warnings
from pathlib import Path

from copier import Cancelled, CopyError, DiscordAPI, execute, guild_id, preview

BASE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SunucuKopyalayici"


def safe_text(value):
    """Prevent server-controlled text from executing terminal escape sequences."""
    return "".join(c if unicodedata.category(c)[0] != "C" else " " for c in str(value))


def masked_prompt(prompt):
    # getpass may fall back to an echoing input stream if no terminal is available.
    # Treat that condition as an error, rather than allowing a credential to echo.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return getpass.getpass(prompt)


class Terminal:
    def __init__(self, input_fn=input, secret_fn=masked_prompt, output=print,
                 api_factory=DiscordAPI, backups=None):
        self.input = input_fn
        self.secret = secret_fn
        self.output = output
        self.api_factory = api_factory
        self.backups = Path(backups) if backups is not None else BASE / "backups"
        self.api = self.plan = None
        self.source = self.target = ""
        self.cancel = threading.Event()
        self._secret = ""

    def say(self, value):
        text = str(value)
        if self._secret:
            # Also redact a token copied into an unusual server name/error.
            for secret in (self._secret, (self._secret[4:].strip() if self._secret.lower().startswith("bot ") else self._secret)):
                if secret:
                    text = text.replace(secret, "[GİZLİ]")
        # Keep layout newlines controlled by the application; sanitize remote text.
        self.output(safe_text(text))

    def reset(self):
        self.plan = self.api = None
        self.source = self.target = self._secret = ""
        self.cancel.clear()

    def setup(self):
        self.reset()
        token = self.secret("Discord bot token'i (gizli): ").strip()
        self._secret = token
        try:
            source = guild_id(self.input("Kaynak sunucu ID: "))
            target = guild_id(self.input("Hedef sunucu ID: "))
            if source == target:
                raise CopyError("Kaynak ve hedef aynı sunucu olamaz.")
            self.api = self.api_factory(token, self.cancel, self.say, auth_mode="bot")
            self.source, self.target = source, target
            self.say("Bağlantı bilgileri hazır. Henüz ağ isteği yapılmadı.")
        except BaseException:
            self.reset()
            raise
        finally:
            del token

    def inspect(self):
        self.plan = None
        if self.api is None:
            self.say("Önce 1 ile bağlantı bilgilerini gir.")
            return
        self.cancel.clear()
        self.say("Salt okunur önizleme...")
        self.plan = preview(self.api, self.source, self.target)
        self.show_preview()

    def show_preview(self):
        if self.plan is None:
            self.say("Geçerli bir önizleme yok.")
            return
        plan = self.plan
        source, target = plan["source"], plan["target"]
        channels = plan["copy_channels"]
        categories = sum(c["type"] == 4 for c in channels)
        protected = set(plan.get("protected_role_ids", [])) | set(plan.get("unmanageable_role_ids", []))
        delete_roles = sum(r["id"] != plan["target_id"] and not r.get("managed")
                           and r["id"] not in protected for r in target["roles"])
        self.say(f"Kaynak: {source['guild']['name']} ({plan['source_id']})")
        self.say(f"  {len(source['roles']) - 1} rol | {categories} kategori | {len(channels) - categories} kanal")
        self.say(f"Hedef: {target['guild']['name']} ({plan['target_id']})")
        self.say(f"  Silme denenecek: {delete_roles} rol | {len(target['channels'])} kanal")
        if plan["skipped_channels"]:
            self.say(f"  Atlanacak kaynak kanalları: {len(plan['skipped_channels'])}")
        for warning in plan["warnings"]:
            self.say("UYARI: " + warning)
        self.say("Yalnızca rol bazlı kanal izinleri taşınır. Mesajlar, üyeler ve kişisel izinler aktarılmaz.")

    def transfer(self):
        if self.plan is None:
            self.say("Kopyalamadan önce 2 ile önizleme yap.")
            return
        plan = self.plan
        self.show_preview()
        self.say("DİKKAT: Hedefteki roller ve kanallar silinebilir; kanal mesajları kalıcı kaybolur.")
        self.say("Yapı yedeği mesajları içermez ve otomatik geri yükleme sağlamaz.")
        self.say("Yalnızca her iki sunucuda yetkin varsa ve hedefi silmeye iznin varsa devam et.")
        confirm = self.input("Onay için hedef sunucu ID'sini aynen yaz (boş bırak = vazgeç): ").strip()
        if confirm != plan["target_id"]:
            self.say("Onay eşleşmedi. Hiçbir değişiklik yapılmadı.")
            return
        self.plan = None
        self.cancel.clear()
        result = execute(self.api, plan, self.backups, self.say,
                         lambda done, total: self.say(f"İlerleme: {done}/{total} (%{round(100 * done / max(1, total))})"))
        self.say(f"Yapı yedeği: {result['backup']}")
        deletion = result["deletion_failures"]
        permissions = result.get("permission_failures", 0)
        if deletion or permissions:
            self.say(f"UYARILI BİTTİ: {deletion} silme, {permissions} kanal izni başarısız.")
            self.say(f"Kalan eski roller: {result['remaining_roles']} | kanallar: {result['remaining_channels']}")
        else:
            self.say("TAMAMLANDI: Son yapı ve izin kontrolü geçti.")
        self.reset()

    def show_backups(self):
        self.say(f"Yapı yedeklerinin konumu: {self.backups}")
        if not self.backups.is_dir():
            self.say("Henüz yapı yedeği oluşmadı.")
        elif os.name == "nt" and self.input("Klasörü aç? [e/H]: ").strip().lower() == "e":
            os.startfile(self.backups)

    def help(self):
        self.say("Botu iki sunucuya ekle; kaynakta gerekli View Channel erişimi, hedefte Administrator yetkisi gerekir.")
        self.say("Bot rolünün yönetilecek rollerin üzerinde olması önerilir. Yönetilen roller korunur.")
        self.say("Discord Gelişmiş > Geliştirici Modu ile sunucu ID'lerini kopyala.")
        self.say("Yalnızca resmî Discord bot token'i kullan; kişisel hesap token'i desteklenmez.")
        self.say("Önizleme salt okunurdur. Aktarım sırasında Ctrl+C durdurur; önceki işlemleri geri almaz.")

    def run(self):
        self.say("SUNUCU KOPYALAMA | Terminal | Discord Bot")
        self.help()
        try:
            while True:
                state = "Önizleme hazır" if self.plan is not None else "Bağlantı hazır" if self.api else "Bağlantı yok"
                self.say("")
                self.say(f"Durum: {state}")
                if self.api:
                    self.say(f"Kaynak: {self.source} -> Hedef: {self.target}")
                for label in ("1. Bağlantı bilgilerini gir/değiştir", "2. Sunucuları incele",
                              "3. Önizlemeyi göster", "4. Hedefi sil ve kopyala",
                              "5. Yapı yedekleri", "6. Yardım",
                              "7. Bağlantıyı temizle", "0. Çıkış"):
                    self.say(label)
                try:
                    choice = self.input("Seçim: ").strip()
                    if choice == "0":
                        return 0
                    actions = {"1": self.setup, "2": self.inspect, "3": self.show_preview,
                               "4": self.transfer, "5": self.show_backups, "6": self.help, "7": self.reset}
                    action = actions.get(choice)
                    if action:
                        action()
                    else:
                        self.say("Geçersiz seçim. Menüden bir rakam gir.")
                except KeyboardInterrupt:
                    self.cancel.set()
                    self.plan = None
                    self.say("Durdurma istendi. Tamamlanan değişiklikler geri alınmadı. Son isteğin sonucu belirsiz olabilir; yeniden önizleyin.")
                    return 130
                except EOFError:
                    return 0
                except (CopyError, Cancelled) as exc:
                    self.plan = None
                    self.say("İşlem durdu: " + str(exc))
                except getpass.GetPassWarning:
                    self.reset()
                    self.say("Gizli giriş bu terminalde mümkün değil. Etkileşimli bir terminal kullan.")
                    return 2
                except Exception:
                    self.plan = None
                    self.say("Beklenmeyen hata. Kısmi değişiklik olabilir; yeniden önizleyin. Ayrıntılar güvenlik için gösterilmedi.")
        finally:
            self.reset()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Discord Sunucu Kopyalama - bot tabanlı terminal menüsü")
    parser.add_argument("--self-check", action="store_true", help="Ağ kullanmadan terminal paketini kontrol et")
    args = parser.parse_args(argv)
    # Respect existing terminal encoding; never crash when a console/font cannot
    # represent a Turkish character. Python's Windows ConsoleIO is Unicode.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    if args.self_check:
        print(json.dumps({"cli": "ok", "auth_mode": "bot", "network": "not used"}))
        return 0
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Etkileşimli terminal gerekli. Gizli token girişi yönlendirilmiş akışta desteklenmez.", file=sys.stderr)
        return 2
    return Terminal().run()


if __name__ == "__main__":
    raise SystemExit(main())
