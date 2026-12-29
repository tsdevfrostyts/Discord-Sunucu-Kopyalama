"""English presentation of messages emitted by copier.py; no effect on the engine.

Match complete messages, never run substitutions over role names, paths or raw
remote errors. Keep unknown messages verbatim. Only known detail slots (and
not arbitrary strings inside user data) may contain a nested engine error.
"""
import re
from string import Formatter


_STATIC = {
    "Bilinmeyen kimlik doğrulama türü.":
        "Unknown authentication type.",
    "Bot sürümünde geçerli bir bot token’i girin (Bot ön eki isteğe bağlıdır).":
        "Enter a valid bot token in the bot edition (the Bot prefix is optional).",
    "Kullanıcı sürümünde kendi hesabınızın kullanıcı token’ini girin.":
        "The user edition requires your own account's user token.",
    "Token geçerli ASCII karakterlerinden oluşmalıdır.":
        "The token must contain only valid ASCII characters.",
    "Discord bekleme süresi geçersiz veya 10 dakikadan uzun; işlem durdu.":
        "Discord's retry delay was invalid or exceeded 10 minutes. The operation stopped.",
    "Durduruldu. Tamamlanan değişiklikler geri alınmadı.":
        "Stopped. Changes already made were not rolled back.",
    "Geçersiz API yolu.":
        "Invalid API path.",
    "API yanıtı boyut sınırını aştı; işlem durdu.":
        "The API response exceeded the size limit. The operation stopped.",
    "Discord 429 döndürdü; otomatik uzun bekleme yerine işlem durduruluyor.":
        "Discord returned HTTP 429. The operation is stopping rather than waiting automatically.",
    "Bağlantı kesildi veya zaman aşımı oluştu. Son isteğin sonucu belirsiz olabilir; tekrar önizleyin.":
        "The connection was lost or timed out. The last request may have taken effect; run the preview again.",
    "Discord yanıtı okunamadı. Son isteğin sonucu belirsiz olabilir; tekrar önizleyin.":
        "The Discord response could not be read. The last request may have taken effect; run the preview again.",
    "Sunucu ID’si 17–20 rakam olmalıdır. Discord > Gelişmiş > Geliştirici Modu’nu açıp sunucu ID’sini kopyalayın.":
        "The server ID must be 17–20 digits. In Discord, enable Developer Mode under Advanced, then copy the server ID.",
    "Bir kanal izninin rolü kaynak rol listesinde yok. İşlem durduruldu.":
        "A channel permission refers to a role missing from the source. The operation stopped.",
    "Bir kanalın üst kategorisi bulunamadı.":
        "A channel’s parent category could not be found.",
    "Kaynak ve hedef aynı sunucu olamaz.":
        "The source and destination must be different servers.",
    "Bot sürümünde bir Discord bot token’i kullanmalısınız.":
        "The bot edition requires a Discord bot token.",
    "Kullanıcı sürümünde kullanıcı token’i kullanın; bot token’i için Bot sürümünü açın.":
        "The user edition requires a user token. For a bot token, open the bot edition.",
    "Bot kaynak sunucuya eklenmemiş veya sunucuyu okumak için gerekli erişime sahip değil. Botu kaynak sunucuya ekleyin ve kanal görüntüleme erişimi verin.":
        "The bot is not in the source server or cannot read it. Add it to the source server and grant it View Channels access.",
    "Bot hedef sunucuya eklenmemiş veya sunucuyu okumak için gerekli erişime sahip değil. Botu hedef sunucuya ekleyin.":
        "The bot is not in the destination server or cannot read it. Add it to the destination server.",
    "Bot hedef sunucuda üye olarak bulunamadı. Botu hedef sunucuya ekleyip yeniden önizleyin.":
        "The bot could not be found as a member of the destination server. Add it and run the preview again.",
    "Botun hedef sunucuda Yönetici (Administrator) yetkisi yok. Bot rolüne Administrator verin; bot rolü korunacaktır. Hiçbir şey silinmedi.":
        "The bot lacks Administrator permission in the destination server. Grant Administrator to its role; that role will be preserved. Nothing was deleted.",
    "Hedef sunucuda Yönetici (Administrator) yetkisi gerekiyor. Bu hedefte işlem yapılmadı.":
        "Administrator permission is required in the destination server. No changes were made there.",
    "Kaynak @everyone rolü okunamadı.":
        "The source @everyone role could not be read.",
    "Hedefin Discord rol veya kanal sınırı aşılacak.":
        "The destination would exceed Discord’s role or channel limit.",
    "Botun rol hiyerarşisi güvenli sıralamaya yetmediği için yeni roller Discord'un varsayılanında bırakılacak; mevcut hedef rollerin sırası değiştirilmeyecek.":
        "The bot’s role is too low to reorder roles safely. New roles will keep Discord’s default positions; existing destination roles will not be reordered.",
    "Kaynak entegrasyon rolleri normal rol olarak oluşturulur; bot bağlantıları aktarılmaz.":
        "Source integration roles will be created as regular roles. Bot connections are not copied.",
    "Kişiye özel kanal izinleri atlanır; yalnızca rollere verilen kanal izinleri aktarılır.":
        "Member-specific channel permissions are skipped. Only role-based channel permissions are copied.",
    "Yerel yapı yedeği yazılamadı; hedefte hiçbir şey silinmedi.":
        "The local structure backup could not be written. Nothing was deleted from the destination.",
    "Son kontrolde rol/kanal listesi beklenenden farklı. İşlem kısmen tamamlanmış olabilir.":
        "The final role or channel list differed from the preview. The operation may be partially complete.",
    "Son kontrolde rol adı uyuşmadı.":
        "A role name did not match during final verification.",
    "Son kontrolde rol rengi uyuşmadı.":
        "A role color did not match during final verification.",
    "Son kontrolde rol sırası uyuşmadı. Hedefi Discord’da inceleyin.":
        "The role order did not match during final verification. Check the destination server in Discord.",
    "Son kontrolde kanal yapısı veya izinleri uyuşmadı. Hedefi Discord’da inceleyin.":
        "The channel structure or permissions did not match during final verification. Check the destination server in Discord.",
    "Son kontrolde kanal sırası uyuşmadı. Hedefi Discord’da inceleyin.":
        "The channel order did not match during final verification. Check the destination server in Discord.",
    "Kimlik doğrulama veya hesap önizlemeden sonra değişti. Yeniden önizleyin; hiçbir şey silinmedi.":
        "The authentication method or account changed after the preview. Run the preview again. Nothing was deleted.",
    "Hedefte hesabına atanmış roller önizlemeden sonra değişti. Yeniden önizleyin; hiçbir şey silinmedi.":
        "Roles assigned to this account on the destination changed after the preview. Run the preview again. Nothing was deleted.",
    "Silinemeyen öğeler nedeniyle Discord rol/kanal sınırı aşılacak. Kopyalama için hedefte yer açın.":
        "Items that could not be deleted would cause the destination to exceed Discord’s role or channel limit. Free up space before copying.",
    "Rol sıralaması aktarıldı.":
        "Role order copied.",
    "Rol sıralaması atlandı: bot hiyerarşi sınırları içindeki rollere dokunulmadı.":
        "Role reordering was skipped; hierarchy-protected roles were left untouched.",
    "Aktarılacak ek rol bulunmadı.":
        "No additional roles to copy.",
    "Gizli kanalın oluşturma yanıtında görünürlük engeli doğrulanamadı. İşlem durdu; hedef kanalı kontrol edin.":
        "Discord’s creation response did not confirm the private channel’s visibility restriction. The operation stopped. Check the destination channel.",
    "Tüm kategori ve kanalların sıralaması aktarıldı.":
        "The order of all categories and channels was copied.",
    "Son kontrol geçti: kopyalanan roller, kanallar ve izinler doğrulandı.":
        "Final check passed: copied roles, channels and permissions were verified.",
    "Discord tarafından yönetilen rol; devam ediliyor.":
        "Discord manages this role; continuing.",
    "Token geçersiz veya süresi dolmuş.":
        "The token is invalid or expired.",
    "Discord işlemi reddetti; yetkileri veya hesap doğrulamasını kontrol edin.":
        "Discord denied the request. Check permissions or account verification.",
    "Sunucu, kanal veya üye bulunamadı.":
        "The server, channel or member was not found.",
    "Discord işlemi tamamlamadı. Kısmi değişiklik olabilir; yeniden önizleyin.":
        "Discord did not complete the operation. Partial changes are possible; run the preview again.",
}

