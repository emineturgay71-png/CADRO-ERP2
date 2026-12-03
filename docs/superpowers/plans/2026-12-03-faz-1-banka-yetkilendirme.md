# Faz 1 Banka Yetkilendirme Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Banka ve muhasebe API'lerinde kayıt, rol ve şirket yetkisini sunucu tarafında kanıtlanabilir hâle getirmek.

**Architecture:** Frappe'in mevcut DocType izinleri korunacak; kullanıcıya açık whitelist metotlarında kayıt ve şirket kontrolleri eksik olan yollar, test güdümlü küçük kontrollerle kapatılacak. UI kontrolleri yalnızca kullanıcı deneyimi için kalacak, güvenlik sınırı Python sunucusu olacak.

**Tech Stack:** Python, Frappe/ERPNext whitelist API'leri, MariaDB/PostgreSQL Bench testleri, unittest.

**Spec:** `docs/superpowers/specs/2026-12-03-faz-1-banka-yetkilendirme-tasarimi.md`

## Global Constraints

- `Company` seçimi tenant sınırı değildir.
- Her güvenlik kontrolü sunucu tarafında uygulanır.
- Kullanıcıdan gelen belge ve şirket değerleri güvenilir kabul edilmez.
- Kullanıcıya açık endpoint'lerde `ignore_permissions=True` kullanılmaz.
- Faz 0 commit'ine geri dönülmez ve ilgisiz çalışma alanı dosyaları commit edilmez.
- Her görev kendi test doğrulaması olmadan tamamlanmış sayılmaz.

## Review Focus

- Başka şirkete ait `Bank Account` adı doğrudan gönderildiğinde bakiye ve hareket API'leri veri döndürmemeli; Task 1 testleri.
- Yetkisiz `Bank Transaction` adı doğrudan gönderildiğinde güncelleme/mutabakat yapılamamalı; Task 2 testleri.
- `allow_edit`, toplu işlem ve RPC ile UI'da gizli işlemler yetkiyi atlamamalı; Task 3 testleri.
- Rapor filtreleri başka şirket seçerek veri kapsamını genişletememeli; Task 4 testleri.
- Yetki kontrolleri yetkili kullanıcıların mevcut banka akışını bozmamalı; her görevin pozitif regresyon testi.

---

### Task 1: Bank Account erişim kontrolleri

**Files:**
- Modify: `erpnext/accounts/doctype/bank_reconciliation_tool/bank_reconciliation_tool.py`
- Modify: `erpnext/accounts/doctype/bank_account/bank_account.py` (yalnızca test bulgusu doğrularsa)
- Test: `erpnext/accounts/doctype/bank_reconciliation_tool/test_bank_reconciliation_tool.py`
- Test: ilgili mevcut `bank_account` test dosyası

**Interfaces:**
- Consumes: Frappe `frappe.has_permission(doctype, ptype, doc=..., throw=True)` ve mevcut test kullanıcı/Company yardımcıları.
- Produces: Bank Account okuma gerektiren bütün banka bakiye, eski işlem ve kapanış bakiyesi yollarında kayıt bazlı kontrol.

- [ ] **Step 1: Endpoint envanterini test isimleriyle sabitle**
  `get_account_balance`, `get_account_opening_balance`, `get_older_unreconciled_transactions`, `get_closing_balance_as_per_statement` için yetkisiz hesap senaryolarını belirle.
- [ ] **Step 2: Yetkisiz testleri yaz ve çalıştır**
  Beklenen sonuç `frappe.PermissionError` veya mevcut `_refuse()` davranışının standart izin hatası olmalıdır.
- [ ] **Step 3: En küçük server-side kontrolleri ekle**
  Sadece sorgulanan `Bank Account` kaydına `read` izni kontrolü ve gerekiyorsa şirket eşleşmesi ekle.
- [ ] **Step 4: Pozitif/negatif banka testlerini çalıştır**
  `bench run-tests --module erpnext.accounts.doctype.bank_reconciliation_tool.test_bank_reconciliation_tool`.

---

### Task 2: Bank Transaction yazma ve mutabakat kontrolleri

**Files:**
- Modify: `erpnext/accounts/doctype/bank_reconciliation_tool/bank_reconciliation_tool.py`
- Modify: `erpnext/accounts/doctype/bank_transaction/bank_transaction.py`
- Modify: `erpnext/accounts/doctype/bank_transaction/bank_transaction_upload.py` (yalnızca bulgu doğrularsa)
- Test: ilgili mevcut banka işlem ve reconciliation testleri

