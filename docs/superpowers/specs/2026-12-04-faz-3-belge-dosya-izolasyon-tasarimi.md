# Faz 3 — Belge ve Dosya Tenant İzolasyonu

## Amaç

Bir tenant'ın belge adını veya özel dosya URL'sini bilen başka tenant kullanıcısının veriyi okuyamamasını ve değiştirememesini kanıtlamak.

## Kapsam

- Frappe REST/RPC belge okuma ve yazma
- Belge IDOR: A tenant belgesinin adı B tenant bağlamında kullanılır
- Private file indirme ve önizleme
- Public/private dosya yolu ve Host header ilişkisi
- Belgeye ekli dosya erişimi
- İzin hatasının veri gövdesi sızdırmaması

## Kural

Her test iki gerçek geçici tenant üzerinde yapılır. Sadece arayüzün buton gizlemesi yeterli değildir; HTTP/RPC ile doğrudan erişim denenir.

## Başarı ölçütü

A tenant'ına ait marker belge ve private dosya B tenant bağlamında okunamaz, değiştirilemez veya indirilemez. Aynı tenant içindeki yetkili erişim çalışmaya devam eder. Test cleanup başarısız olursa test hata verir.
