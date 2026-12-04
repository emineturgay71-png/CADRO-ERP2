# Faz 3 Belge ve Dosya İzolasyonu Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tenantlar arası belge IDOR ve private dosya erişimini testlerle kapatmak.

**Architecture:** Faz 2'nin iki geçici tenant harness'i genişletilecek. Her tenant kendi marker belgesini ve private dosyasını oluşturacak; diğer tenant'ın Host/session bağlamında REST/RPC erişimi reddedilecek. Önce test, sonra yalnızca kanıtlanan sunucu düzeltmesi.

**Tech Stack:** Python, Frappe REST/RPC, MariaDB, Docker Compose, unittest.

**Spec:** `docs/superpowers/specs/2026-12-04-faz-3-belge-dosya-izolasyon-tasarimi.md`

## Global Constraints

- Pilot site ve müşteri verisi kullanılmayacak.
- Secret ve müşteri response body çıktılanmayacak.
- Test siteleri her durumda temizlenecek.
- UI kontrolleri güvenlik kanıtı sayılmayacak.
- Faz 2 ve ilgisiz çalışma dosyaları commit edilmeyecek.

## Review Focus

- Bilinen DocType/name ile çapraz tenant `frappe.client.get` çağrısı reddedilmeli.
- Çapraz tenant update/delete çağrısı kayıt değiştirmemeli.
- Private dosya URL'si diğer Host header ile indirilememeli.
- Hata gövdesi belge içeriği, dosya yolu veya hassas metadata sızdırmamalı.
- Yetkili aynı-tenant belge ve dosya erişimi bozulmamalı.

---

### Task 1: Faz 2 harness'ini belge ve dosya marker'larıyla genişlet

**Files:**
- Modify: `scripts/test_tenant_isolation.py`
- Modify: `docs/superpowers/specs/2026-12-04-faz-3-belge-dosya-izolasyon-tasarimi.md`

- [ ] **Step 1: İki tenant'ta marker belge oluştur**
- [ ] **Step 2: A tenant'ında private attachment oluştur**
- [ ] **Step 3: Aynı tenant pozitif erişimlerini doğrula**
- [ ] **Step 4: Cleanup yolunu ve response sanitizasyonunu doğrula**

---

### Task 2: Çapraz tenant belge erişimi

**Files:**
- Modify: `scripts/test_tenant_isolation.py`
- Modify: belirli endpoint (yalnızca test kırmızıysa)
- Test: ilgili ERPNext/Frappe test dosyası

- [ ] **Step 1: A belgesini B session/Host ile oku**
- [ ] **Step 2: A belgesini B bağlamında değiştir ve silmeyi dene**
- [ ] **Step 3: Önce kırmızı testi gözlemle**
- [ ] **Step 4: En küçük server-side permission/tenant düzeltmesini uygula**
- [ ] **Step 5: Pozitif ve negatif testleri yeniden çalıştır**

---

### Task 3: Çapraz tenant private file erişimi

**Files:**
- Modify: `scripts/test_tenant_isolation.py`
- Modify: `cadro/nginx/cadro-server.inc` veya Frappe file endpoint (yalnızca kanıtlanan bulgu sonrası)

- [ ] **Step 1: A private file URL'sini kaydet**
- [ ] **Step 2: B Host/session ile indir**
- [ ] **Step 3: İçerik veya dosya metadata'sı dönmediğini doğrula**
- [ ] **Step 4: Gerekirse test-first düzeltme ve regresyon testi ekle**

---

### Task 4: Faz 3 doğrulama

**Files:**
- Modify: `docs/governance/phase-5-gate.md` veya Faz 3 kanıt belgesi

- [ ] **Step 1: Belge/dosya izolasyon testlerini çalıştır**
- [ ] **Step 2: Pilot healthcheck ve Faz 1 testlerini tekrar çalıştır**
- [ ] **Step 3: Kalan riskleri belgeleyerek raporla**
- [ ] **Step 4: Yalnızca Faz 3 dosyalarını commit ve kullanıcı onayı sonrası push et**
