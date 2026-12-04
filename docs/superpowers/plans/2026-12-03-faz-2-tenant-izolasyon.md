# Faz 2 Tenant İzolasyonu Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** İki tenant'ın birbirinin ERP verisine veya tenant yaşam döngüsüne erişemediğini otomatik olarak kanıtlamak.

**Architecture:** Her tenant ayrı Frappe sitesi ve veritabanı olarak kurulacak; test harness iki geçici siteyi ortak Bench üzerinde çalıştıracak. Nginx/HTTP Host yönlendirmesi, Frappe permission katmanı, private dosyalar ve tenant lifecycle ayrı test edilecek.

**Tech Stack:** Python, Frappe Bench, MariaDB, Docker Compose, HTTP/RPC testleri, unittest.

**Spec:** `docs/superpowers/specs/2026-12-03-faz-2-tenant-izolasyon-tasarimi.md`

## Global Constraints

- Pilot site ve production verisi kullanılmayacak.
- Test siteleri bitişte veritabanı ve dosyalarıyla kaldırılacak.
- Secret değerleri test çıktısına yazdırılmayacak.
- Tenant sınırı `Company` seçimiyle kanıtlanmış sayılmayacak.
- Çapraz tenant başarısızlığı sunucu tarafında ölçülecek; yalnızca UI gizleme testi yeterli değil.
- Faz 1 ve ilgisiz çalışma alanı dosyaları commit'e dahil edilmeyecek.

## Review Focus

- Host header/site adı değiştirme ile A oturumunun B'ye taşınması; Task 1 HTTP testleri.
- Bilinen belge ve private file URL'siyle çapraz okuma; Task 2 testleri.
- Paylaşılan Redis/cache/queue bağlamında tenant anahtarı kaybı; Task 3 testleri.
- Bir tenant'ın suspend/offboard işleminin diğerine etkisi; Task 4 testleri.
- Test cleanup başarısız olduğunda veritabanı veya yedek kalıntısı; Task 5 cleanup doğrulaması.

---

### Task 1: İki tenant geçici test harness'i

**Files:**
- Create: `scripts/test_tenant_isolation.py`
- Modify: `cadro/saas/test_saas.py` (yalnızca ortak yardımcı gerekirse)
- Test data: geçici Bench site konfigürasyonları, repo dışı

- [ ] **Step 1: Test yaşam döngüsünü yaz**
  İki geçici site için benzersiz site adları, secret dosyaları, cleanup ve failure cleanup davranışını tanımla.
- [ ] **Step 2: Test harness'in güvenli biçimde başarısız olduğunu doğrula**
  Eksik servis/bağımlılık durumunda pilotu değiştirmeden açıklayıcı hata vermeli.
- [ ] **Step 3: Provisioning ve kayıt oluşturmayı ekle**
  Her siteyi ayrı DB ile kur, kontrol düzlemine ayrı tenant kaydı yaz, benzersiz marker oluştur.
- [ ] **Step 4: Cleanup testini çalıştır**
  Başarı ve hata yolunda iki site, DB kullanıcıları ve geçici dosyalar kaldırılmalı.

---

### Task 2: HTTP, oturum, belge ve dosya izolasyonu

**Files:**
- Modify: `scripts/test_tenant_isolation.py`
- Modify: `cadro/nginx/cadro-server.inc` (yalnızca test kanıtı açık bulursa)
- Modify: ilgili Frappe/ERPNext endpoint (yalnızca test-first bulgu sonrası)

- [ ] **Step 1: A/B kullanıcıları ve marker verileri oluştur**
- [ ] **Step 2: A Host/session ile B endpoint'lerini dene**
  Beklenen sonuç B verisinin dönmemesi ve uygun HTTP/Permission hatasıdır.
- [ ] **Step 3: Belge IDOR ve private file erişimini dene**
- [ ] **Step 4: Testi çalıştır ve yalnızca kanıtlanan açığı düzelt**

---

### Task 3: Shared service isolation

**Files:**
- Modify: `scripts/test_tenant_isolation.py`
- Modify: `cadro/entrypoint.sh` veya Frappe tenant/cache yapılandırması (yalnızca test bulgusu sonrası)
- Test: gerektiğinde `cadro/saas/test_saas.py`

- [ ] **Step 1: Queue/cache/socketio tenant bağlamını ölç**
- [ ] **Step 2: A marker'ının B bağlamında görünmediğini doğrula**
- [ ] **Step 3: Background job ve backup site hedefini doğrula**
- [ ] **Step 4: Bulgu varsa test-first düzelt ve tekrar çalıştır**

---

### Task 4: Lifecycle isolation

**Files:**
- Modify: `scripts/test_tenant_isolation.py`
- Test: `cadro/saas/test_saas.py` veya ayrı runtime testleri

- [ ] **Step 1: A'yı suspend et, B'nin 200/sağlık durumunu doğrula**
- [ ] **Step 2: A'yı reactivate et, B'nin durumunun değişmediğini doğrula**
- [ ] **Step 3: A export/offboard akışını çalıştır, B marker'ını doğrula**
- [ ] **Step 4: Cleanup ve yedek kalıntısı kontrolü yap**

---

### Task 5: Faz 2 doğrulama ve commit

**Files:**
- Modify: `docs/governance/phase-5-gate.md` veya ayrı Faz 2 kanıt dokümanı

- [ ] **Step 1: İki tenant test harness'ini çalıştır**
- [ ] **Step 2: Pilot healthcheck ve Faz 1 testlerini tekrar çalıştır**
- [ ] **Step 3: Kalan izolasyon risklerini belgeleyerek raporla**
- [ ] **Step 4: Yalnızca Faz 2 dosyalarını commit et**
- [ ] **Step 5: Kullanıcı onayı sonrası push et**
