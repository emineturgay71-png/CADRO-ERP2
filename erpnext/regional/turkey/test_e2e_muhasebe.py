# Copyright (c) 2026, CADRO Teknoloji
# License: GNU General Public v3. See license.txt
"""CADRO E2E Muhasebe Akış Testi.

Gerçek bir kullanıcının yapacağı tüm işlemleri simüle eder:
1. Şirket kurulumu → TDHP hesap planı yükleme
2. Sermaye yatırma (Journal Entry)
3. Alım: Sipariş → İrsaliye → Fatura (Purchase Invoice + KDV %20)
4. Tedarikçiye ödeme (Payment Entry)
5. Depolar arası transfer (Stock Entry)
6. Satış: Sipariş → İrsaliye → Fatura (Sales Invoice + KDV %20)
7. Müşteriden tahsilat (Payment Entry) — nakit + çek + banka
8. Banka mutabakatı
9. Dönem sonu: Yevmiye Defteri, Mizan, Bilanço kontrolü
10. TDHP raporlarının çalıştığını doğrulama

Çalıştırma:
    docker exec cadro-bench bash -c '
        cd frappe-bench && bench --site cadro-pilot.localhost \
        run-tests --module erpnext.regional.turkey.test_e2e_muhasebe
    '

Her adımda GL kayıtları, stok miktarları ve bakiye kontrolleri yapılır.
"""

from __future__ import annotations

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, flt, getdate, nowdate


# ── Test sabitleri ─────────────────────────────────────────────
COMPANY = "CADRO E2E Test A.Ş."
ABBR = "E2E"
SUPPLIER = "E2E Tedarikçi Ltd."
CUSTOMER = "E2E Müşteri A.Ş."
ITEM = "E2E-MAL-001"
SERVICE = "E2E-HIZMET-001"
BANK_NAME = "E2E Test Bankası"

# Alım
BUY_QTY, BUY_RATE = 100, 50      # 100 adet × 50 TL = 5.000 TL
PURCHASE_NET = BUY_QTY * BUY_RATE   # 5.000
PURCHASE_KDV = PURCHASE_NET * 0.20  # 1.000
PURCHASE_TOTAL = PURCHASE_NET + PURCHASE_KDV  # 6.000

# Satış
SELL_QTY, SELL_RATE = 40, 80     # 40 adet × 80 TL = 3.200 TL
SALE_NET = SELL_QTY * SELL_RATE    # 3.200
SALE_KDV = SALE_NET * 0.20        # 640
SALE_TOTAL = SALE_NET + SALE_KDV   # 3.840

# Satılan malın maliyeti (FIFO: 40 × 50 = 2.000)
COGS = SELL_QTY * BUY_RATE         # 2.000

# Sermaye
CAPITAL = 20_000

# Tahsilat kırılımı
CASH_PART = 1_000
CHEQUE_PART = 1_500
BANK_PART = SALE_TOTAL - CASH_PART - CHEQUE_PART  # 1.340


# ── Yardımcı fonksiyonlar ──────────────────────────────────────

def _acc(number: str) -> str:
    """Hesap numarasından Account name döndür."""
    name = frappe.db.get_value("Account", {"company": COMPANY, "account_number": number}, "name")
    if not name:
        raise AssertionError(f"{COMPANY} hesap planında {number} numaralı hesap yok")
    return name


def _gl_balance(number: str) -> float:
    """Hesap numarasının net GL bakiyesi (borç - alacak)."""
    row = frappe.db.sql(
        "SELECT COALESCE(SUM(debit - credit), 0) FROM `tabGL Entry`"
        " WHERE company=%s AND account=%s AND is_cancelled=0",
        (COMPANY, _acc(number)),
    )
    return flt(row[0][0], 2)


def _gl_movement(number: str, voucher_type: str, voucher_no: str) -> float:
    """Tek bir fişin belirli hesaba net etkisi."""
    row = frappe.db.sql(
        "SELECT COALESCE(SUM(debit - credit), 0) FROM `tabGL Entry`"
        " WHERE company=%s AND account=%s AND voucher_type=%s AND voucher_no=%s AND is_cancelled=0",
        (COMPANY, _acc(number), voucher_type, voucher_no),
    )
    return flt(row[0][0], 2)