_TEMPLATES = (
    ("Desteklenmeyen kanal türü: {n}. Hedefte hiçbir şey silinmedi.",
     "Unsupported channel type: {n}. Nothing was deleted from the destination."),
    ("Kanal oluşturuldu ancak @everyone gizlilik izni uygulanamadı: {name}. Hedefte kanalı elle gizleyin. {error}",
     "The channel was created but its @everyone privacy restriction could not be applied: {name}. Manually hide this channel in the destination server. {error}"),
    ("İZİN AKTARILAMADI | Kanal: {name} · Rol ID: {id} · {error}.",
     "PERMISSION NOT COPIED | Channel: {name} · Role ID: {id} · {error}"),
    ("Kanal izni uygulanamadı: {name} · Rol ID {id}. {error}",
     "Could not apply channel permission: {name} · Role ID {id}. {error}"),
    ("Kanal izni uygulanırken bağlantı/işlem hatası: {name} · Rol ID {id}. {error}",
     "Connection or operation error applying channel permission: {name} · Role ID {id}. {error}"),
    ("GÜVENLİK UYARISI | {name}: Bazı rol izinleri uygulanamadı; hedef kanal izinlerini elle kontrol edin.",
     "SECURITY WARNING | {name}: Some role permissions could not be applied. Manually check the destination channel’s permissions."),
    ("En üst rolün ({n}. sıra), yönetilmesi gereken bazı hedef rollerin üzerinde değil: {name}. Aktarımdan önce hesabın en üst rolünü bu rollerin üstüne taşıyın. Hiçbir şey silinmedi.",
     "Your highest role (position {n}) is not above these destination roles: {name}. Move your highest role above them before copying. Nothing was deleted."),
    ("Kaynakta {n} rol oluşturulacak; hesabın en üst rolü {position}. sırada. Yeni rollerin hiyerarşide altına yerleşebilmesi için en üst rolünü en az {minimum}. sıraya taşıyın. Hiçbir şey silinmedi.",
     "Roles to create: {n}. Your highest role is at position {position}. Move it to at least position {minimum} so the new roles can be placed below it. Nothing was deleted."),
    ("Hedefte Discord tarafından yönetilen {n} entegrasyon rolü korunacak; bunlar silinemez.",
     "Discord-managed integration roles to keep: {n}. They cannot be deleted."),
    ("Hedefte Bot hesabına atanmış {n} rol silinmeyecek; kopyalama boyunca mevcut yetkilerin korunması için tutulacak.",
     "Roles assigned to the bot account on the destination: {n}. They will not be deleted, so its permissions are preserved during copying."),
    ("Hedefte Hesabına atanmış {n} rol silinmeyecek; kopyalama boyunca mevcut yetkilerin korunması için tutulacak.",
     "Roles assigned to your account on the destination: {n}. They will not be deleted, so your permissions are preserved during copying."),
    ("Rol hiyerarşisi nedeniyle {n} hedef rol değiştirilmeyecek ve silinmeyecek: {name}. Diğer aktarım adımları devam edecek.",
     "Destination roles protected by the role hierarchy: {n} ({name}). They will not be changed or deleted; other copy steps will continue."),
    ("{n} gizli kanal/kategori oluşturulurken @everyone VIEW_CHANNEL engeli korunacak; diğer rol izinleri sıralama sonrasında uygulanacak.",
     "Private channels/categories to create: {n}. The @everyone VIEW_CHANNEL deny stays in effect on creation; other role permissions are applied after reordering."),
    ("Discord'un belgelenmiş kanal türleri arasında bulunmayan 20 türündeki {n} kanal ve bunlara bağlı {count} kanal atlanacak.",
     "Undocumented type 20 channels to skip: {n}. Their dependent channels will also be skipped: {count}."),
    ("Korunan rolün bir özelliği dışarıdan değişti: {name}. Uygulama bu role yazma isteği göndermedi.",
     "A property of the protected role changed externally: {name}. The app sent no write request for this role."),
    ("Kaynak sunucunun rol/kanal yapısı önizlemeden sonra değişti. Yeniden önizleyin; hiçbir şey silinmedi.",
     "The source server’s roles or channels changed after the preview. Run the preview again. Nothing was deleted."),
    ("Hedef sunucunun rol/kanal yapısı önizlemeden sonra değişti. Yeniden önizleyin; hiçbir şey silinmedi.",
     "The destination server’s roles or channels changed after the preview. Run the preview again. Nothing was deleted."),
    ("Yapı yedeği kaydedildi: {path}",
     "Structure backup saved: {path}"),
    ("SİLİNEMEDİ | Rol: {name} ({id}): {error}",
     "NOT DELETED | Role: {name} ({id}): {error}"),
    ("SİLİNEMEDİ | Kanal: {name} ({id}): {error}",
     "NOT DELETED | Channel: {name} ({id}): {error}"),
    ("Rol silindi: {name}",
     "Role deleted: {name}"),
    ("Kanal silindi: {name}",
     "Channel deleted: {name}"),
    ("KOPYALANMADI | Kanal: {name} ({id}) · tür {n} veya atlanan üst kanal nedeniyle.",
     "NOT COPIED | Channel: {name} ({id}) · Skipped because of type {n} or a skipped parent channel."),
    ("KORUNDU | Rol: {name} ({id}) · Hesabına/Bot hesabına atanmış olduğu için silinmedi.",
     "PRESERVED | Role: {name} ({id}) · Assigned to the active account; not deleted."),
    ("KORUNDU | Rol: {name} ({id}) · Botun rol hiyerarşisi nedeniyle değiştirilmeyecek veya silinmeyecek.",
     "PRESERVED | Role: {name} ({id}) · The bot’s role hierarchy prevents changes or deletion."),
    ("Rol oluşturuldu: {name}",
     "Role created: {name}"),
    ("Kanal oluşturuldu: {name} · gizlilik engeli etkin",
     "Channel created: {name} · privacy restriction active"),
    ("Kanal oluşturuldu: {name}",
     "Channel created: {name}"),
    ("Kanal izinleri uygulandı: {name}",
     "Channel permissions applied: {name}"),
)

