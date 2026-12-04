# Faz 4 — Cache, Queue ve Lifecycle Tenant İzolasyonu

## Amaç

Paylaşılan Redis ve worker altyapısında tenant bağlamının korunmasını, ayrıca bir tenant'ın suspend/offboard işlemlerinin diğer tenantı etkilememesini kanıtlamak.

## Kapsam

- Frappe Redis cache anahtarları ve session anahtarları
- Site adı/database adı ile cache namespace ayrımı
- Queue job payload'larının tenant/site bağlamı
- Worker ve scheduler işlemlerinin doğru siteye bağlanması
- Suspend/reactivate işlemlerinin hedef siteyle sınırlı kalması
- Tenant export/offboard işlemlerinin yalnızca hedef veriyi işlemesi

## Güvenlik ilkeleri

1. Aynı Redis instance kullanılsa bile tenant cache anahtarları birbirine karışmamalıdır.
2. Session bilgisi yalnızca oluşturulduğu tenant site bağlamında geçerli olmalıdır.
3. Background job site bağlamı olmadan çalıştırılmamalıdır.
4. Suspend A, B tenantının HTTP, DB, cache veya worker davranışını değiştirmemelidir.
5. Offboard A, B tenantının veritabanı, dosyası veya kontrol-plane kaydını silememelidir.

## Başarı ölçütü

İki geçici tenant üzerinde cache/session/queue marker testleri ve lifecycle izolasyon testleri geçer. Bir test cleanup sırasında hata verirse test başarısız sayılır ve kalıntı raporlanır.
