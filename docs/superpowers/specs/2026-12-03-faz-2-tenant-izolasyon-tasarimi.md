# Faz 2 — Tenant İzolasyonu Tasarımı

## Amaç

İki ayrı SaaS müşterisinin verilerinin, oturumlarının, dosyalarının, önbelleklerinin, arka plan işlerinin ve yaşam döngüsü işlemlerinin birbirine karışmadığını otomatik testlerle kanıtlamak.

## Mevcut mimari

- Tenant başına ayrı Frappe sitesi ve ayrı MariaDB veritabanı hedefleniyor.
- Tenant kayıtları ayrı kontrol düzleminde tutuluyor.
- Bench, worker, scheduler, backup ve socketio aynı Compose ağı/bench volume'u kullanıyor.
- Nginx, Host header ile siteyi Frappe'e yönlendiriyor.
- Suspend/reactivate işlemleri yalnızca hedef site konfigürasyonunu değiştirecek şekilde uygulanıyor.

## Güvenlik sınırları

1. Kullanıcı oturumu yalnızca bağlı olduğu tenant sitesinde geçerli olmalıdır.
2. Site adı, Host header veya belge adı kullanıcı tarafından değiştirilerek başka tenant'a geçiş yapılamamalıdır.
3. Her tenant'ın veritabanı, private/public dosyaları ve site encryption ayarı ayrı kalmalıdır.
4. Redis cache, queue ve socketio anahtarları tenant bağlamını kaybetmemelidir.
5. Bir tenant'ın suspend/offboard/restore işlemi başka tenant'ı etkilememelidir.
6. Control-plane tenant durumu ERP tenantının kendi yetkili kullanıcıları tarafından değiştirilememelidir.

## Test yaklaşımı

Önce kalıcı bir test düzeni yerine atılabilir iki site kurulacaktır:

- `phase2-a.localhost`
- `phase2-b.localhost`

Her sitede ayrı test kullanıcısı, ayrı şirket, benzersiz işaretli bir belge ve private dosya oluşturulacaktır. HTTP/RPC ve bench içi kontrollerle çapraz erişim denenir. Test bitince iki site ve veritabanları silinir.

## Minimum negatif test matrisi

- A oturumu B Host header'ı ile kullanılamaz.
- A kullanıcısı B'nin API endpoint'ine erişemez.
- A'nın belge adıyla B kaydı okunamaz veya değiştirilemez.
- A'nın private dosyası B bağlamında indirilemez.
- A'nın queue/cache anahtarları B verisi döndürmez.
- A suspend edilince B HTTP 200 vermeye devam eder.
- A offboard edilince B'nin veritabanı ve dosyaları değişmez.
- A'nın backup/export işlemi B verisini içermez.
- Kontrol düzlemi tenant_id/site_name uyuşmazlığını reddeder.

## Uygulama kuralı

İlk görev yalnızca test harness ve izolasyon kanıtlarını oluşturur. Testte açık bulunursa üretim kodu ayrı küçük bir değişiklik olarak test-first düzeltilir. Varsayım ile tenant izolasyonu başarılı kabul edilmez.

## Başarı ölçütü

İki tenant üzerinde çapraz okuma, yazma, dosya, oturum, cache/queue ve lifecycle testleri geçmeden Faz 2 tamamlanmış sayılmaz.