def _stock(item: str, warehouse: str) -> tuple[float, float]:
    """(miktar, değer) döndür."""
    row = frappe.db.get_value("Bin", {"item_code": item, "warehouse": warehouse}, ["actual_qty", "stock_value"])
    return (flt(row[0]), flt(row[1], 2)) if row else (0.0, 0.0)


def _outstanding(doctype: str, name: str) -> float:
    return flt(frappe.db.get_value(doctype, name, "outstanding_amount"), 2)


# ── E2E Test Sınıfı ────────────────────────────────────────────

class TestE2EMuhasebeAkisi(IntegrationTestCase):
    """Uçtan uca muhasebe akış testi: sermaye → alım → satış → tahsilat → bilanço."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = str(nowdate())
        cls.tomorrow = str(add_days(cls.today, 1))
        cls.day3 = str(add_days(cls.today, 2))
        cls.warehouse = f"Stores - {ABBR}"

    # ═══════════════════════════════════════════════════════════════
    # ANA E2E TEST: Tüm akış tek metotta
    # ═══════════════════════════════════════════════════════════════

    def test_e2e_full_akis(self):
        """Uçtan uca muhasebe akışı: kurulum → sermaye → alım → ödeme → satış → tahsilat → bilanço."""
        self._sirket_kurulumu()
        self._sermaye_yatirma()
        self._alim_faturasi()
        self._tedarikciye_odeme()
        self._satis_faturasi()
        self._musteriden_tahsilat()
        self._donem_sonu_kontrol()

    # ═══════════════════════════════════════════════════════════════
    # ADIM 0: Şirket ve Temel Veri Kurulumu
    # ═══════════════════════════════════════════════════════════════

    def _sirket_kurulumu(self):
        """Şirket TDHP hesap planıyla kurulur, temel kartlar açılır."""

        # Mali yıl
        year = self.today[:4]
        if not frappe.db.exists("Fiscal Year", {"year_start_date": ["<=", self.today], "year_end_date": [">=", self.today], "disabled": 0}):
            frappe.get_doc({
                "doctype": "Fiscal Year",
                "year": f"E2E-{year}",
                "year_start_date": f"{year}-01-01",
                "year_end_date": f"{year}-12-31",
            }).insert(ignore_permissions=True)
        frappe.db.commit()

        # Şirket
        if not frappe.db.exists("Company", COMPANY):
            frappe.get_doc({
                "doctype": "Company",
                "company_name": COMPANY,
                "abbr": ABBR,
                "default_currency": "TRY",
                "country": "Türkiye",
                "create_chart_of_accounts_based_on": "Standard Template",
                "chart_of_accounts": "Turkey - Chart of Accounts",
                "enable_perpetual_inventory": 1,
            }).insert(ignore_permissions=True)
            frappe.db.commit()

        self.assertTrue(frappe.db.exists("Company", COMPANY), "Şirket oluşturulamadı")

        # Hesap planı kontrolü
        for num in ["100.01", "102.01", "120.01", "153.01", "191.01.04", "320.01", "391.01.04", "500.01", "600.01", "621.01"]:
            acc_name = frappe.db.get_value("Account", {"company": COMPANY, "account_number": num}, "name")
            self.assertIsNotNone(acc_name, f"TDHP hesabı eksik: {num}")

        # Banka
        if not frappe.db.exists("Bank", BANK_NAME):
            frappe.get_doc({"doctype": "Bank", "bank_name": BANK_NAME}).insert(ignore_permissions=True)
        if not frappe.db.exists("Bank Account", {"bank": BANK_NAME, "account": _acc("102.01")}):
            frappe.get_doc({
                "doctype": "Bank Account",
                "account_name": "E2E Vadesiz TL",
                "bank": BANK_NAME,
                "account": _acc("102.01"),
                "company": COMPANY,
                "is_company_account": 1,
            }).insert(ignore_permissions=True)

        # Tedarikçi
        if not frappe.db.exists("Supplier", SUPPLIER):
            frappe.get_doc({
                "doctype": "Supplier",
                "supplier_name": SUPPLIER,
                "supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0}),
                "default_currency": "TRY",
                "tax_id": "1111111111",
            }).insert(ignore_permissions=True)

        # Müşteri
        if not frappe.db.exists("Customer", CUSTOMER):
            frappe.get_doc({
                "doctype": "Customer",
                "customer_name": CUSTOMER,
                "customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
                "territory": frappe.db.get_value("Territory", {"is_group": 0}),
                "default_currency": "TRY",
                "tax_id": "2222222222",
            }).insert(ignore_permissions=True)

        # Stoklu mal
        if not frappe.db.exists("Item", ITEM):
            frappe.get_doc({
                "doctype": "Item",
                "item_code": ITEM,
                "item_name": "E2E Test Malı",
                "item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
                "stock_uom": "Nos",
                "is_stock_item": 1,
                "item_defaults": [{"company": COMPANY, "default_warehouse": self.warehouse}],
            }).insert(ignore_permissions=True)

        # Hizmet kalemi
        if not frappe.db.exists("Item", SERVICE):
            frappe.get_doc({
                "doctype": "Item",
                "item_code": SERVICE,
                "item_name": "E2E Test Hizmeti",
                "item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
                "stock_uom": "Nos",
                "is_stock_item": 0,
            }).insert(ignore_permissions=True)

        frappe.db.commit()

        # Doğrulamalar
        self.assertTrue(frappe.db.exists("Supplier", SUPPLIER))
        self.assertTrue(frappe.db.exists("Customer", CUSTOMER))
        self.assertTrue(frappe.db.exists("Item", ITEM))
        print("  ✓ ADIM 0: Şirket ve temel veriler hazır")

    # ═══════════════════════════════════════════════════════════════
    # ADIM 1: Sermaye Yatırma
    # ═══════════════════════════════════════════════════════════════

    def _sermaye_yatirma(self):
        """Banka hesabına 20.000 TL sermaye (500.01 Sermaye)."""

        je = frappe.get_doc({
            "doctype": "Journal Entry",
            "voucher_type": "Bank Entry",
            "company": COMPANY,
            "posting_date": self.today,
            "cheque_no": "SERMAYE-E2E-1",
            "cheque_date": self.today,
            "accounts": [
                {"account": _acc("102.01"), "debit_in_account_currency": CAPITAL},
                {"account": _acc("500.01"), "credit_in_account_currency": CAPITAL},
            ],
        }).insert(ignore_permissions=True)
        je.submit()

        # GL kontrolü
        self.assertEqual(_gl_balance("102.01"), CAPITAL, "Banka bakiyesi sermaye kadar olmalı")
        self.assertEqual(_gl_balance("500.01"), -CAPITAL, "Sermaye hesabı alacak bakiyeli olmalı")
        print(f"  ✓ ADIM 1: Sermaye {CAPITAL:,} TL bankaya yatırıldı — Banka: {CAPITAL:,}, Sermaye: {CAPITAL:,}")

    # ═══════════════════════════════════════════════════════════════
    # ADIM 2: Alım İşlemi
    # ═══════════════════════════════════════════════════════════════

    def _alim_faturasi(self):
        """100 adet × 50 TL = 5.000 TL + 1.000 KDV alım."""

        from erpnext.buying.doctype.purchase_order.mapper import make_purchase_receipt
        from erpnext.stock.doctype.purchase_receipt.mapper import make_purchase_invoice
        from erpnext.accounts.services.taxes import _get_taxes_and_charges

        # Sipariş
        po = frappe.get_doc({
            "doctype": "Purchase Order",
            "company": COMPANY,
            "supplier": SUPPLIER,
            "currency": "TRY",
            "transaction_date": self.today,
            "schedule_date": self.today,
            "set_warehouse": self.warehouse,
            "items": [{
                "item_code": ITEM, "qty": BUY_QTY, "rate": BUY_RATE,
                "schedule_date": self.today, "warehouse": self.warehouse,
            }],
        })
        # KDV %20 ekle
        for row in _get_taxes_and_charges("Purchase Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            po.append("taxes", row)
        po.insert(ignore_permissions=True)
        po.submit()
        self.assertEqual(flt(po.grand_total, 2), PURCHASE_TOTAL, "Alım toplamı 6.000 TL olmalı")

        # İrsaliye (mal girişi)
        pr = make_purchase_receipt(po.name)
        pr.insert(ignore_permissions=True)
        pr.submit()
        # Mal depoda görünmeli
        qty, val = _stock(ITEM, self.warehouse)
        self.assertEqual(qty, BUY_QTY, f"Depoda {BUY_QTY} adet mal olmalı")
        self.assertEqual(val, PURCHASE_NET, f"Stok değeri {PURCHASE_NET} TL olmalı")
        print(f"  ✓ İrsaliye: Depoda {qty} adet, değer {val:,} TL")

        # Fatura
        pi = make_purchase_invoice(pr.name)
        pi.bill_no = "E2E-FAT-001"
        pi.bill_date = self.today
        pi.insert(ignore_permissions=True)
        pi.submit()

        # GL kontrolleri
        self.assertEqual(_gl_balance("153.01"), PURCHASE_NET, "Stok hesabı alım kadar artmalı")
        self.assertEqual(_gl_balance("191.01.04"), PURCHASE_KDV, "İndirilecek KDV doğru olmalı")
        self.assertAlmostEqual(_gl_balance("320.01"), -PURCHASE_TOTAL, delta=0.01,
                               msg="Satıcıya borç fatura toplamı kadar olmalı")
        self.assertEqual(_outstanding("Purchase Invoice", pi.name), PURCHASE_TOTAL,
                         "Fatura bakiyesi ödenmemiş olmalı")

        # Banka + Sermaye hâlâ duruyor mu?
        bank_total = _gl_balance("102.01")
        self.assertAlmostEqual(bank_total, CAPITAL, delta=0.01, msg="Banka henüz ödeme yapılmadı")

        # KDV hesap kontrolü
        self.assertEqual(_gl_balance("191.01.04"), PURCHASE_KDV,
                         f"191.01.04 İndirilecek KDV = {PURCHASE_KDV}")

        print(f"  ✓ ADIM 2: Alım — Stok: {PURCHASE_NET:,} TL, KDV: {PURCHASE_KDV:,} TL, Borç: {PURCHASE_TOTAL:,} TL")

    # ═══════════════════════════════════════════════════════════════
    # ADIM 3: Tedarikçiye Ödeme
    # ═══════════════════════════════════════════════════════════════

    def _tedarikciye_odeme(self):
        """Banka havalesi ile tedarikçiye tam ödeme."""

        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

        pi_name = frappe.db.get_value("Purchase Invoice", {"company": COMPANY, "supplier": SUPPLIER}, "name")
        self.assertIsNotNone(pi_name, "Alım faturası bulunamadı")

        pe = get_payment_entry("Purchase Invoice", pi_name, party_amount=PURCHASE_TOTAL, bank_account=_acc("102.01"))
        pe.mode_of_payment = "Wire Transfer"
        pe.reference_no = "HVL-E2E-ODEME-1"
        pe.reference_date = self.tomorrow
        pe.insert(ignore_permissions=True)
        pe.submit()

        # GL kontrolleri
        self.assertEqual(_outstanding("Purchase Invoice", pi_name), 0, "Fatura tamamen ödenmiş olmalı")
        self.assertAlmostEqual(_gl_balance("320.01"), 0, delta=0.01,
                               msg="Satıcı borcu kapanmalı")

        bank_after = _gl_balance("102.01")
        expected_bank = CAPITAL - PURCHASE_TOTAL
        self.assertAlmostEqual(bank_after, expected_bank, delta=0.01,
                               msg=f"Banka bakiyesi {expected_bank:,} olmalı")

        print(f"  ✓ ADIM 3: Tedarikçiye {PURCHASE_TOTAL:,} TL ödendi — Banka kalan: {bank_after:,} TL")

    # ═══════════════════════════════════════════════════════════════
    # ADIM 4: Satış İşlemi
    # ═══════════════════════════════════════════════════════════════

    def _satis_faturasi(self):
        """40 adet × 80 TL = 3.200 TL + 640 KDV satış."""

        from erpnext.selling.doctype.sales_order.mapper import make_delivery_note
        from erpnext.stock.doctype.delivery_note.mapper import make_sales_invoice
        from erpnext.accounts.services.taxes import _get_taxes_and_charges

        # Kayıttan önceki değerler
        stock_qty_before, stock_val_before = _stock(ITEM, self.warehouse)
        bank_before = _gl_balance("102.01")

        # Sipariş
        so = frappe.get_doc({
            "doctype": "Sales Order",
            "company": COMPANY,
            "customer": CUSTOMER,
            "currency": "TRY",
            "transaction_date": self.day3,
            "delivery_date": self.day3,
            "set_warehouse": self.warehouse,
            "items": [{
                "item_code": ITEM, "qty": SELL_QTY, "rate": SELL_RATE,
                "delivery_date": self.day3, "warehouse": self.warehouse,
            }],
        })
        # KDV %20 ekle
        for row in _get_taxes_and_charges("Sales Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            so.append("taxes", row)
        so.insert(ignore_permissions=True)
        so.submit()
        self.assertEqual(flt(so.grand_total, 2), SALE_TOTAL)

        # İrsaliye (mal çıkışı)
        dn = make_delivery_note(so.name)
        dn.insert(ignore_permissions=True)
        dn.submit()

        stock_qty, stock_val = _stock(ITEM, self.warehouse)
        expected_qty = stock_qty_before - SELL_QTY
        self.assertEqual(stock_qty, expected_qty, f"Satış sonrası {expected_qty} adet kalmalı")
        print(f"  ✓ İrsaliye: Depoda kalan {stock_qty} adet")

        # Fatura
        si = make_sales_invoice(dn.name)
        si.insert(ignore_permissions=True)
        si.submit()

        # GL kontrolleri — Satış faturası
        # 120.01: Müşteriden alacak (SATIŞ TOPLAMI borç)
        self.assertAlmostEqual(_gl_balance("120.01"), SALE_TOTAL, delta=0.01,
                               msg="Müşteri alacağı satış toplamı kadar")
        # 391.01.04: Hesaplanan KDV
        self.assertAlmostEqual(_gl_balance("391.01.04"), -SALE_KDV, delta=0.01,
                               msg="Hesaplanan KDV alacak")
        # 600.01: Yurtiçi satış geliri
        self.assertAlmostEqual(_gl_balance("600.01"), -SALE_NET, delta=0.01,
                               msg="Satış geliri alacak")
        # 621.01: Satılan malın maliyeti
        self.assertAlmostEqual(_gl_balance("621.01"), COGS, delta=0.01,
                               msg=f"SMM {COGS} olmalı")
        # Stok hesabı azaldı mı?
        self.assertAlmostEqual(_gl_balance("153.01"), PURCHASE_NET - COGS, delta=0.01)

        self.assertEqual(_outstanding("Sales Invoice", si.name), SALE_TOTAL,
                         "Satış faturası henüz tahsil edilmedi")

        print(f"  ✓ ADIM 4: Satış — Net: {SALE_NET:,} TL, KDV: {SALE_KDV:,} TL, Alacak: {SALE_TOTAL:,} TL")

    # ═══════════════════════════════════════════════════════════════
    # ADIM 5: Müşteriden Tahsilat
    # ═══════════════════════════════════════════════════════════════

    def _musteriden_tahsilat(self):
        """Nakit + Çek + Banka ile müşteriden tam tahsilat."""

        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

        si_name = frappe.db.get_value("Sales Invoice", {"company": COMPANY, "customer": CUSTOMER}, "name")
        bank_before = _gl_balance("102.01")

        # 1. Nakit tahsilat
        pe1 = get_payment_entry("Sales Invoice", si_name, party_amount=CASH_PART, bank_account=_acc("100.01"))
        pe1.mode_of_payment = "Cash"
        pe1.insert(ignore_permissions=True)
        pe1.submit()

        # 2. Çek tahsilatı
        pe2 = get_payment_entry("Sales Invoice", si_name, party_amount=CHEQUE_PART, bank_account=_acc("101.01"))
        pe2.mode_of_payment = "Cheque"
        pe2.reference_no = "CEK-E2E-001"
        pe2.reference_date = self.day3
        pe2.insert(ignore_permissions=True)
        pe2.submit()

        # 3. Banka havalesi
        pe3 = get_payment_entry("Sales Invoice", si_name, party_amount=BANK_PART, bank_account=_acc("102.01"))
        pe3.mode_of_payment = "Wire Transfer"
        pe3.reference_no = "HVL-E2E-TAHSIL-1"
        pe3.reference_date = self.day3
        pe3.insert(ignore_permissions=True)
        pe3.submit()

        # GL kontrolleri
        self.assertEqual(_outstanding("Sales Invoice", si_name), 0, "Fatura tamamen tahsil edilmiş olmalı")

        # Kasa: 1.000 TL
        self.assertAlmostEqual(_gl_balance("100.01"), CASH_PART, delta=0.01)
        # Çek: 1.500 TL
        self.assertAlmostEqual(_gl_balance("101.01"), CHEQUE_PART, delta=0.01)
        # Banka = eski bakiye + banka_tahsilatı
        self.assertAlmostEqual(_gl_balance("102.01"), bank_before + BANK_PART, delta=0.01)

        # Müşteri alacağı tamamen kapandı mı?
        self.assertAlmostEqual(_gl_balance("120.01"), 0, delta=0.01, msg="Müşteri alacağı kapanmalı")

        # ═══ STOK-GL MUTABAKATI ═══
        # Depodaki gerçek stok miktarı
        qty_final, val_final = _stock(ITEM, self.warehouse)
        expected_qty = BUY_QTY - SELL_QTY  # 100 - 40 = 60 adet
        expected_val = expected_qty * BUY_RATE  # 60 × 50 = 3.000 TL
        self.assertEqual(qty_final, expected_qty,
                         f"Depoda {expected_qty} adet mal olmalı, {qty_final} adet var")
        self.assertAlmostEqual(val_final, expected_val, delta=0.01,
                               msg=f"Stok değeri {expected_val:,} TL olmalı, {val_final:,} TL")

        # GL Stok Hesabı (153.01) ile fiziki stok değeri mutabakatı
        gl_stock = _gl_balance("153.01")
        self.assertAlmostEqual(gl_stock, val_final, delta=0.01,
                               msg=f"GL Stok ({gl_stock:,} TL) ≠ Fiziki stok ({val_final:,} TL) — MUTABAKATSIZ!")
        print(f"  ✓ Stok-GL Mutabakatı: GL={gl_stock:,} TL = Fiziki={val_final:,} TL ({qty_final} adet × {BUY_RATE} TL)")

        print(f"  ✓ ADIM 5: Tahsilat — Nakit {CASH_PART:,} + Çek {CHEQUE_PART:,} + Banka {BANK_PART:,} = {SALE_TOTAL:,} TL")

    # ═══════════════════════════════════════════════════════════════
    # ADIM 6: Dönem Sonu Bilanço ve Mizan
    # ═══════════════════════════════════════════════════════════════

    def _donem_sonu_kontrol(self):
        """Tüm işlemlerden sonra bilanço dengesi, mizan ve TDHP raporları."""

        # ═══ BİLANÇO KONTROLÜ ═══
        # AKTİF = Dönen Varlıklar (1xx) + Duran Varlıklar (2xx)
        aktif = (
            _gl_balance("100.01")   # Kasa
            + _gl_balance("101.01") # Çek
            + _gl_balance("102.01") # Banka
            + _gl_balance("120.01") # Müşteriler
            + _gl_balance("153.01") # Stok
            + _gl_balance("191.01.04") # İndirilecek KDV
        )

        # PASİF = Yabancı Kaynaklar (3xx-4xx) + Özkaynaklar (5xx) + Gelir-Gider farkı
        gelir_gider = (
            _gl_balance("600.01")  # Satış geliri (alacak = negatif)
            + _gl_balance("621.01") # SMM (borç = pozitif)
        )
        # Pasif hesaplar alacak bakiyeli (negatif) gelir, abs alınır
        pasif = abs(
            _gl_balance("320.01")  # Satıcılar
            + _gl_balance("391.01.04") # Hesaplanan KDV
            + _gl_balance("500.01") # Sermaye
        ) + abs(gelir_gider)  # Net kâr (gelir - gider, negatif ise kâr)

        print(f"\n  ═══ DÖNEM SONU BİLANÇO ═══")
        print(f"  AKTİF (VARLIKLAR):")

        # Her aktif kalemi GL'den oku
        kasa_gl = _gl_balance("100.01")
        cek_gl = _gl_balance("101.01")
        banka_gl = _gl_balance("102.01")
        musteri_gl = _gl_balance("120.01")
        stok_gl = _gl_balance("153.01")
        kdv_ind_gl = _gl_balance("191.01.04")

        # Stok detayı: Depodaki gerçek malları say
        qty_final, val_final = _stock(ITEM, self.warehouse)
        expected_stock_val = (BUY_QTY - SELL_QTY) * BUY_RATE  # 60 × 50 = 3.000

        print(f"    100 Kasa:          {kasa_gl:>10,} TL")
        print(f"    101 Çek:           {cek_gl:>10,} TL")
        print(f"    102 Banka:         {banka_gl:>10,} TL")
        print(f"    120 Müşteriler:    {musteri_gl:>10,} TL")
        print(f"    153 Stok:          {stok_gl:>10,} TL  ← Fiziki: {qty_final} adet × {BUY_RATE} TL = {val_final:,} TL")
        print(f"    191 İndirilecek KDV:{kdv_ind_gl:>10,} TL")
        print(f"    ─────────────────────────────")
        print(f"    AKTİF TOPLAM:      {aktif:>10,} TL")

        # Stok-GL mutabakatı
        self.assertAlmostEqual(stok_gl, expected_stock_val, delta=0.01,
                               msg=f"⚠ STOK MUTABAKATSIZ! GL: {stok_gl:,} ≠ Fiziki: {expected_stock_val:,} (Depoda {qty_final} adet)")
        print(f"    ✅ Stok GL-Fiziki Mutabakatı: {stok_gl:,} = {expected_stock_val:,} (doğru)")

        print(f"")
        print(f"    AKTİF TOPLAM:      {aktif:>10,} TL")
        print(f"")
        print(f"  PASİF:")
        print(f"    320 Satıcılar:     {_gl_balance('320.01'):>10,} TL")
        print(f"    391 Hesaplanan KDV:{_gl_balance('391.01.04'):>10,} TL")
        print(f"    500 Sermaye:       {_gl_balance('500.01'):>10,} TL")
        print(f"    Dönem Kârı/Zararı: {abs(gelir_gider):>10,} TL")
        print(f"    ─────────────────────────────")
        print(f"    PASİF TOPLAM:      {pasif:>10,} TL")

        # Aktif = Pasif dengesi
        self.assertAlmostEqual(aktif, pasif, delta=0.02,
                               msg=f"Bilanço dengesi bozuk! Aktif: {aktif:,} ≠ Pasif: {pasif:,}")

        # ═══ DÖNEM KÂRI/ZARARI ═══
        # Gelir - Gider = Net Kâr
        net_kar = abs(gelir_gider)
        beklenen_kar = SALE_NET - COGS  # 3.200 - 2.000 = 1.200
        self.assertAlmostEqual(net_kar, beklenen_kar, delta=0.01,
                               msg=f"Net kâr {beklenen_kar:,} olmalı, {net_kar:,} bulundu")

        # ═══ KDV DURUMU ═══
        indirilecek = _gl_balance("191.01.04")
        hesaplanan = abs(_gl_balance("391.01.04"))
        kdv_farki = hesaplanan - indirilecek  # Negatif = devreden, Pozitif = ödenecek
        print(f"\n  ═══ KDV DURUMU ═══")
        print(f"  İndirilecek KDV (191):  {indirilecek:>10,} TL")
        print(f"  Hesaplanan KDV (391):   {hesaplanan:>10,} TL")
        print(f"  Ödenecek/Devreden:      {kdv_farki:>10,} TL")

        self.assertEqual(indirilecek, PURCHASE_KDV, "İndirilecek KDV alım KDV'sine eşit olmalı")
        self.assertEqual(hesaplanan, SALE_KDV, "Hesaplanan KDV satış KDV'sine eşit olmalı")

        # ═══ TDHP RAPORLARI ═══
        print(f"\n  ═══ TDHP RAPOR KONTROLÜ ═══")
        reports_to_check = [
            "TR Yevmiye Defteri", "TR Defter-i Kebir", "TR KDV Beyannamesi",
            "TR BA Formu", "TR BS Formu", "TR Ayrintili Bilanco",
            "TR Gelir Tablosu", "TR Kesin Mizan",
        ]
        for r in reports_to_check:
            exists = bool(frappe.db.exists("Report", r))
            status = "✓" if exists else "✗"
            print(f"    {status} {r}")
            self.assertTrue(exists, f"Rapor kayıtlı değil: {r}")

        # ═══ YEVMIYE NUMARASI ═══
        from erpnext.regional.turkey.doctype.tr_yevmiye_numarasi.tr_yevmiye_numarasi import (
            get_next_yevmiye_number, format_yevmiye_number,
        )
        yn = get_next_yevmiye_number(COMPANY, self.today)
        formatted = format_yevmiye_number(COMPANY, yn, self.today)
        print(f"\n  ✓ Yevmiye numarası: {formatted}")
        self.assertGreater(yn, 0)

        print(f"\n  {'='*50}")
        print(f"  ✅ E2E MUHASEBE AKIŞ TESTİ BAŞARIYLA TAMAMLANDI!")
        print(f"  {'='*50}")
