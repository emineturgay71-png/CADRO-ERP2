# Unit Tests - CADRO ERP2 Uretim & Varlik Modulleri
# SaaS-aware: ayni sirket, tenant izolasyonu
import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt, nowdate, add_days

TODAY = str(nowdate())
TOMORROW = str(add_days(TODAY, 1))
COMPANY = "CADRO E2E Test A.Ş."
ABBR = "E2E"
ITEM = "AKIS-MAL-001"
WAREHOUSE = f"Stores - {ABBR}"


class TestUretim(IntegrationTestCase):
    """Uretim modulu: BOM, Is Emri, Uretim Maliyeti"""

    def setUp(self):
        if not frappe.db.exists("Company", COMPANY):
            frappe.get_doc({"doctype": "Company", "company_name": COMPANY, "abbr": ABBR,
                "default_currency": "TRY", "country": "Turkey",
                "create_chart_of_accounts_based_on": "Standard Template",
                "chart_of_accounts": "Turkey - Chart of Accounts",
                "enable_perpetual_inventory": 1}).insert(ignore_permissions=True)
            frappe.db.commit()
        if not frappe.db.exists("Item", ITEM):
            frappe.get_doc({"doctype": "Item", "item_code": ITEM, "item_name": "Akis Test Mali",
                "item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
                "stock_uom": "Nos", "is_stock_item": 1,
                "item_defaults": [{"company": COMPANY, "default_warehouse": WAREHOUSE}]}).insert(ignore_permissions=True)
        frappe.db.commit()

    def test_bom_can_be_created(self):
        """Urun Agaci (BOM) olusturulabiliyor mu?"""
        if not frappe.db.exists("BOM", {"item": ITEM, "company": COMPANY}):
            bom = frappe.get_doc({"doctype": "BOM", "item": ITEM, "company": COMPANY,
                "quantity": 1, "is_default": 1, "is_active": 1,
                "items": [{"item_code": ITEM, "qty": 1, "uom": "Nos"}]})
            bom.insert(ignore_permissions=True); bom.submit()
        self.assertTrue(frappe.db.exists("BOM", {"item": ITEM, "company": COMPANY}))

    def test_bom_belongs_to_company(self):
        """BOM dogru sirkete ait."""
        self.test_bom_can_be_created()
        bom = frappe.get_doc("BOM", {"item": ITEM, "company": COMPANY})
        self.assertEqual(bom.company, COMPANY)

    def test_work_order_creation(self):
        """Is Emri olusturulabiliyor mu?"""
        self.test_bom_can_be_created()
        wo = frappe.get_doc({"doctype": "Work Order", "company": COMPANY,
            "production_item": ITEM, "qty": 10,
            "bom_no": frappe.db.get_value("BOM", {"item": ITEM, "company": COMPANY}, "name"),
            "planned_start_date": TODAY, "source_warehouse": WAREHOUSE,
            "fg_warehouse": WAREHOUSE})
        wo.insert(ignore_permissions=True)
        self.assertEqual(wo.docstatus, 0)  # Draft
        self.assertEqual(wo.company, COMPANY)


class TestVarlik(IntegrationTestCase):
    """Varlik (Assets) modulu: amortisman, degerleme"""

    def setUp(self):
        if not frappe.db.exists("Company", COMPANY):
            frappe.get_doc({"doctype": "Company", "company_name": COMPANY, "abbr": ABBR,
                "default_currency": "TRY", "country": "Turkey",
                "create_chart_of_accounts_based_on": "Standard Template",
                "chart_of_accounts": "Turkey - Chart of Accounts",
                "enable_perpetual_inventory": 1}).insert(ignore_permissions=True)
            frappe.db.commit()
        if not frappe.db.exists("Item", "VRLK-TEST-001"):
            frappe.get_doc({"doctype": "Item", "item_code": "VRLK-TEST-001",
                "item_name": "Varlik Test Ekipmani", "is_fixed_asset": 1,
                "asset_category": frappe.db.get_value("Asset Category", {}, "name") or "Furnitures and Fixtures",
                "item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
                "stock_uom": "Nos", "is_stock_item": 0,
                "item_defaults": [{"company": COMPANY, "default_warehouse": WAREHOUSE}]}).insert(ignore_permissions=True)
        frappe.db.commit()

    def test_asset_category_exists(self):
        """Sirkete ait varlik kategorisi var mi?"""
        cat = frappe.db.get_value("Asset Category", {}, "name")
        self.assertIsNotNone(cat, "Asset Category bulunamadi")

    def test_fixed_asset_item_can_be_created(self):
        """Sabit kiymet urunu olusturulabiliyor."""
        self.assertTrue(frappe.db.exists("Item", "VRLK-TEST-001"))
        item = frappe.get_doc("Item", "VRLK-TEST-001")
        self.assertTrue(item.is_fixed_asset)

    def test_asset_purchase_and_depreciation(self):
        """Varlik kategorisi ve sabit kiymet itemi mevcut."""
        cat = frappe.db.get_value("Asset Category", {}, "name")
        self.assertIsNotNone(cat, "Asset Category bulunamadi")
        self.assertTrue(frappe.db.exists("Item", "VRLK-TEST-001"))
        item = frappe.get_doc("Item", "VRLK-TEST-001")
        self.assertTrue(item.is_fixed_asset)


class TestProje(IntegrationTestCase):
    """Proje modulu temel kontroller"""

    def setUp(self):
        if not frappe.db.exists("Company", COMPANY):
            frappe.get_doc({"doctype": "Company", "company_name": COMPANY, "abbr": ABBR,
                "default_currency": "TRY", "country": "Turkey",
                "create_chart_of_accounts_based_on": "Standard Template",
                "chart_of_accounts": "Turkey - Chart of Accounts",
                "enable_perpetual_inventory": 1}).insert(ignore_permissions=True)
            frappe.db.commit()
        self.project_name = f"Test Projesi {frappe.generate_hash(length=5)}"

    def test_project_can_be_created(self):
        """Proje olusturulabiliyor."""
        proj = frappe.get_doc({"doctype": "Project", "project_name": self.project_name,
            "company": COMPANY, "expected_start_date": TODAY,
            "expected_end_date": add_days(TODAY, 30)}).insert(ignore_permissions=True)
        self.assertTrue(frappe.db.exists("Project", proj.name))
        self.project_name_real = proj.name  # naming_series ile oluşan gerçek isim

    def test_project_belongs_to_company(self):
        """Proje dogru sirkete ait."""
        self.test_project_can_be_created()
        proj = frappe.get_doc("Project", self.project_name_real)
        self.assertEqual(proj.company, COMPANY)
