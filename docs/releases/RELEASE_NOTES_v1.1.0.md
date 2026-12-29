# Sunucu Kopyalama v1.1.0

- Kompakt masaüstü arayüzünde bot token’i, kaynak ve hedef kimlikleri tek formda yer alır. **Önizle** ile planı kontrol edin; yalnızca doğru hedefi gördüğünüzde **Hedefi sil ve kopyala** ile devam edin. Ayrıntılar **İşlem günlüğü**, yerel yapı yedekleri **Yedekler** altında bulunur.
- **Dil:** Grafik arayüzün üst çubuğundaki **EN** düğmesi İngilizceye, **TR** düğmesi Türkçeye geçirir. İlk açılış Türkçedir; aktarım sürerken dil düğmesi geçici olarak devre dışıdır. CLI Türkçe kalır.
- **Windows simgesi:** Bot ve CLI EXE dosyaları Dosya Gezgini’nde uygulama logosunu taşır; grafik arayüz aynı logoyu pencere başlığında, Alt+Tab ve görev çubuğunda kullanır. Windows Terminal’in kendi simgesi değişmez.
- Terminal EXE: etkileşimli menü, gizli bot token girişi, salt okunur plan, hedef ID onayı, ilerleme, iptal ve yapı yedekleri.
- İşlem sırasında bağlantı alanları kilitlenir; iptal yeni API isteklerini durdurur. Açık `@everyone` görünürlük engelleri, gizli kanallar oluşturulurken korunur ve doğrulanır.
- Bot API modu yeni kaynak çalıştırmalarında varsayılandır. Kişisel hesap token'iyle CLI oluşturulmadı; eski sürümler arşivde kalır.
- Yapı yedeği mesajları veya üyeleri içermez; hedefteki silmeler geri alınamaz.

Windows 10/11 (64 bit) için ayrı Bot ve CLI EXE dosyaları [GitHub Releases](https://github.com/tsdevfrostyts/Discord-Sunucu-Kopyalama/releases/tag/v1.1.0) üzerinden indirilebilir. İkisi aynı kopyalama motorunu kullanır. Gerçek Discord sunucularında test yapmak için yetki ve kendi bot token’iniz gerekir.
