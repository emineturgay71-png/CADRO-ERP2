# Faz 5 — İzleme, Denetim ve Kurtarma Tasarımı

## Amaç

SaaS ERP üretim ortamında güvenlik olaylarını fark etmek, tenant işlemlerini izlemek, denetim kaydı tutmak ve arıza/ihlâl sonrasında güvenli kurtarma sağlamak.

## Kapsam

- Giriş, başarısız giriş, MFA ve oturum olayları
- Kullanıcı/rol/yetki değişiklikleri
- Tenant provisioning, suspend, reactivate, export ve offboard olayları
- Hassas belge okuma, değiştirme, silme ve dışa aktarma audit kayıtları
- Webhook, queue, worker, backup ve restore metrikleri
- Tenant bazlı hata oranı, gecikme ve kaynak kullanımı
- Yedek bütünlüğü, geri yükleme tatbikatı ve RPO/RTO kanıtı
- Güvenlik olayı tespit, saklama ve alarm prosedürü

## Güvenlik ilkeleri

1. Loglar tenant bağlamı, actor, action, result, request/job id ve timestamp taşır.
2. Parola, token, secret, özel dosya içeriği ve tam finansal payload loglanmaz.
3. Audit kayıtları normal tenant kullanıcısı tarafından değiştirilemez veya silinemez.
4. İzleme sistemi tenantlar arasında veri sızıntısı oluşturmamalıdır.
5. Yedek ve audit verileri üretim verisinden ayrı erişim politikasıyla korunur.
6. Alarm yalnızca kayıt üretmemeli; sorumlu, önem derecesi ve müdahale süresi tanımlamalıdır.

## Başarı ölçütü

Kritik güvenlik ve tenant lifecycle olayları yapılandırılmış audit kaydı üretir; sağlık, yedek ve tenant bazlı metrikler gözlemlenir; geri yükleme tatbikatı belgelenir; olay müdahale prosedürü uygulanabilir durumda olur.
