# Faz 1 — Banka ve Muhasebe Yetkilendirme Tasarımı

## Amaç

Yetkisiz veya başka şirkete bağlı kullanıcıların banka ve muhasebe verilerini okumasını, değiştirmesini, mutabakat yapmasını ve finansal kayıt oluşturmasını sunucu tarafında engellemek.

## Kapsam

İlk alt faz şu API gruplarını kapsar:

- Bank Account ve Bank Transaction okuma/yazma işlemleri
- Bank Reconciliation Tool işlemleri
- Bank Statement Import ve import log işlemleri
- Journal Entry ve Payment Entry oluşturan banka akışları
- Banka/muhasebe raporlarının şirket ve kullanıcı izinleri
- Bu işlemlerin doğrudan HTTP/RPC çağrılarıyla kötüye kullanılmasını test eden regresyon testleri

Kapsam dışı: Tenant başına yeni kimlik sağlayıcı kurulumu, MFA, Redis tenant anahtarı tasarımı, tüm ERP modüllerinin yetki denetimi ve bulut altyapısı.

## Güvenlik ilkeleri

1. Arayüzde düğme gizlemek güvenlik kontrolü sayılmaz; her kontrol Python sunucusunda yapılır.
2. Kullanıcının giriş yaptığı site tenant sınırıdır; `Company` seçimi tenant sınırı değildir.
3. Kayıt bazlı izin, rol izni ve şirket/Company kısıtı birlikte değerlendirilir.
4. Kullanıcıdan gelen belge adı, şirket adı, banka hesabı ve rapor filtresi güvenilir kabul edilmez.
5. `ignore_permissions=True` yalnızca açıkça gerekçelendirilmiş iç işlemlerde bulunabilir; kullanıcıya açık endpoint'lerde kullanılmaz.
6. Her hata durumunda veri döndürmeden standart izin hatası verilir.

## Mevcut kodla uyum

Mevcut Frappe/ERPNext izin mekanizmaları korunacak ve açık kontroller tamamlanacaktır:

- `frappe.has_permission(..., doc=..., throw=True)` kayıt erişimi için
- `doc.check_permission(...)` belge metotları için
- Şirket eşleşmesi ve kullanıcı Company Permission kontrolleri
- Mevcut import bütünlüğü ve bankacılık testleri bozulmayacak

## Test stratejisi

Her değişiklikten önce yetkisiz senaryoyu temsil eden test yazılacak. En az şu senaryolar bulunacak:

- Banka hesabı başka şirkete aitse bakiye sorgusu reddedilir.
- Banka hesabı okuma yetkisi olmayan kullanıcı işlem listesi alamaz.
- Bank Transaction yazma yetkisi olmayan kullanıcı güncelleme/mutabakat yapamaz.
- Belge adı değiştirilerek başka kayda erişim sağlanamaz.
- Yetkisiz kullanıcı banka üzerinden Journal Entry veya Payment Entry oluşturamaz.
- Yetkisiz kullanıcı import logunu okuyamaz/değiştiremez.
- Yetkisiz rapor şirket filtresini değiştirerek başka şirket verisi alamaz.
- Yetkili kullanıcı için mevcut beklenen akışlar çalışmaya devam eder.

Testler önce Frappe/Bench ortamındaki mevcut test düzeninde çalıştırılacak; ardından mümkünse pilot HTTP/RPC akışıyla doğrulanacaktır.

## Uygulama sırası

1. Banka ve muhasebe whitelist endpoint envanterini çıkar.
2. Açık kayıt/şirket izin kontrolü eksik olan endpoint’ler için test ekle.
3. En küçük güvenli sunucu kontrolünü uygula.
4. Modül testlerini çalıştır.
5. HTTP/RPC negatif testlerini çalıştır.
6. Değişiklikleri ayrı commit olarak kaydet; Faz 0 commit’ine dokunma.

## Başarı ölçütü

Banka/muhasebe endpoint’lerinin yetki matrisi testlerle kanıtlanmadan Faz 1 tamamlanmış sayılmayacaktır. Bulgu olarak görünen ancak Frappe’in üst katmanında güvenli olan kontroller ayrıca belgelenir; yalnızca arayüz gizlemelerine güvenilmez.
