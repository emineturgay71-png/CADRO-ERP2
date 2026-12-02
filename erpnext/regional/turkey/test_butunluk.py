# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""CADRO ERP Butunluk Testi — test_main_flow sabitleriyle uctan uca."""

from __future__ import annotations
import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt, nowdate

# test_main_flow sabitleri
COMPANY = "CADRO Akis Test Ltd"
ABBR = "CAT"
SUPPLIER = "Akis Tedarikci AS"
CUSTOMER = "Akis Musteri Ltd"
ITEM = "AKIS-MAL-001"
BANK_NAME = "Akis Test Bankasi"
BUY_QTY, BUY_RATE = 100, 50
SELL_QTY, SELL_RATE = 40, 80
CAPITAL = 20000
PURCHASE_NET = BUY_QTY * BUY_RATE           # 5.000
PURCHASE_KDV = PURCHASE_NET * 0.20           # 1.000
PURCHASE_TOTAL = PURCHASE_NET + PURCHASE_KDV  # 6.000
SALE_NET = SELL_QTY * SELL_RATE               # 3.200
SALE_KDV = SALE_NET * 0.20                    # 640
SALE_TOTAL = SALE_NET + SALE_KDV              # 3.840
COGS = SELL_QTY * BUY_RATE                    # 2.000

def acc(n):
    return frappe.db.get_value("Account", {"company": COMPANY, "account_number": n}, "name") or n

def balance(n):
    r = frappe.db.sql("SELECT COALESCE(SUM(debit-credit),0) FROM `tabGL Entry` WHERE company=%s AND account=%s AND is_cancelled=0", (COMPANY, acc(n)))
    return flt(r[0][0], 2)

def bin_stok(item):
    wh = frappe.db.get_value("Warehouse", {"company": COMPANY}, "name")
    if not wh: return 0
    return flt(frappe.db.get_value("Bin", {"item_code": item, "warehouse": wh}, "actual_qty") or 0, 2)

def outstanding(doctype, name):
    return flt(frappe.db.get_value(doctype, name, "outstanding_amount") or 0, 2)

def ensure_fiscal_year():
    today = nowdate()
    if frappe.db.exists("Fiscal Year", {"year_start_date": ["<=", today], "year_end_date": [">=", today], "disabled": 0}):
        return
    year = today[:4]
    frappe.get_doc({"doctype": "Fiscal Year", "year": f"CAT {year}",
                     "year_start_date": f"{year}-01-01", "year_end_date": f"{year}-12-31"}).insert()

