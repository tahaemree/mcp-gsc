# GSC Read Only 1.0.0

Google Search Console verilerini Claude veya Codex ile incelemek için yerel MCP sunucusu. [Orijinal projenin](https://github.com/AminForou/mcp-gsc) bağımsız bir fork’udur. Google tarafından yayımlanmamıştır.

## Windows’ta kurulum

1. [Google Cloud](https://console.cloud.google.com/apis/library/searchconsole.googleapis.com) üzerinden kendi projende Search Console API’yi etkinleştir.
2. Google Auth Platform’da izin ekranını yapılandır. Uygulama test modundaysa hesabını test kullanıcısı olarak ekle. [İstemciler](https://console.cloud.google.com/auth/clients) sayfasında **Masaüstü uygulaması** türünü seç. JSON dosyasını yalnızca kendi hesabının eriştiği bir klasöre indir. Dosyayı sohbete veya Git’e yükleme.
3. Git ve [uv](https://docs.astral.sh/uv/getting-started/installation/) kuruluysa PowerShell’de aşağıdaki komutları çalıştır. Örnekteki dosya yolunu değiştir.

```powershell
git clone --branch v1.0.0 https://github.com/tahaemree/mcp-gsc.git
Set-Location mcp-gsc
uv sync --locked --no-dev --no-editable
.\.venv\Scripts\gsc-readonly.exe login --profile seo --client "C:\Ozel\client.json"
(Resolve-Path .\.venv\Scripts\gsc-readonly.exe).Path
```

4. Açılan Google sayfasında doğru hesabı ve yalnızca Search Console okuma izni istendiğini kontrol et. Giriş terminalden başlatılır. Anahtarlar Windows Kimlik Bilgisi Yöneticisi’nde tutulur. Kasa kullanılamıyorsa giriş başarısız olur.
5. Aşağıdaki örnekte program yolunu son komutun çıktısıyla, site adresini kendi Search Console mülkünle değiştir. JSON içinde ters bölü yerine düz bölü kullanabilirsin.

### Claude

Mevcut yapılandırmandaki diğer sunucuları koruyarak `mcpServers` altına ekle.

```json
{
  "mcpServers": {
    "gsc-readonly": {
      "command": "C:/Tools/mcp-gsc/.venv/Scripts/gsc-readonly.exe",
      "env": {
        "GSC_PROFILE": "seo",
        "GSC_ALLOWED_SITES": "sc-domain:example.com,https://example.org/blog/",
        "GSC_DATA_STATE": "final"
      }
    }
  }
}
```

### Codex

```toml
[mcp_servers.gsc-readonly]
command = "C:/Tools/mcp-gsc/.venv/Scripts/gsc-readonly.exe"

[mcp_servers.gsc-readonly.env]
GSC_PROFILE = "seo"
GSC_ALLOWED_SITES = "sc-domain:example.com"
GSC_DATA_STATE = "final"
```

İstemciyi yeniden başlat. Önce `get_capabilities`, ardından `list_properties` çağrısını yaptır. İlk araç yapılandırmayı gösterir. İkinci araç Google’dan erişimi kontrol eder.

## Hangi sayfadan başlamalıyım?

Şu isteği doğrudan kullanabilirsin.

> İzinli mülkümde prioritize_pages ile son iki tamamlanmış 28 günlük dönemi karşılaştır. En çok tıklama kaybeden beş sayfayı sırala. Her sayfa için gösterim ve tıklama oranının etkisini ayrı ayrı yaz. İlk sayfada hangi sorguların gerilediğini aynı tarihlerle kontrol et. Her önerinin dayandığı veriyi göster. Eksik sayfaları sıfır kabul etme.

Örneğin tıklamalar 100’den 40’a düşerken gösterimler 1.000’den 1.100’e çıktıysa eski tıklama oranı ile 110 tıklama beklenirdi. Gösterim artışı 10 tıklama kazandırırken oran değişimi 70 tıklama kayba karşılık gelir. Toplam kayıp 60’tır. Başlığı değiştirmeden önce sorgu dağılımını, cihazları ve sıralamayı incele.

Google’ın döndürmediği sayfalar kayıp sıralamasına girmez. Rapordaki `previous_only` ve `current_only` sayıları eşleşmeyen sayfaları gösterir. `row_limit_reached` doğruysa en az bir dönem satır sınırına ulaşmıştır. Son kesinleşmiş gün doğrulanamazsa araç tahmin yürütmez.

## Yetkiler ve sorun giderme

- Mülk adı birebir eşleşmelidir. `sc-domain:example.com` tüm alan adı mülkünü kapsar. Sadece bir klasör için ayrı URL ön eki mülkünü seç. Boş izin listesi her şeyi engeller.
- Her müşteri için ayrı profil ve ayrı MCP süreci kullan. Google tarafında da mümkünse [kısıtlı kullanıcı](https://support.google.com/webmasters/answer/7687615?hl=tr) tanımla. MCP izin listesi Google token’ının asıl erişimini daraltmaz.
- Servis hesabı kullanacaksan `GSC_PROFILE` satırını kaldır, `GSC_CREDENTIALS_PATH` ile güvenilir JSON anahtarının tam yolunu ver. İki yöntem aynı anda kullanılamaz.
- Önceki sürümün `token.json` dosyası aktarılmaz. Eski geniş izinleri Google hesabından kaldır. Orijinal `uvx mcp-search-console` komutu eski projeyi kurar.
- Yerel kaydı silmek için `.\.venv\Scripts\gsc-readonly.exe logout --profile seo` çalıştır. İstemcileri yeniden başlat ve [Google erişimini ayrıca iptal et](https://myaccount.google.com/connections).
- MCP sonuçları kullandığın yapay zekâ hizmetine iletilebilir. Müşteri verilerini paylaşmadan önce hizmet ayarlarını kontrol et.

[Tüm araçlar ve doğrulama komutları](README.md) · [Güvenlik modeli](SECURITY.md)
