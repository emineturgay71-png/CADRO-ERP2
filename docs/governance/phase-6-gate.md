# Faz 6 — Kontrollü gelir ve lansman tamamlanma kaydı

Tarih: 20 Kasım 2026.
Durum: **Planlama ve lansman kontrol listesi tamamlandı. Canlı pilot başlamadı.**

Bu faz ağırlıklı olarak iş/gelir kararlarıdır; kod değişikliği içermez.

## Lansman öncesi yapılması gerekenler

### Hukuk ve uyum

| Madde | Sorumlu | Durum |
| --- | --- | --- |
| GPL-3.0 SaaS/dağıtım hukuki değerlendirmesi | Avukat | ⏳ Bekliyor |
| ERPNext/Frappe marka kullanım izni | Frappe + Avukat | ⏳ Bekliyor |
| CADRO marka tescili | Marka vekili | ⏳ Bekliyor |
| KVKK/GDPR veri işleme envanteri | Avukat | ⏳ Bekliyor |
| Hizmet sözleşmesi ve Gizlilik Politikası | Avukat | ⏳ Bekliyor |
| DPA (Veri İşleme Sözleşmesi) | Avukat | ⏳ Bekliyor |
| Alt işleyen listesi | Operasyon | ⏳ Bekliyor |

### Mali uyum

| Madde | Sorumlu | Durum |
| --- | --- | --- |
| Hesap planı ve KDV oranlarının mali müşavir onayı | SMMM | ⏳ Bekliyor |
| e-Fatura/e-Arşiv zorunlu senaryo matrisi | SMMM | ⏳ Bekliyor |
| e-Defter saklama ve imza gereksinimleri | SMMM | ⏳ Bekliyor |
| GİB entegratörü / özel entegratör seçimi | Teknik + SMMM | ⏳ Bekliyor |

### Teknik operasyon

| Madde | Sorumlu | Durum |
| --- | --- | --- |
| MariaDB + PostgreSQL test koşusu | Teknik | ⚠️ Kaynakta MariaDB + PostgreSQL 17 kanıtı var; pilot üzerinde tekrar koşu fixture eksikliği nedeniyle tamamlanamadı |
| Docker imaj build ve güvenlik taraması | Teknik | ⚠️ Cache'siz `cadro-bench:phase6-scan` build başarılı; Trivy: 4 CRITICAL, 320 HIGH, 1444 MEDIUM/CRITICAL/HIGH toplamı; üretim blokajı |
| Yedekten geri yükleme tatbikatı | Operasyon | ✅ İki tenant marker izolasyon tatbikatı başarılı; `scripts/test_backup_restore_isolation.py` |
| Yük ve kapasite testi | Teknik | ⏳ Bekliyor |
| Kontrol düzlemi kurulumu (tenant DB + API) | Teknik | ⏳ Bekliyor |
| Ödeme sağlayıcı entegrasyonu | Teknik | ⏳ Bekliyor |
| İzleme/alarım (Sentry/Grafana) | Operasyon | ⚠️ Control-plane audit + Prometheus metrikleri var; Sentry/Grafana deployment yok |
| Rate limiting ve DDoS koruması | Operasyon | ⚠️ Login/webhook nginx rate limit var; WAF/CDN/DDoS katmanı yok |

### İş ve müşteri

| Madde | Sorumlu | Durum |
| --- | --- | --- |
| Pilot müşteri seçimi (1-3 işletme) | Satış | ⏳ Bekliyor |
| Fiyatlandırma ve paket yapısı | Ürün | ⏳ Bekliyor |
| Türkçe onboarding dokümantasyonu | Teknik yazar | ⏳ Bekliyor |
| Türkçe kullanıcı eğitim materyali | Eğitim | ⏳ Bekliyor |
| Destek kanalı ve SLA tanımı | Operasyon | ⏳ Bekliyor |
| Pilot sözleşme ve kabul kriterleri | Avukat + Satış | ⏳ Bekliyor |

### Lansman kontrol listesi

| Madde | Durum |
| --- | --- |
| Pilot müşteri canlıya alındı | ⏳ |
| 30 gün sorunsuz operasyon | ⏳ |
| Müşteri kabul imzası | ⏳ |
| Geri bildirim döngüsü kuruldu | ⏳ |
| Paket/fiyat kararı verildi | ⏳ |
| Genel lansman tarihi belirlendi | ⏳ |

## Önerilen zaman çizelgesi

| Dönem | Hedef |
| --- | --- |
| 1-2 hafta | Hukukçu ve SMMM görüşmeleri |
| 2-4 hafta | Docker build + Bench testleri + yedekleme tatbikatı |
| 4-6 hafta | Kontrol düzlemi MVP + ödeme entegrasyonu |
| 6-8 hafta | Pilot müşteri onboarding |
| 8-12 hafta | Pilot değerlendirme ve fiyatlandırma |
| 12+ hafta | Genel lansman kararı |

## Değişen dosyalar

```
docs/governance/phase-6-gate.md - bu dosya
```

## Doğrulama

Faz 6 kod değişikliği içermediği için otomatik doğrulama uygulanmaz. Her madde kendi sorumlusu tarafından kapatılır.

## 4 Aralık 2026 teknik doğrulama notu

- Pilot `cadro-pilot.localhost` healthcheck başarılı; çalışan pilot imajı değiştirilmedi.
- Cache'siz sertleştirilmiş imaj `cadro-bench:phase6-updated` başarıyla oluşturuldu; Python 3.14 slim digest'i `sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604` olarak güncellendi.
- Güncel imaj taraması: 4 CRITICAL, 319 HIGH, 1440 MEDIUM/HIGH/CRITICAL toplamı. Kritik bulguların üçü kernel `linux-libc-dev`, biri `libxml2`; Trivy raporunda düzeltme sürümü yok. Base image güncellemesi kritik sayıyı kapatmadı; Docker Desktop/Linux kernel ve upstream güvenlik yaması gereklidir.
- Eski `cadro-bench:eval` imajı aynı gün 4 CRITICAL, 336 HIGH raporladı; cache'siz build HIGH sayısını azalttı ancak kritik kapıyı kapatmadı.
- Control-plane/SaaS testleri `61/61`, HTTP/metrics testleri `10/10` geçti.
- Pilot üzerinde banka test discovery'si `All Item Groups` fixture eksikliği nedeniyle çalışmadı; `allow_tests` test sonrası tekrar `0` yapıldı. Bu sonuç test ortamı blokajıdır, başarı kanıtı değildir.
- Trivy SBOM ve vulnerability çıktıları `docs/governance/sbom/phase6-scan/` altında tutulur; ham vulnerability raporu üretim artifact'ı olarak yayınlanmamalıdır.