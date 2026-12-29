# Sunucu Kopyalama

<a href="https://buymeacoffee.com/tsdevfrostyts"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee — DevFrosty’ye destek ol" width="180"></a>

Windows 10/11 (64-bit) için Discord sunucularının **rol, kategori, kanal ve rol bazlı kanal izinlerini** aktarmaya yardımcı olan açık kaynaklı masaüstü uygulaması.

[![XERJ Corpus Hub contributor](https://hub.xerj.org/contributors/tsdevfrostyts/badge.svg)](https://hub.xerj.org/contributors/tsdevfrostyts)

**XERJ katkı profili:** [DevFrosty](https://hub.xerj.org/contributors/tsdevfrostyts)

Projeyi faydalı bulduysanız gönüllü olarak gelişimine destek olabilirsiniz.

## v1.1.0 — Yeni arayüz ve terminal modu

Yeni sürüm iki bağımsız kullanım biçimi sunar:

- **Bot (GUI):** Tek pencerede bot token’ini, kaynak ve hedef sunucu kimliklerini girin. **Önizle** hedefe dokunmadan aktarım planını gösterir. Gerektiğinde **İşlem günlüğü** ile ayrıntıları açabilirsiniz. **Terminal** ayrı CLI’yi açar; token aktarılmaz.
- **Dil:** Grafik arayüzün üst çubuğundaki **EN** düğmesi İngilizceye, **TR** düğmesi Türkçeye geçirir. İlk açılış Türkçedir; aktarım sürerken dil düğmesi geçici olarak devre dışıdır. CLI Türkçe kalır.
- **Windows simgesi:** Bot ve CLI EXE dosyaları Dosya Gezgini’nde uygulama logosunu taşır; grafik arayüz aynı logoyu pencere başlığında, Alt+Tab ve görev çubuğunda kullanır. Windows Terminal’in kendi simgesi değişmez.
- **CLI (terminal):** CMD veya PowerShell üzerinde numaralı menü. Grafik arayüz ve Python kurulumu gerekmeyen ayrı konsol EXE.
- Her iki yeni paket aynı resmî Discord bot API motorunu kullanır. Discord kişisel hesap otomasyonunu [yasaklar](https://support.discord.com/hc/en-us/articles/115002192352-Automated-User-Accounts-Self-Bots); yeni terminal modu kişisel kullanıcı token'ini kabul etmez.
- İptal yeni istekleri durdurur, gönderilmiş bir isteği geri alamaz. Kaynak kanalda açık `@everyone VIEW_CHANNEL` engeli bulunuyorsa oluşturma anında koruma uygulanır; diğer rol izinleri tüm kanallar sıralandıktan sonra eklenir. Ayrıntılar [Discord API kanal oluşturma rehberinde](https://docs.discord.com/developers/resources/guild#create-guild-channel).

v1.1.0 için ayrı Bot ve CLI EXE dosyaları bulunur. Eski sürümler GitHub Releases arşivinde kalır.

## İndirme

**Güncel sürüm: v1.1.0** · [Tüm sürümleri ve indirmeleri aç](https://github.com/tsdevfrostyts/Discord-Sunucu-Kopyalama/releases)

| Dosya | Ne zaman kullanılmalı? |
|---|---|
| [Bot sürümü – Sunucu-Kopyalama_v1.1.0_Bot.exe](https://github.com/tsdevfrostyts/Discord-Sunucu-Kopyalama/releases/download/v1.1.0/Sunucu-Kopyalama_v1.1.0_Bot.exe) | **Önerilen.** Ayrı bir Discord botu ile çalışır. |
| [Terminal sürümü – Sunucu-Kopyalama_v1.1.0_CLI.exe](https://github.com/tsdevfrostyts/Discord-Sunucu-Kopyalama/releases/download/v1.1.0/Sunucu-Kopyalama_v1.1.0_CLI.exe) | CMD veya PowerShell üzerinde ayrı, etkileşimli konsol uygulaması. |
| [SHA256SUMS.txt](https://github.com/tsdevfrostyts/Discord-Sunucu-Kopyalama/releases/download/v1.1.0/SHA256SUMS.txt) | İki EXE dosyasının SHA-256 bütünlük değerleri. |

**Normal kullanım için Bot sürümünü seçin.** İndirilen EXE tek başına çalışır; son kullanıcıların Python, Git, Node.js veya npm kurması gerekmez. Dosyayı indirin ve açın. Kaynak koddan çalıştırmak veya kendi EXE dosyanızı üretmek istiyorsanız aşağıdaki CMD kurulumunu izleyin.

## CMD üzerinden kurulum (kaynak kod)

Bu proje Python ile yazılmıştır. Kurulum için **Python 3.14** ve depoyu indirmek için **Git** gerekir. Node.js ve npm bu projede kullanılmaz.

### 1. Python ve Git'i yükleyin

Windows Komut İstemi'ni (CMD) açın. Bilgisayarınızda `winget` varsa aşağıdaki komutları çalıştırın:

```cmd
winget install --id Python.Python.3.14 -e
winget install --id Git.Git -e
```

Kurulum bittikten sonra CMD penceresini kapatıp yeniden açın. Sürümleri kontrol edin:

```cmd
python --version
git --version
```

Python sürümü `3.14.x` olmalıdır. `winget` komutu bulunamıyorsa Windows'taki **App Installer / Uygulama Yükleyicisi** bileşenini Microsoft Store üzerinden yükleyin. Python veya Git yeni kurulduysa PATH değişikliklerinin uygulanması için yeni bir CMD penceresi açın.

### 2. Depoyu indirin ve sanal ortamı hazırlayın

Aşağıdaki komutları CMD'de sırayla çalıştırın. İlk `cd` komutu depoyu kullanıcı klasörünüze indirir; farklı bir klasör tercih ediyorsanız önce o klasöre geçebilirsiniz.

```cmd
cd /d "%USERPROFILE%"
git clone --branch main https://github.com/tsdevfrostyts/Discord-Sunucu-Kopyalama.git
cd Discord-Sunucu-Kopyalama
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Uygulamayı başlatın

```cmd
.venv\Scripts\python.exe app.py --bot-mode
```

Kaynak kod doğrudan `app.py` ile çalıştırıldığında Bot modu varsayılandır. `--bot-mode` parametresi de aynı modu açıkça seçer. Sanal ortamı etkinleştirmeniz gerekmez; komutlar proje içindeki Python ortamını doğrudan kullanır. Böylece bilgisayarınızdaki diğer Python projelerinin paketleri etkilenmez.

### İsteğe bağlı: EXE dosyalarını kendiniz oluşturun

Proje kök klasöründeyken CMD'de çalıştırın:

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

`build.ps1` gerekli sanal ortamı ve bağımlılıkları hazırlar, otomatik testleri çalıştırır, ardından Bot GUI ve CLI EXE dosyalarını ayrı ayrı üretir ve paketlenmiş uygulamaları kontrol eder. Çıktılar `dist` klasörüne yazılır. Derleme için Python 3.14 ve internet bağlantısı gerekir.

## Terminal üzerinden kullanım

Kaynak koddan çalıştırma:

```cmd
.venv\Scripts\python.exe cli.py
```

Paket derlendiğinde `dist\Sunucu-Kopyalama_v1.1.0_CLI.exe` dosyasını CMD veya PowerShell'den çalıştırabilir ya da doğrudan açabilirsin. GUI ile birlikte kullanmak için Bot ve CLI EXE dosyalarını aynı klasöre koy.

| Seçim | İşlev |
| --- | --- |
| 1 | Bağlantı bilgilerini gir/değiştir (gizli bot token'i, kaynak ve hedef ID). |
| 2 | Sunucuları salt okunur incele. |
| 3 | Aktarım planını, öğe sayılarını ve uyarıları göster. |
| 4 | Hedefi sil ve kopyala; hedef ID'sini tam olarak yazarak onayla. |
| 5 | Yapı yedeği konumunu göster veya aç. |
| 6 | Yardım. |
| 7 | Bellekteki bağlantı bilgilerini temizle. |
| 0 | Çıkış. |

Token komut satırı argümanı veya dosyası olarak verilmez. `Ctrl+C` işlemi durdurur; tamamlanmış değişiklikler geri alınmaz. Aktarım için yeni önizleme ve açık onay gerekir. Bu nedenle terminal etkileşimsiz/pipeline yöntemiyle işlem başlatmaz. Aynı hedefte GUI ve CLI üzerinden eşzamanlı aktarım başlatma. `--help` ve `--self-check` ağ bağlantısı kullanmadan çalışır.

## Botu Discord'a hazırlama

Bot sürümünü kullanmak için kendi Discord uygulamanızı oluşturmanız gerekir:

1. [Discord Developer Portal](https://discord.com/developers/applications) üzerinden **New Application** ile uygulama oluşturun ve **Bot** bölümünden bot ekleyin.
2. **Bot** bölümündeki token'i alın. Token'i kimseyle paylaşmayın ve README'ye, ekran görüntüsüne ya da komut satırına yazmayın.
3. **OAuth2 → URL Generator** bölümünde `bot` kapsamını seçerek bot davet bağlantısını oluşturun. Botu hem kaynak hem hedef sunucuya ekleyin.
4. **Kaynak sunucuda:** Botun kopyalanacak bütün kategori ve kanalları görebilmesi gerekir (`View Channel`).
5. **Hedef sunucuda:** Botun `Administrator` yetkisi olmalıdır. Ayrıca botun en üst rolünü, değiştirilmesini istediğiniz hedef rollerin üzerine taşıyın. Discord rol hiyerarşisi nedeniyle botun en üst rolüyle aynı veya daha yukarıda olan hedef roller korunur; bot bu rolleri silemez veya düzenleyemez.

Bot token'i uygulamada maskeli gösterilir. Bot sürümünde token'in başına `Bot ` yazmak isteğe bağlıdır; uygulama gerekli yetkilendirme biçimini kendisi ekler.

## Grafik arayüzü kullanma

1. Uygulamanın Bot sürümünü açın ve bot token'ini girin.
2. Discord'da **Kullanıcı Ayarları → Gelişmiş → Geliştirici Modu** seçeneğini etkinleştirin. Kaynak ve hedef sunucuya sağ tıklayıp **Sunucu Kimliğini Kopyala** seçeneğiyle iki sunucunun ID'sini alın.
3. **Kaynak sunucu ID** alanına kopyalanacak sunucunun, **Hedef sunucu ID** alanına yapının aktarılacağı sunucunun ID'sini girin. İki ID aynı olamaz; bot iki sunucuda da üye olmalıdır.
4. **Önizle** ile aktarım planını oluşturun. Sunucu adlarını, silinmesi/oluşturulması beklenen rol ve kanal sayılarını ve uyarıları kontrol edin.
5. Her şey doğruysa **Hedefi sil ve kopyala** düğmesiyle aktarımı başlatın. İşlem sürerken uygulamayı kapatmayın; durdurma veya hata durumunda daha önce tamamlanan değişiklikler geri alınmaz.

## Neler aktarılır?

| Öğe | Davranış |
|---|---|
| Roller | Rol adı ve ana rengi aktarılır. Genel rol izinleri, entegrasyon bağlantıları ve diğer rol ayarları aktarılmaz. |
| Kategoriler | İsimleri ve sıraları aktarılır. |
| Metin ve ses kanalları | Kanal adı, türü, kategori bağlantısı ve sıralaması aktarılır. |
| Kanal izinleri | Yalnızca **rollere verilmiş kanal izinleri** aktarılır. Önce tüm kanallar oluşturulur ve sıralanır; tam rol izinleri daha sonra uygulanır. v1.1.0 sürümünde açık `@everyone` görünürlük engelleri oluşturma sırasında korunur. |
| Forum kanalları | Forum kanalı olarak oluşturulur; forum etiketleri ve ek forum ayarları aktarılmaz. |
| Duyuru ve medya kanalları | Normal metin kanalına dönüştürülür. |
| Sahne kanalları | Normal ses kanalına dönüştürülür. |

**Aktarılmayanlar:** Mesajlar, üyeler, kişiye özel kanal izinleri, genel rol yetkileri, emojiler, sunucu ayarları ve kural/moderasyon kanalı atamaları. Discord'un desteklemediği `20` kanal türü ve bu kanala bağlı alt kanallar atlanır. Uygulama Discord'un API ve sunucu limitlerini aşmaya çalışmaz.

## Önemli: hedef sunucuda değişiklik yapılır

Kopyalama, hedef sunucudaki silinebilir mevcut kanal ve rolleri kaldırmayı dener; ardından kaynak yapısını oluşturur. **Silinen bir kanalın mesajları da silinir ve bu uygulama mesajları yedeklemez.** İşlemi başlatmadan önce hedef sunucunun doğru olduğunu önizlemede mutlaka kontrol edin. GUI'de açıkça işaretlenmiş başlatma düğmesi kullanılır; terminalde hedef ID ile onay gerekir.

- Botun yönetemediği yüksek/eşit seviyedeki hedef roller, bot hesabına atanmış roller ve Discord tarafından yönetilen roller korunur.
- Bazı kanallar Discord'un sunucu özellikleri veya izinleri nedeniyle silinemeyebilir. Bu durumda işlem günlüğünde `SİLİNEMEDİ` uyarısı gösterilir; uygulama kalan adımlara devam edebilir.
- Discord `429` istek sınırı bildirdiğinde uygulama uzun süre otomatik beklemek yerine işlemi durdurur. Bildirilen süre dolmadan yeniden denemeyin.
- İptal, ağ kesintisi veya API hatası daha önce tamamlanmış silme/oluşturma adımlarını geri almaz. Kısmi aktarım oluşabilir; hedef sunucuyu Discord'da kontrol edin.

## Yerel yedekler

Aktarım öncesinde kaynak ve hedef sunucu yapısının JSON yedeği oluşturulur. Yedekler:

```text
%LOCALAPPDATA%\SunucuKopyalayici\backups
```

v1.1.0 sürümünde bu klasöre **Yedekler** düğmesinden veya terminal menüsünden ulaşabilirsiniz. Yedekler rol/kanal isimleri, kimlikleri ve izin bilgileri gibi sunucu yapı verilerini içerir. **Mesajları, üyeleri veya silinen içeriği kurtarmaz; otomatik geri yükleme özelliği değildir.** Paylaşmadan önce içeriğini inceleyin.

## Gizlilik ve güvenlik

- Uygulama telemetri, reklam veya geliştiriciye analiz verisi gönderme işlevi içermez.
- Dil seçimi yerel olarak `%LOCALAPPDATA%\SunucuKopyalayici\ui-language.txt` dosyasına yalnızca `tr` veya `en` değeri olarak yazılır; token veya sunucu kimliği bu dosyada saklanmaz.
- Token yalnızca uygulama belleğinde tutulur; diske veya işlem günlüğüne yazılmaz. Discord API isteklerinde doğrudan `discord.com` adresine gönderilir. Başarılı aktarım tamamlandığında veya uygulama kapatıldığında temizlenir.
- Yerel JSON yedekleri bilgisayarınızda kalır. Bunlar sunucu kimlikleri, rol/kanal yapısı ve izin bilgileri içerebildiği için herkese açık paylaşılmamalıdır.
- Açık kaynak olması veya bir antivirüs taramasının temiz çıkması tek başına güvenlik garantisi değildir. Kaynak kodunu inceleyebilir ve yalnızca resmi GitHub Releases sayfasından indirme yapabilirsiniz.

### Windows SmartScreen veya antivirüs uyarıları

Uygulama Python ile yazılır ve PyInstaller kullanılarak tek EXE halinde paketlenir. PyInstaller tek dosya uygulamaları çalışırken bazı bileşenleri Windows geçici klasöründeki `_MEI*` dizinine çıkarabilir; bu paketleme davranışı bazı güvenlik ürünlerinin sezgisel kurallarıyla eşleşebilir. Projenin yayın derlemesinde UPX kullanılmaz. Bununla birlikte bu bilgi, herhangi bir antivirüs uyarısının kesinlikle yanlış olduğunu kanıtlamaz.

Mevcut yayın iş akışında Windows'un güvenilir bir sertifika otoritesi tarafından doğrulanmış kod imzası adımı bulunmaz. Bu nedenle Windows yayıncıyı doğrulayamayabilir veya SmartScreen uyarısı gösterebilir. **Uyarıyı aşmak için Windows Defender'ı kapatmanız, antivirüs korumasını devre dışı bırakmanız veya kök sertifika yüklemeniz istenmez.** Emin değilseniz dosyayı çalıştırmayın.

[PyInstaller: tek dosyalı uygulamanın çalışma şekli](https://pyinstaller.org/en/stable/operating-mode.html#how-the-one-file-program-works) · [Microsoft: SmartScreen itibar sistemi](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation)

[22 Ekim 2026 tarihli VirusTotal bağlantısı](https://www.virustotal.com/gui/file/b9c54eead0fea243b368639011d29ff5e5dbafe5241ce958bf526e023d947737/detection) **v1.0.1** dosyasına aittir; güncel v1.1.0 EXE dosyası için tarama sonucu olarak değerlendirilmemelidir.

## Sürüm notları

- **[v1.1.0](docs/releases/RELEASE_NOTES_v1.1.0.md):** Yeni GUI, CLI, iptal ve gizlilik koruması.
- **[v1.0.7](docs/releases/RELEASE_NOTES_v1.0.7.md):** Botun rol hiyerarşisi nedeniyle yönetemediği hedef roller güvenli biçimde korunur; diğer aktarım adımları devam eder.
- **[v1.0.6](docs/releases/RELEASE_NOTES_v1.0.6.md):** Kullanıcı ve Bot için iki ayrı EXE, bot token doğrulaması ve bot yetki kontrolleri.
- **[v1.0.5](docs/releases/RELEASE_NOTES_v1.0.5.md):** İstek sınırı ve kanal oluşturma sırasına ilişkin düzeltmeler.
- **[v1.0.4](docs/releases/RELEASE_NOTES_v1.0.4.md):** Hedefte hesaba atanmış rollerin korunması.
- **[v1.0.3](docs/releases/RELEASE_NOTES_v1.0.3.md):** Kanal izinleriyle ilgili Discord API `50013` hatası için düzeltmeler.
- **[v1.0.2](docs/releases/RELEASE_NOTES_v1.0.2.md):** Desteklenmeyen kanal türü `20` ve bağlı kanalların güvenli biçimde atlanması.

## Test ve doğrulama

[v1.1.0 Windows doğrulama iş akışı](https://github.com/tsdevfrostyts/Discord-Sunucu-Kopyalama/actions/runs/52454601256) başarıyla tamamlandı. Derleme `test_copier`, `test_ui` ve `test_cli` testlerini çalıştırır; Bot ve CLI EXE'lerini ayrı ayrı derler, Windows sürüm bilgilerini ve paketlenmiş giriş noktalarını kontrol eder. Testler sahte Discord API yanıtlarıyla yapılır; bu, her olası gerçek sunucu yapılandırmasında canlı aktarımın test edildiği anlamına gelmez.

## Depo yapısı

- `app.py`: masaüstü uygulamasının giriş noktası ve arayüz akışı.
- `copier.py`: Discord API bağlantısı, önizleme, aktarım ve doğrulama işlemleri.
- `modern_ui.py` ve `assets/`: arayüz bileşenleri ve görsel dosyalar.
- `docs/releases/`: sürüm geçmişi ve her sürümün değişiklik notları.
- `packaging/`: Windows EXE sürüm bilgileri; Bot ve CLI.
- `cli.py`: grafik arayüz gerektirmeyen etkileşimli bot menüsü.
- `test_copier.py`, `test_ui.py`, `test_cli.py`: aktarım, GUI ve terminal regresyon testleri.
- `build.ps1`: test, Windows EXE derleme ve paket öz denetim adımları.

## Lisans ve üçüncü taraf bileşenler

Proje [MIT lisansı](LICENSE) altındadır. Arayüz ve diğer bileşenlerin lisansları [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) dosyasında listelenir. Bu proje Discord tarafından desteklenmez veya onaylanmaz.
