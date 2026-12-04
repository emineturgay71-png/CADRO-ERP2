# Faz 5 İzleme, Denetim ve Kurtarma Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CADRO SaaS ERP için denetim olayları, sağlık metrikleri ve geri kurtarma kanıtı oluşturmak.

**Architecture:** Mevcut Frappe audit/version mekanizmaları ile CADRO control-plane olay kayıtları ayrıştırılacak. Uygulama logları yapılandırılmış ve secret-sanitize edilmiş olacak; metrik endpoint'i tenant verisi sızdırmadan sağlık/kuyruk/yedek durumunu sunacak. Restore tatbikatı atılabilir tenant üzerinde çalışacak.

**Tech Stack:** Python logging, Frappe Audit Trail/Version, control-plane SQLite/PostgreSQL geçiş hazırlığı, Prometheus text metrics, Docker Compose, backup verification.

**Spec:** `docs/superpowers/specs/2026-12-04-faz-5-izleme-denetim-kurtarma-tasarimi.md`

## Global Constraints

- Secret, token, parola ve müşteri finansal payload'ı loglanmayacak.
- Audit logları tenant kullanıcılarından korunacak.
- Pilot ve müşteri verisi üzerinde destructive restore/offboard yapılmayacak.
- Her değişiklik test-first ve tenant marker ile doğrulanacak.
- Faz 5 commit'i yalnızca kendi dosyalarını içerecek.

## Review Focus

- Başarısız login ve yetki reddi olayları actor/IP/request id ile, secret olmadan kaydedilmeli.
- Tenant lifecycle olaylarında hedef site, sonuç ve hata sınıfı kaydedilmeli.
- `/metrics` endpoint'i tenant belgeleri veya ödeme payload'ı döndürmemeli.
- Backup doğrulama başarısızsa yedek başarılı kabul edilmemeli ve alarm üretmeli.
- Restore sonrası tenant encryption/config ve marker verisi doğru olmalı.

---

### Task 1: Yapılandırılmış audit olay modeli

**Files:**
- Create: `cadro/saas/audit.py`
- Modify: `cadro/saas/control_plane.py`
- Test: `cadro/saas/test_saas.py` veya `cadro/saas/test_audit.py`

- [ ] **Step 1: Secret-sanitize edilmiş olay şemasını test et**
- [ ] **Step 2: Tenant lifecycle/webhook olaylarını kaydet**
- [ ] **Step 3: Audit olaylarını kontrol düzleminde append-only yap**
- [ ] **Step 4: Birim testlerini çalıştır**

---

### Task 2: Health ve Prometheus metrikleri

**Files:**
- Modify: `cadro/saas/control_plane.py`
- Modify: `cadro/nginx/cadro-server.inc` (metrics exposure policy)
- Test: control-plane HTTP testleri

- [ ] **Step 1: Sağlık metrik sözleşmesini yaz**
- [ ] **Step 2: Tenant belge içeriği sızdırmadan metrik üret**
- [ ] **Step 3: Public/internal erişim sınırını test et**
- [ ] **Step 4: Webhook/backup/queue metriklerini ekle**

---

### Task 3: Backup ve restore tatbikatı

**Files:**
- Modify: `scripts/verify_backup.sh` veya restore harness
- Create: `scripts/test_backup_restore_isolation.py`
- Test: atılabilir tenant

- [ ] **Step 1: İki tenant marker verisi oluştur**
- [ ] **Step 2: Yedek checksum ve metadata doğrula**
- [ ] **Step 3: Sadece A tenantını atılabilir siteye geri yükle**
- [ ] **Step 4: B marker'ının restore sonucunda bulunmadığını kanıtla**
- [ ] **Step 5: Cleanup ve RPO/RTO kanıtını kaydet**

---

### Task 4: Olay müdahale ve güvenlik raporu

**Files:**
- Create: `docs/security/incident-response.md`
- Create: `docs/security/monitoring-alerts.md`
- Modify: `docs/governance/phase-5-gate.md`

- [ ] **Step 1: Olay önem seviyeleri ve müdahale sürelerini tanımla**
- [ ] **Step 2: Login/tenant isolation/backup/webhook alarm kurallarını belgeleyerek test et**
- [ ] **Step 3: Faz 5 kanıt ve kalan risk tablosunu güncelle**
- [ ] **Step 4: Faz 5 dosyalarını ayrı commit/push et**
