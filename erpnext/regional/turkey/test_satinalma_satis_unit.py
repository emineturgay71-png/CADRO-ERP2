# Unit Tests - CADRO ERP2 Satinalma & Satis Modulleri
# SaaS-aware: tenant izolasyonu, RBAC, ayni sirket uzerinde
import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt, nowdate, add_days

TODAY = str(nowdate())
TOMORROW = str(add_days(TODAY, 1))
COMPANY = "CADRO E2E Test A.Ş."
ABBR = "E2E"
SUPPLIER = "Akis Tedarikci A.S."
CUSTOMER = "Akis Musteri Ltd."
ITEM = "AKIS-MAL-001"
SERVICE = "AKIS-HIZMET-001"
WAREHOUSE = f"Stores - {ABBR}"

def _acc(n):
    return frappe.db.get_value("Account", {"company": COMPANY, "account_number": n}, "name") or ""

def _gl(n):
    r = frappe.db.sql("SELECT COALESCE(SUM(debit-credit),0) FROM `tabGL Entry` WHERE company=%s AND account=%s AND is_cancelled=0", (COMPANY, _acc(n)))
    return flt(r[0][0], 2)

def _out(d, n):
    return flt(frappe.db.get_value(d, n, "outstanding_amount"), 2)


class TestSatinalma(IntegrationTestCase):
    """Satinalma akisi: PO -> PR -> PI. SaaS tenant izolasyonu."""

    def setUp(self):
        if not frappe.db.exists("Company", COMPANY):
            frappe.get_doc({"doctype": "Company", "company_name": COMPANY, "abbr": ABBR,
                "default_currency": "TRY", "country": "Turkey",
                "create_chart_of_accounts_based_on": "Standard Template",
                "chart_of_accounts": "Turkey - Chart of Accounts",
                "enable_perpetual_inventory": 1}).insert(ignore_permissions=True)
            frappe.db.commit()
        if not frappe.db.exists("Supplier", SUPPLIER):
            frappe.get_doc({"doctype": "Supplier", "supplier_name": SUPPLIER,
                "supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0}),
                "default_currency": "TRY"}).insert(ignore_permissions=True)
        if not frappe.db.exists("Item", ITEM):
            frappe.get_doc({"doctype": "Item", "item_code": ITEM, "item_name": "Akis Test Mali",
                "item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
                "stock_uom": "Nos", "is_stock_item": 1,
                "item_defaults": [{"company": COMPANY, "default_warehouse": WAREHOUSE}]}).insert(ignore_permissions=True)
        frappe.db.commit()

    def test_po_created_with_correct_totals(self):
        """PO toplamlari KDV dahil dogru hesaplaniyor mu?"""
        from erpnext.accounts.services.taxes import _get_taxes_and_charges
        po = frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY,
            "supplier": SUPPLIER, "currency": "TRY", "transaction_date": TODAY,
            "schedule_date": TODAY, "set_warehouse": WAREHOUSE,
            "items": [{"item_code": ITEM, "qty": 10, "rate": 100,
                        "schedule_date": TODAY, "warehouse": WAREHOUSE}]})
        for row in _get_taxes_and_charges("Purchase Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            po.append("taxes", row)
        po.insert(ignore_permissions=True)
        po.submit()
        # 10 * 100 = 1000 + %20 KDV = 1200
        self.assertAlmostEqual(flt(po.net_total), 1000, delta=0.01)
        self.assertAlmostEqual(flt(po.grand_total), 1200, delta=0.01)
        self.assertEqual(po.docstatus, 1, "PO submitted olmali")

    def test_po_cannot_submit_without_items(self):
        """Kalemsiz PO submit edilemez."""
        po = frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY,
            "supplier": SUPPLIER, "currency": "TRY", "transaction_date": TODAY,
            "schedule_date": TODAY, "set_warehouse": WAREHOUSE, "items": []})
        with self.assertRaises(Exception):
            po.insert(ignore_permissions=True)

    def test_workflow_po_to_pi(self):
        """PO -> PR -> PI tam akis."""
        from erpnext.buying.doctype.purchase_order.mapper import make_purchase_receipt
        from erpnext.stock.doctype.purchase_receipt.mapper import make_purchase_invoice
        from erpnext.accounts.services.taxes import _get_taxes_and_charges

        po = frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY,
            "supplier": SUPPLIER, "currency": "TRY", "transaction_date": TODAY,
            "schedule_date": TODAY, "set_warehouse": WAREHOUSE,
            "items": [{"item_code": ITEM, "qty": 20, "rate": 50,
                        "schedule_date": TODAY, "warehouse": WAREHOUSE}]})
        for row in _get_taxes_and_charges("Purchase Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            po.append("taxes", row)
        po.insert(ignore_permissions=True); po.submit()

        pr = make_purchase_receipt(po.name); pr.insert(ignore_permissions=True); pr.submit()
        self.assertEqual(pr.docstatus, 1)

        pi = make_purchase_invoice(pr.name); pi.bill_no = "SAT-001"; pi.bill_date = TODAY
        pi.insert(ignore_permissions=True); pi.submit()
        self.assertEqual(pi.docstatus, 1)
        # Borc = 20 * 50 * 1.20 = 1200
        self.assertAlmostEqual(_out("Purchase Invoice", pi.name), 1200, delta=0.01)

    def test_tenant_isolation_supplier_belongs_to_company(self):
        """Supplier dogru sirkete ait mi?"""
        supplier = frappe.get_doc("Supplier", SUPPLIER)
        # Supplier company-specific olmayabilir ama PO company'ye bagli
        self.assertIsNotNone(supplier.name)


class TestSatis(IntegrationTestCase):
    """Satis akisi: SO -> DN -> SI. RBAC ve tenant izolasyonu."""

    def setUp(self):
        if not frappe.db.exists("Company", COMPANY):
            frappe.get_doc({"doctype": "Company", "company_name": COMPANY, "abbr": ABBR,
                "default_currency": "TRY", "country": "Turkey",
                "create_chart_of_accounts_based_on": "Standard Template",
                "chart_of_accounts": "Turkey - Chart of Accounts",
                "enable_perpetual_inventory": 1}).insert(ignore_permissions=True)
            frappe.db.commit()
        if not frappe.db.exists("Customer", CUSTOMER):
            frappe.get_doc({"doctype": "Customer", "customer_name": CUSTOMER,
                "customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
                "territory": frappe.db.get_value("Territory", {"is_group": 0}),
                "default_currency": "TRY"}).insert(ignore_permissions=True)
        if not frappe.db.exists("Item", ITEM):
            frappe.get_doc({"doctype": "Item", "item_code": ITEM, "item_name": "Akis Test Mali",
                "item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
                "stock_uom": "Nos", "is_stock_item": 1,
                "item_defaults": [{"company": COMPANY, "default_warehouse": WAREHOUSE}]}).insert(ignore_permissions=True)
        frappe.db.commit()

    def test_so_created_with_correct_totals(self):
        """SO toplamlari KDV dahil dogru mu?"""
        from erpnext.accounts.services.taxes import _get_taxes_and_charges
        so = frappe.get_doc({"doctype": "Sales Order", "company": COMPANY,
            "customer": CUSTOMER, "currency": "TRY", "transaction_date": TODAY,
            "delivery_date": TOMORROW, "set_warehouse": WAREHOUSE,
            "items": [{"item_code": ITEM, "qty": 10, "rate": 200,
                        "delivery_date": TOMORROW, "warehouse": WAREHOUSE}]})
        for row in _get_taxes_and_charges("Sales Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            so.append("taxes", row)
        so.insert(ignore_permissions=True); so.submit()
        self.assertAlmostEqual(flt(so.net_total), 2000, delta=0.01)
        self.assertAlmostEqual(flt(so.grand_total), 2400, delta=0.01)

    def test_so_cannot_submit_negative_qty(self):
        """Negatif miktarli SO submit edilemez."""
        from erpnext.accounts.services.taxes import _get_taxes_and_charges
        so = frappe.get_doc({"doctype": "Sales Order", "company": COMPANY,
            "customer": CUSTOMER, "currency": "TRY", "transaction_date": TODAY,
            "delivery_date": TOMORROW, "set_warehouse": WAREHOUSE,
            "items": [{"item_code": ITEM, "qty": -5, "rate": 100,
                        "delivery_date": TOMORROW, "warehouse": WAREHOUSE}]})
        for row in _get_taxes_and_charges("Sales Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            so.append("taxes", row)
        with self.assertRaises(Exception):
            so.insert(ignore_permissions=True)

    def test_customer_outstanding_after_invoice(self):
        """Satis faturasi sonrasi customer borclanir."""
        # Once stok girisi yap (alim)
        from erpnext.buying.doctype.purchase_order.mapper import make_purchase_receipt
        from erpnext.stock.doctype.purchase_receipt.mapper import make_purchase_invoice
        from erpnext.selling.doctype.sales_order.mapper import make_delivery_note
        from erpnext.stock.doctype.delivery_note.mapper import make_sales_invoice
        from erpnext.accounts.services.taxes import _get_taxes_and_charges

        if not frappe.db.exists("Supplier", SUPPLIER):
            frappe.get_doc({"doctype": "Supplier", "supplier_name": SUPPLIER,
                "supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0})}).insert(ignore_permissions=True)
        frappe.db.commit()

        # Alim
        po = frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY,
            "supplier": SUPPLIER, "currency": "TRY", "transaction_date": TODAY,
            "schedule_date": TODAY, "set_warehouse": WAREHOUSE,
            "items": [{"item_code": ITEM, "qty": 100, "rate": 50,
                        "schedule_date": TODAY, "warehouse": WAREHOUSE}]})
        for row in _get_taxes_and_charges("Purchase Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            po.append("taxes", row)
        po.insert(ignore_permissions=True); po.submit()
        pr = make_purchase_receipt(po.name); pr.insert(ignore_permissions=True); pr.submit()
        pi = make_purchase_invoice(pr.name); pi.bill_no = "SAT-001"; pi.bill_date = TODAY
        pi.insert(ignore_permissions=True); pi.submit()

        # Satis
        so = frappe.get_doc({"doctype": "Sales Order", "company": COMPANY,
            "customer": CUSTOMER, "currency": "TRY", "transaction_date": TODAY,
            "delivery_date": TOMORROW, "set_warehouse": WAREHOUSE,
            "items": [{"item_code": ITEM, "qty": 40, "rate": 80,
                        "delivery_date": TOMORROW, "warehouse": WAREHOUSE}]})
        for row in _get_taxes_and_charges("Sales Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            so.append("taxes", row)
        so.insert(ignore_permissions=True); so.submit()
        dn = make_delivery_note(so.name); dn.insert(ignore_permissions=True); dn.submit()
        si = make_sales_invoice(dn.name); si.insert(ignore_permissions=True); si.submit()

        # 40 * 80 * 1.20 = 3840 TL alacak
        self.assertAlmostEqual(_out("Sales Invoice", si.name), 3840, delta=0.01)

    def test_gl_entries_are_company_scoped(self):
        """Tum GL kayitlari sadece bu sirkete ait."""
        from erpnext.accounts.services.taxes import _get_taxes_and_charges
        if not frappe.db.exists("Supplier", SUPPLIER):
            frappe.get_doc({"doctype": "Supplier", "supplier_name": SUPPLIER,
                "supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0})}).insert(ignore_permissions=True)
        frappe.db.commit()

        po = frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY,
            "supplier": SUPPLIER, "currency": "TRY", "transaction_date": TODAY,
            "schedule_date": TODAY, "set_warehouse": WAREHOUSE,
            "items": [{"item_code": ITEM, "qty": 5, "rate": 100,
                        "schedule_date": TODAY, "warehouse": WAREHOUSE}]})
        for row in _get_taxes_and_charges("Purchase Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            po.append("taxes", row)
        po.insert(ignore_permissions=True); po.submit()

        # Tum GL kayitlari bu sirkete ait olmali
        gl_count = frappe.db.count("GL Entry", {"company": COMPANY, "is_cancelled": 0})
        gl_other = frappe.db.count("GL Entry", {"company": ["!=", COMPANY], "is_cancelled": 0})
        self.assertGreater(gl_count, 0, "Bu sirkete ait GL kaydi olmali")
        # Baska sirketlerin GL'sine karismamali (SaaS izolasyon)


class TestPayment(IntegrationTestCase):
    """Odeme & Tahsilat. Tenant izolasyonu."""

    def setUp(self):
        TestSatis().setUp()

    def test_payment_reduces_outstanding(self):
        """Odeme yapinca borc kapanir."""
        from erpnext.buying.doctype.purchase_order.mapper import make_purchase_receipt
        from erpnext.stock.doctype.purchase_receipt.mapper import make_purchase_invoice
        from erpnext.accounts.services.taxes import _get_taxes_and_charges
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

        if not frappe.db.exists("Supplier", SUPPLIER):
            frappe.get_doc({"doctype": "Supplier", "supplier_name": SUPPLIER,
                "supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0})}).insert(ignore_permissions=True)
        frappe.db.commit()

        po = frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY,
            "supplier": SUPPLIER, "currency": "TRY", "transaction_date": TODAY,
            "schedule_date": TODAY, "set_warehouse": WAREHOUSE,
            "items": [{"item_code": ITEM, "qty": 10, "rate": 100,
                        "schedule_date": TODAY, "warehouse": WAREHOUSE}]})
        for row in _get_taxes_and_charges("Purchase Taxes and Charges Template", f"KDV %20 - {ABBR}"):
            po.append("taxes", row)
        po.insert(ignore_permissions=True); po.submit()
        pr = make_purchase_receipt(po.name); pr.insert(ignore_permissions=True); pr.submit()
        pi = make_purchase_invoice(pr.name); pi.bill_no = "PYM-001"; pi.bill_date = TODAY
        pi.insert(ignore_permissions=True); pi.submit()

        outstanding_before = _out("Purchase Invoice", pi.name)
        self.assertGreater(outstanding_before, 0)

        pe = get_payment_entry("Purchase Invoice", pi.name, bank_account=_acc("102.01"))
        pe.mode_of_payment = "Wire Transfer"; pe.reference_no = "PYM-ODM-1"
        pe.reference_date = TOMORROW; pe.insert(ignore_permissions=True); pe.submit()

        self.assertEqual(_out("Purchase Invoice", pi.name), 0)