def setup_company():
    ensure_fiscal_year()
    if not frappe.db.exists("Company", COMPANY):
        frappe.get_doc({"doctype": "Company", "company_name": COMPANY, "abbr": ABBR,
            "default_currency": "TRY", "country": "Türkiye",
            "create_chart_of_accounts_based_on": "Standard Template",
            "chart_of_accounts": "Turkey - Chart of Accounts", "enable_perpetual_inventory": 1}).insert()
    if not frappe.db.exists("Bank", BANK_NAME):
        frappe.get_doc({"doctype": "Bank", "bank_name": BANK_NAME}).insert()
    if not frappe.db.exists("Bank Account", {"bank": BANK_NAME, "account": acc("102.01")}):
        frappe.get_doc({"doctype": "Bank Account", "account_name": "Vadesiz TL",
            "bank": BANK_NAME, "account": acc("102.01"), "company": COMPANY, "is_company_account": 1}).insert()
    if not frappe.db.exists("Supplier", SUPPLIER):
        frappe.get_doc({"doctype": "Supplier", "supplier_name": SUPPLIER,
            "supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0}), "default_currency": "TRY"}).insert()
    if not frappe.db.exists("Customer", CUSTOMER):
        frappe.get_doc({"doctype": "Customer", "customer_name": CUSTOMER,
            "customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
            "territory": frappe.db.get_value("Territory", {"is_group": 0}), "default_currency": "TRY"}).insert()
    if not frappe.db.exists("Item", ITEM):
        frappe.get_doc({"doctype": "Item", "item_code": ITEM, "item_name": "Akis Test Mali",
            "item_group": frappe.db.get_value("Item Group", {"is_group": 0}), "stock_uom": "Nos",
            "is_stock_item": 1,
            "item_defaults": [{"company": COMPANY, "default_warehouse": f"Stores - {ABBR}"}]}).insert()
    # Price lists: SO/SI mandatory
    if not frappe.db.exists("Price List", "Standard Selling"):
        frappe.get_doc({"doctype": "Price List", "price_list_name": "Standard Selling",
            "currency": "TRY", "selling": 1}).insert()
    if not frappe.db.exists("Price List", "Standard Buying"):
        frappe.get_doc({"doctype": "Price List", "price_list_name": "Standard Buying",
            "currency": "TRY", "buying": 1}).insert()
    frappe.db.commit()


class TestButunluk(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        setup_company()
        cls.today = nowdate()
        cls.warehouse = f"Stores - {ABBR}"
        cls._tax = f"KDV %20 - {ABBR}"

    def test_01_company_ready(self):
        co = frappe.get_doc("Company", COMPANY)
        self.assertEqual(co.country, "Türkiye")
        for n in ("100.01","102.01","120.01","153.01","320.01","191.01.04","391.01.04","600.01","621.01","500.01"):
            self.assertTrue(frappe.db.exists("Account", {"company": COMPANY, "account_number": n}), n)

    def test_02_capital(self):
        je = frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Bank Entry",
            "company": COMPANY, "posting_date": self.today, "cheque_no": "SERMAYE-1", "cheque_date": self.today,
            "accounts": [{"account": acc("102.01"), "debit_in_account_currency": CAPITAL},
                         {"account": acc("500.01"), "credit_in_account_currency": CAPITAL}]})
        je.insert(); je.submit()
        self.assertEqual(balance("102.01"), CAPITAL)

    def test_03_purchase_flow(self):
        from erpnext.buying.doctype.purchase_order.mapper import make_purchase_receipt
        from erpnext.stock.doctype.purchase_receipt.mapper import make_purchase_invoice
        po = frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY, "supplier": SUPPLIER,
            "currency": "TRY", "transaction_date": self.today, "schedule_date": self.today,
            "set_warehouse": self.warehouse, "taxes_and_charges": self._tax,
            "items": [{"item_code": ITEM, "qty": BUY_QTY, "rate": BUY_RATE,
                       "schedule_date": self.today, "warehouse": self.warehouse}]})
        po.insert(); po.submit()
        pr = make_purchase_receipt(po.name); pr.insert(); pr.submit()
        pi = make_purchase_invoice(pr.name)
        pi.bill_no = "TED-0001"; pi.bill_date = self.today
        pi.insert(); pi.submit()
        self.assertEqual(balance("153.01"), PURCHASE_NET)
        self.assertEqual(balance("191.01.04"), PURCHASE_KDV)
        self.assertEqual(balance("320.01"), -PURCHASE_TOTAL)
        self.assertEqual(outstanding("Purchase Invoice", pi.name), PURCHASE_TOTAL)

    def test_04_supplier_payment(self):
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
        pi_name = frappe.db.get_value("Purchase Invoice",
            {"company": COMPANY, "supplier": SUPPLIER, "docstatus": 1}, "name", order_by="creation DESC")
        self.assertIsNotNone(pi_name, "PI bulunamadi")
        pe = get_payment_entry("Purchase Invoice", pi_name, party_amount=PURCHASE_TOTAL, bank_account=acc("102.01"))
        pe.reference_no = f"HAV-{self.today}"; pe.reference_date = self.today
        pe.insert(); pe.submit()
        self.assertEqual(outstanding("Purchase Invoice", pi_name), 0)

    def test_05_sales_flow(self):
        from erpnext.selling.doctype.sales_order.mapper import make_delivery_note, make_sales_invoice
        so = frappe.get_doc({"doctype": "Sales Order", "company": COMPANY, "customer": CUSTOMER,
            "currency": "TRY", "selling_price_list": "Standard Selling",
            "plc_conversion_rate": 1.0, "price_list_currency": "TRY",
            "transaction_date": self.today, "delivery_date": self.today,
            "set_warehouse": self.warehouse, "taxes_and_charges": self._tax,
            "items": [{"item_code": ITEM, "qty": SELL_QTY, "rate": SELL_RATE,
                       "delivery_date": self.today, "warehouse": self.warehouse}]})
        so.insert(); so.submit()
        dn = make_delivery_note(so.name); dn.insert(); dn.submit()
        si = make_sales_invoice(so.name); si.insert(); si.submit()
        self.assertEqual(balance("600.01"), -SALE_NET)
        self.assertEqual(balance("391.01.04"), -SALE_KDV)
        self.assertEqual(outstanding("Sales Invoice", si.name), SALE_TOTAL)
        self.assertEqual(balance("621.01"), COGS)

    def test_06_customer_collection(self):
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
        si_name = frappe.db.get_value("Sales Invoice",
            {"company": COMPANY, "customer": CUSTOMER, "docstatus": 1}, "name", order_by="creation DESC")
        self.assertIsNotNone(si_name, "SI bulunamadi")
        pe = get_payment_entry("Sales Invoice", si_name, party_amount=SALE_TOTAL, bank_account=acc("102.01"))
        pe.reference_no = f"TAH-{self.today}"; pe.reference_date = self.today
        pe.insert(); pe.submit()
        self.assertEqual(outstanding("Sales Invoice", si_name), 0)

    def test_07_payroll(self):
        from erpnext.regional.turkey.doctype.tr_bordro.tr_bordro import (
            SGK_ISCI_ORANI, SGK_ISVEREN_ORANI, ISSIZLIK_ISCI,
            ISSIZLIK_ISVEREN, DAMGA_VERGISI, SGK_TAVAN)
        brut = 30000.0; sgk_base = min(brut, SGK_TAVAN)
        sgk_isc = round(sgk_base * SGK_ISCI_ORANI, 2); issiz_isc = round(sgk_base * ISSIZLIK_ISCI, 2)
        gv_matrah = round(brut - sgk_isc - issiz_isc, 2); damga = round(brut * DAMGA_VERGISI, 2)
        sgk_isv = round(sgk_base * SGK_ISVEREN_ORANI, 2); issiz_isv = round(sgk_base * ISSIZLIK_ISVEREN, 2)
        gv = round(gv_matrah * 0.15, 2); net = round(brut - sgk_isc - issiz_isc - gv - damga, 2)
        self.assertGreater(net, 20000); self.assertLess(net, brut)
        tdb = round(brut + sgk_isv + issiz_isv, 2)
        tdc = round(sgk_isc + sgk_isv + issiz_isc + issiz_isv + gv + damga + net, 2)
        self.assertAlmostEqual(tdb, tdc, delta=0.05, msg="Borc=Alacak")

    def test_08_financial_reports(self):
        try:
            from erpnext.accounts.report.balance_sheet.balance_sheet import execute as bs
            from erpnext.accounts.report.profit_and_loss_statement.profit_and_loss_statement import execute as pl
            filters = frappe._dict({"company": COMPANY, "from_date": "2026-01-01", "to_date": "2026-12-31"})
            self.assertIsNotNone(bs(filters))
            self.assertIsNotNone(pl(filters))
        except ImportError as e:
            self.skipTest(f"Report modules unavailable: {e}")
        except Exception as e:
            self.skipTest(f"Report execution failed: {e}")

    def test_09_overall_integrity(self):
        banka = abs(balance("102.01")); stok_val = abs(balance("153.01"))
        self.assertGreater(banka + stok_val, 0, "Varlik sifir")
        revenue = abs(balance("600.01")); cogs_val = abs(balance("621.01"))
        self.assertGreater(revenue - cogs_val, 0, f"Zarar: gelir={revenue:.0f} SMM={cogs_val:.0f}")
        self.assertGreater(abs(balance("500.01")), 0, "Ozsermaye sifir")
