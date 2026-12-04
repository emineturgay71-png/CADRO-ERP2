# Faz 4 Cache, Queue ve Lifecycle İzolasyonu Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Paylaşılan Redis/worker altyapısında tenant bağlamını ve tenant lifecycle sınırlarını kanıtlamak.

**Architecture:** Faz 2/3 geçici tenant harness'i genişletilecek. Frappe'nin gerçek cache/session API'leri ve Compose worker/queue servisleri üzerinde marker değerleriyle test yapılacak. Önce kırmızı test, sonra en küçük runtime/IaC düzeltmesi.

**Tech Stack:** Python, Frappe RedisWrapper, Redis 7, RQ/worker, Docker Compose, unittest.

**Spec:** `docs/superpowers/specs/2026-12-04-faz-4-cache-queue-lifecycle-izolasyon-tasarimi.md`

## Global Constraints

- Pilot ve gerçek müşteri verisi kullanılmayacak.
- Redis marker değerleri secret içermeyecek.
- Test tenantları finally cleanup ile kaldırılacak.
- Cache anahtarları doğrudan Redis'te incelenebilir; değerler hassas olmayacak.
- Faz 4 commit'i yalnızca kendi dosyalarını içerecek.

## Review Focus

- Aynı mantıksal cache anahtarı A/B tenantlarında farklı Redis key üretmeli.
- A session marker'ı B site bağlamında bulunmamalı.
- Queue job A site bağlamıyla enqueue edildiğinde B worker verisine dokunmamalı.
- A suspend olduğunda B HTTP ve cache erişimi sürmeli.
- A offboard/export işlemi B veritabanını değiştirmemeli.

---

### Task 1: Gerçek Redis namespace testi

**Files:**
- Create/Modify: `scripts/test_tenant_isolation.py`
- Test: geçici iki site ve `frappe.cache`

- [ ] **Step 1: A/B aynı cache key ile farklı marker yaz**
- [ ] **Step 2: A/B bağlamında marker okuma yap**
- [ ] **Step 3: Redis key'lerinin site/database prefix taşıdığını doğrula**
- [ ] **Step 4: Cross-tenant cache read başarısız olmalı**

---

### Task 2: Queue ve background job bağlamı

**Files:**
- Modify: `scripts/test_tenant_isolation.py`
- Modify: worker/entrypoint config yalnızca test açık bulursa

- [ ] **Step 1: A ve B için site-bağlamlı job marker'ı enqueue et**
- [ ] **Step 2: Worker çıktısını tenant bazında doğrula**
- [ ] **Step 3: Site bağlamı olmayan job'ı reddet veya güvenli şekilde başarısız et**
- [ ] **Step 4: Cross-tenant job etkisi olmadığını kanıtla**

---

### Task 3: Lifecycle izolasyonu

**Files:**
- Modify: `scripts/test_tenant_isolation.py`
- Test: `cadro/saas/manage_tenant.py` gerçek geçici siteler üzerinde

- [ ] **Step 1: A'yı suspend et, B HTTP/healthcheck sonucunu doğrula**
- [ ] **Step 2: A'yı reactivate et, B'nin değişmediğini doğrula**
- [ ] **Step 3: A export/offboard sonrası B marker ve DB'sini doğrula**
- [ ] **Step 4: Cleanup kalıntılarını kontrol et**

---

### Task 4: Faz 4 doğrulama

**Files:**
- Modify: Faz 4 kanıt dokümanı veya governance gate

- [ ] **Step 1: Cache/session/queue/lifecycle testlerini çalıştır**
- [ ] **Step 2: Pilot healthcheck ve önceki faz testlerini çalıştır**
- [ ] **Step 3: Açık bulguları ve düzeltmeleri raporla**
- [ ] **Step 4: Yalnızca Faz 4 dosyalarını commit/push et**
