"""Small, explicit Turkish/English catalogue for the graphical application.
Only catalogue patterns are translated. Guild names, IDs and paths are values.
"""
from pathlib import Path

# Turkish is the source locale and default for fresh or unreadable preferences.
EN = {
    "Sunucu Kopyalayıcı": "Server Copier",
    "Kullanıcı": "User",
    "Bot": "Bot",
    "Terminal": "Terminal",
    "Yedekler": "Backups",
    "Sunucuları seç": "Select servers",
    "Bot kaynak kanalları görebilmeli ve hedef sunucuda yönetici olmalı.": "The bot needs access to the source channels and administrator permissions on the target server.",
    "Kullanıcı hesabı otomasyonu yerine bot modunu kullanın.": "Use bot mode instead of automating a user account.",
    "Bot token’i": "Bot token",
    "Hesap token’i": "Account token",
    "Göster": "Show",
    "Gizle": "Hide",
    "Kaynak sunucu ID’si": "Source server ID",
    "Hedef sunucu ID’si": "Target server ID",
    "Önizle": "Preview",
    "Bu adım sunucuları değiştirmez.": "Previewing does not change either server.",
    "Aktarım önizlemesi": "Transfer preview",
    "Silinen kanalların mesajları geri alınamaz. Yedek yalnızca sunucu yapısını içerir.": "Messages in deleted channels cannot be recovered. The backup contains the server structure only.",
    "Bilgileri düzenle": "Edit details",
    "Hedefi sil ve kopyala": "Erase target and copy",
    "Durdur": "Stop",
    "İşlem günlüğü  +": "Activity log  +",
    "Günlüğü gizle  −": "Hide log  −",
    "Hazır": "Ready",
    "Örnek önizleme · Ağ bağlantısı kapalı": "Sample preview · Offline",
    "Sunucular inceleniyor…": "Checking servers…",
    "Kopyalanıyor · Lütfen pencereyi açık tut": "Copying · Keep this window open",
    "Beklenmeyen hata nedeniyle işlem durdu. Kısmi değişiklik olabilir; yeniden önizleyin. Token hiçbir hata kaydına yazılmadı.": "An unexpected error stopped the operation. Some changes may have been applied; preview again. No token was written to any error log.",
    "Önizleme başlatılamadı": "Preview could not start",
    "Kontrol edilemedi": "Unable to check servers",
    "Alanlar değişti; tekrar incele.": "Details changed; preview again.",
    "Önizleme hazır · Değişiklik yapılmadı": "Preview ready · No changes made",
    "Önizleme hazır. Henüz hiçbir şey değiştirilmedi.": "Preview ready. No changes have been made.",
    "Tamamlandı · Son yapı ve izin kontrolü geçti": "Done · Structure and permissions verified",
    "Kopyalama tamamlandı. Yapı yedeği: {backup}": "Copy complete. Structure backup: {backup}",
    "Aktarım tamamlandı · Silme veya kanal izinleriyle ilgili uyarılar var": "Transfer complete · See warnings about deletions or channel permissions",
    "Uyarı: {count} silme adımı başarısız oldu. Hedefte {roles} eski rol ve {channels} eski kanal kaldı.": "Warning: failed deletions: {count}. Old roles remaining: {roles}; old channels remaining: {channels}.",
    "Uyarı: {count} kanal rol izni uygulanamadı. Güvenlik için ilgili kanallarda @everyone VIEW_CHANNEL engeli korunmuş olabilir.": "Warning: channel role permissions not applied: {count}. For safety, @everyone may still be denied VIEW_CHANNEL in the affected channels.",
    "İşlem durdu · Yeniden incelemeden devam edilmez": "Stopped · Preview again before continuing",
    "İşlem durdu": "Operation stopped",
    "Durdurma istendi · Devam eden isteğin bitmesi bekleniyor": "Stop requested · Waiting for the current request to finish",
    "Terminal modu": "Terminal mode",
    "CLI EXE dosyasını Bot EXE ile aynı klasöre koy ve tekrar dene.": "Place the CLI executable in the same folder as the bot executable, then try again.",
    "Terminal açılamadı": "Could not open the terminal",
    "Terminal sürümünü ayrı bir CMD penceresinden çalıştırabilirsin.": "You can run the CLI in a separate Command Prompt window.",
    "Klasör açılamadı": "Could not open the folder",
    "Durduruluyor": "Stopping",
    "Durdurma istendi. Tamamlanan silme/oluşturma işlemleri geri alınmaz. İstek bittikten sonra pencereyi kapatabilirsin.": "Stop requested. Items already deleted or created will not be rolled back. Close this window after the current request finishes.",
    "Kaynak: {name} ({id}) · {roles} rol, {categories} kategori, {channels} kanal": "Source: {name} ({id}) · Roles: {roles}; categories: {categories}; channels: {channels}",
    "Hedef: {name} ({id}) · {roles} rol ve {channels} kanal için silme denenecek": "Target: {name} ({id}) · Deletion will be attempted. Roles: {roles}; channels: {channels}",
    "Yalnızca rol bazlı kanal izinleri aktarılır. Kişisel izinler ve sunucu ayarları aktarılmaz.": "Only role-based channel permissions are copied. Individual permissions and server settings are not copied.",
    "Rol hiyerarşisi nedeniyle {count} hedef rol değiştirilmeyecek; diğer işlemler devam edecek.": "Target roles protected by the role hierarchy: {count}. These will be left unchanged; other steps will continue.",
    "Kopyalanmayacak özel kanallar: {count} (tür 20 ve bağlı kanallar)": "Special channels excluded: {count} (type 20 and linked channels)",
}

DEMO_TR = "Kaynak: Atölye Topluluğu\nAktarılacak: 12 rol, 4 kategori, 18 kanal.\n\nHedef: Yeni Atölye\nSilme denenecek: 3 rol ve 2 kanal."
EN[DEMO_TR] = "Source: Atölye Topluluğu\nTo copy: 12 roles, 4 categories and 18 channels.\n\nTarget: Yeni Atölye\nScheduled for deletion: 3 roles and 2 channels."


def ui_text(message, language, **values):
    translated = EN.get(message, message) if language == "en" else message
    return translated.format(**values) if values else translated


def read_language(path: Path):
    try:
        return "en" if path.read_text(encoding="ascii").strip() == "en" else "tr"
    except (OSError, UnicodeError):
        return "tr"


def save_language(path: Path, language):
    if language not in {"tr", "en"}:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(language + "\n", encoding="ascii")
    except OSError:
        pass  # A read-only profile must not prevent switching for this session.