_FIELDS = {
    **dict.fromkeys(("n", "count", "position", "minimum", "id"), r"[0-9]+"),
    "name": r".*", "path": r".+", "error": r".+",
}


def _compile(template):
    pieces = []
    for literal, field, _, _ in Formatter().parse(template):
        pieces.append(re.escape(literal))
        if field:
            pieces.append(f"(?P<{field}>{_FIELDS[field]})")
    return re.compile("".join(pieces), re.DOTALL)


_RULES = tuple((_compile(tr), en) for tr, en in _TEMPLATES)
_HTTP = re.compile(r"(HTTP [0-9]{3}(?: / Discord -?[0-9]+)?: )(.+)", re.DOTALL)
_RATE = re.compile(
    r"İstek sınırına ulaşıldı\. Discord (?:bir bekleme süresi bildirdi|"
    r"(?P<delay>-?[0-9]+\.[0-9]+) saniye beklenmesini bildirdi)\."
    r"(?P<global> Global istek sınırı\.)? "
    r"İşlem uzun süre otomatik bekletilmeden durduruldu; belirtilen süre dolmadan yeniden denemeyin\."
)


def _detail(text):
    if text in _STATIC:
        return _STATIC[text]
    http = _HTTP.fullmatch(text)
    if http:
        prefix, hint = http.groups()
        if prefix.startswith("HTTP 429"):
            match = _RATE.fullmatch(hint)
            if match:
                delay = match["delay"]
                wait = ("Discord specified a wait but did not provide its duration."
                        if delay is None else f"Discord requested a wait of {delay} seconds.")
                scope = " This is a global rate limit." if match["global"] else ""
                return (f"{prefix}Rate limit reached. {wait}{scope} The operation stopped "
                        "instead of waiting automatically. Do not retry before the wait is over.")
        elif hint in _STATIC:
            return prefix + _STATIC[hint]
    return text


def translate_engine(text: str, lang: str) -> str:
    """Render a single raw engine event for the GUI. Other locales use the source."""
    if lang != "en":
        return text
    translated = _detail(text)
    if translated != text:
        return translated
    for pattern, english in _RULES:
        match = pattern.fullmatch(text)
        if match:
            values = match.groupdict()
            if "error" in values:
                values["error"] = _detail(values["error"])
            return english.format_map(values)
    return text