**Interfaces:**
- Consumes: `frappe.has_permission`, `doc.check_permission`, mevcut party/account permission yardımcıları.
- Produces: Bank Transaction üzerinde update, unreconcile, clearing date, transfer ve toplu mutabakat işlemlerinde kayıt bazlı yazma kontrolü.

- [ ] **Step 1: IDOR ve düşük rol testlerini yaz**
  Başka belge adı, başka şirket, `allow_edit` ve toplu isim listesi kullanarak çağrı yapılmasını test et.
- [ ] **Step 2: Testlerin beklenen şekilde başarısız olduğunu doğrula**
  Her başarısız test tek bir eksik kontrolü göstermeli.
- [ ] **Step 3: Yazma kontrollerini endpoint girişlerine ekle**
  İşlem yapılacak her Bank Transaction için write/read kontrolünü, işleme başlamadan önce uygula.
- [ ] **Step 4: Banka işlem testlerini çalıştır**
  Bank transaction ve reconciliation modüllerini MariaDB ortamında çalıştır; mevcut pozitif akışları koru.

---

### Task 3: Finansal belge oluşturma akışları

**Files:**
- Modify: `erpnext/accounts/doctype/bank_reconciliation_tool/bank_reconciliation_tool.py`
- Test: reconciliation tool ve ilgili Payment Entry/Journal Entry testleri

**Interfaces:**
- Consumes: Task 2'nin Bank Transaction yazma kontrolü.
- Produces: `create_journal_entry_bts` ve `create_payment_entry_bts` dahil yeni finansal belge oluşturan çağrılarda yetki ve şirket bütünlüğü.

- [ ] **Step 1: `allow_edit` ve oluşturma yetkisi için negatif testleri yaz**
  Kullanıcı önizleme istediğinde dahi kaynak Bank Transaction üzerinde yazma yetkisi yoksa işlem reddedilmeli.
- [ ] **Step 2: Testleri çalıştır ve mevcut davranışı kaydet**
- [ ] **Step 3: Kaynak işlem ve hedef hesap/Company kontrollerini ekle**
  Hedef hesap ve parti için mevcut izin yardımcılarını kullan; yeni bypass yolu açma.
- [ ] **Step 4: Finansal entegrasyon testlerini çalıştır**

---

### Task 4: Import, rapor ve dosya erişim sınırları

**Files:**
- Modify: `erpnext/accounts/doctype/bank_statement_import/bank_statement_import.py` (yalnızca bulgu doğrularsa)
- Modify: `erpnext/accounts/report/**` banka/muhasebe rapor dosyaları (yalnızca belirli bulgu doğrularsa)
- Modify: `banking/src/**` UI yalnızca güvenlik kontrolünü sunucuya taşıma gereği varsa
- Test: import, report ve ilgili bankacılık testleri

**Interfaces:**
- Consumes: Frappe list/report permission query conditions ve önceki görev kontrolleri.
- Produces: Import logu, PDF/CSV işlem verisi ve muhasebe raporlarında Company/User Permission sınırı.

- [ ] **Step 1: Rapor ve import endpoint’lerini gerçek düşük yetkili kullanıcıyla test et**
  URL/RPC filtresinde başka Company ve doğrudan kayıt adı kullan.
- [ ] **Step 2: Dosya ve kayıt IDOR testlerini ekle**
  Private file ve import log erişimi için beklenen 403/PermissionError davranışını sabitle.
- [ ] **Step 3: Yalnızca kanıtlanan açıkları düzelt**
  Frappe üst katmanında zaten korunan yolları gereksiz biçimde tekrar yazma.
- [ ] **Step 4: Import ve rapor testlerini çalıştır**

---

### Task 5: Faz 1 doğrulama ve yayınlama

**Files:**
- Modify: `docs/governance/phase-1-gate.md`
- Create/Modify: Faz 1 test kanıtı yalnızca mevcut test düzeni gerektirirse

- [ ] **Step 1: Tüm banka yetki testlerini çalıştır**
- [ ] **Step 2: Python syntax, ilgili TypeScript build ve mevcut güvenlik taramasını çalıştır**
- [ ] **Step 3: Değişen endpoint listesini ve kalan riskleri belgeleyerek raporla**
- [ ] **Step 4: Yalnızca Faz 1 dosyalarını ayrı commit et**
- [ ] **Step 5: Kullanıcı onayı sonrası push et**

---

## Handoff

Bu plan önce banka/muhasebe yetkilendirmesini tamamlar. Tenant izolasyonu, MFA ve tüm ERP modülleri ayrı sonraki alt fazlardır.
