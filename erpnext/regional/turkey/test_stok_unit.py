# Unit Tests - CADRO ERP2 Stok Modulu
import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt, nowdate, add_days

TODAY = str(nowdate())
TOMORROW = str(add_days(TODAY, 1))
COMPANY = "CADRO E2E Test A.Ş."
ABBR = "E2E"
SUPPLIER = "Akis Tedarikci A.S."
ITEM = "SMK-MAL-001"
WAREHOUSE = f"Stores - {ABBR}"


class TestStokTemel(IntegrationTestCase):

    def setUp(self):
        if not frappe.db.exists("Company", COMPANY):
            frappe.get_doc({"doctype":"Company","company_name":COMPANY,"abbr":ABBR,
                "default_currency":"TRY","country":"Turkey",
                "create_chart_of_accounts_based_on":"Standard Template",
                "chart_of_accounts":"Turkey - Chart of Accounts",
                "enable_perpetual_inventory":1}).insert(ignore_permissions=True)
            frappe.db.commit()
        if not frappe.db.exists("Supplier", SUPPLIER):
            frappe.get_doc({"doctype":"Supplier","supplier_name":SUPPLIER,
                "supplier_group":frappe.db.get_value("Supplier Group",{"is_group":0})
            }).insert(ignore_permissions=True)
        if not frappe.db.exists("Item", ITEM):
            frappe.get_doc({"doctype":"Item","item_code":ITEM,"item_name":"Stok Test Mali",
                "item_group":frappe.db.get_value("Item Group",{"is_group":0}),
                "stock_uom":"Nos","is_stock_item":1,
                "item_defaults":[{"company":COMPANY,"default_warehouse":WAREHOUSE}]
            }).insert(ignore_permissions=True)
        frappe.db.commit()

    def test_stok_karti_mevcut(self):
        self.assertTrue(frappe.db.exists("Item", ITEM))

    def test_stok_warehouse_mevcut(self):
        self.assertTrue(frappe.db.exists("Warehouse", WAREHOUSE))

    def test_urun_stok_kalemidir(self):
        item = frappe.get_doc("Item", ITEM)
        self.assertTrue(item.is_stock_item)


class TestStokGirisCikis(IntegrationTestCase):

    def setUp(self):
        TestStokTemel().setUp()

    def _do_purchase(self, qty=100, rate=50):
        from erpnext.buying.doctype.purchase_order.mapper import make_purchase_receipt
        from erpnext.stock.doctype.purchase_receipt.mapper import make_purchase_invoice
        from erpnext.accounts.services.taxes import _get_taxes_and_charges
        po = frappe.get_doc({"doctype":"Purchase Order","company":COMPANY,
            "supplier":SUPPLIER,"currency":"TRY","transaction_date":TODAY,
            "schedule_date":TODAY,"set_warehouse":WAREHOUSE,
            "items":[{"item_code":ITEM,"qty":qty,"rate":rate,
                       "schedule_date":TODAY,"warehouse":WAREHOUSE}]})
        for row in _get_taxes_and_charges("Purchase Taxes and Charges Template",f"KDV %20 - {ABBR}"):
            po.append("taxes",row)
        po.insert(ignore_permissions=True); po.submit()
        pr = make_purchase_receipt(po.name); pr.insert(ignore_permissions=True); pr.submit()
        pi = make_purchase_invoice(pr.name); pi.bill_no="STK-001"; pi.bill_date=TODAY
        pi.insert(ignore_permissions=True); pi.submit()
        return po, pr, pi

    def _get_stock(self):
        r = frappe.db.get_value("Bin",{"item_code":ITEM,"warehouse":WAREHOUSE},
                                ["actual_qty","stock_value"])
        return (flt(r[0]),flt(r[1],2)) if r else (0.0,0.0)

    def test_purchase_increases_stock(self):
        q_before, _ = self._get_stock()
        self._do_purchase(qty=50, rate=100)
        q_after, _ = self._get_stock()
        self.assertGreaterEqual(q_after, q_before + 50)

    def test_purchase_receipt_before_invoice(self):
        from erpnext.buying.doctype.purchase_order.mapper import make_purchase_receipt
        from erpnext.accounts.services.taxes import _get_taxes_and_charges
        po = frappe.get_doc({"doctype":"Purchase Order","company":COMPANY,
            "supplier":SUPPLIER,"currency":"TRY","transaction_date":TODAY,
            "schedule_date":TODAY,"set_warehouse":WAREHOUSE,
            "items":[{"item_code":ITEM,"qty":10,"rate":50,
                       "schedule_date":TODAY,"warehouse":WAREHOUSE}]})
        for row in _get_taxes_and_charges("Purchase Taxes and Charges Template",f"KDV %20 - {ABBR}"):
            po.append("taxes",row)
        po.insert(ignore_permissions=True); po.submit()
        q_before, _ = self._get_stock()
        pr = make_purchase_receipt(po.name)
        pr.insert(ignore_permissions=True); pr.submit()
        q_after, _ = self._get_stock()
        self.assertEqual(q_after, q_before + 10)

    def test_stock_ledger_entry_created(self):
        self._do_purchase(qty=5, rate=100)
        sle_count = frappe.db.count("Stock Ledger Entry",
            {"item_code":ITEM,"warehouse":WAREHOUSE})
        self.assertGreater(sle_count, 0, "Stock Ledger Entry olusmadi!")


class TestDepoTransferi(IntegrationTestCase):

    def setUp(self):
        TestStokTemel().setUp()

    def test_transfer_preserves_total_stock(self):
        from erpnext.stock.doctype.stock_entry.stock_entry_utils import make_stock_entry
        target_wh = f"Finished Goods - {ABBR}"
        TestStokGirisCikis().setUp()
        TestStokGirisCikis()._do_purchase(qty=100, rate=50)
        gl_before = frappe.db.sql("SELECT COALESCE(SUM(debit-credit),0) FROM `tabGL Entry` WHERE company=%s AND account LIKE '153%%' AND is_cancelled=0",(COMPANY,))[0][0]
        gl_before = flt(gl_before, 2)
        se = make_stock_entry(item_code=ITEM, source=WAREHOUSE, target=target_wh,
                              qty=20, company=COMPANY)
        self.assertIsNotNone(se)
        gl_after = frappe.db.sql("SELECT COALESCE(SUM(debit-credit),0) FROM `tabGL Entry` WHERE company=%s AND account LIKE '153%%' AND is_cancelled=0",(COMPANY,))[0][0]
        gl_after = flt(gl_after, 2)
        self.assertAlmostEqual(gl_before, gl_after, delta=0.01)
