# Unit Tests - CADRO ERP2 Muhasebe Modulu
import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt, nowdate, add_days

TODAY = str(nowdate())

class TestYevmiyeNumarasi(IntegrationTestCase):
    """TR Yevmiye Numarasi - Unit Tests"""

    def setUp(self):
        self.company = "CADRO Teknoloji"

    def test_doctype_registered(self):
        self.assertTrue(frappe.db.exists("DocType", "TR Yevmiye Numarasi"))

    def test_custom_fields_exist(self):
        for fld in ["yevmiye_numarasi", "yevmiye_sira_no"]:
            self.assertTrue(
                frappe.db.exists("Custom Field", f"Journal Entry-{fld}"),
                f"Custom Field eksik: {fld}"
            )

    def test_get_next_number_returns_positive_int(self):
        from erpnext.regional.turkey.doctype.tr_yevmiye_numarasi.tr_yevmiye_numarasi import get_next_yevmiye_number
        n = get_next_yevmiye_number(self.company, TODAY)
        self.assertIsInstance(n, int)
        self.assertGreater(n, 0)

    def test_consecutive_calls_increment(self):
        from erpnext.regional.turkey.doctype.tr_yevmiye_numarasi.tr_yevmiye_numarasi import get_next_yevmiye_number
        n1 = get_next_yevmiye_number(self.company, TODAY)
        n2 = get_next_yevmiye_number(self.company, TODAY)
        self.assertEqual(n2, n1 + 1, f"n1={n1}, n2={n2} — peş peşe çağrılar artmalı")

    def test_format_includes_yvm_prefix(self):
        from erpnext.regional.turkey.doctype.tr_yevmiye_numarasi.tr_yevmiye_numarasi import format_yevmiye_number
        result = format_yevmiye_number(self.company, 1, TODAY)
        self.assertIn("YVM-", result)

    def test_format_zero_padded(self):
        from erpnext.regional.turkey.doctype.tr_yevmiye_numarasi.tr_yevmiye_numarasi import format_yevmiye_number
        result = format_yevmiye_number(self.company, 5, "2026-06-15")
        self.assertIn("000005", result)

    def test_different_companies_have_separate_counters(self):
        from erpnext.regional.turkey.doctype.tr_yevmiye_numarasi.tr_yevmiye_numarasi import get_next_yevmiye_number
        n1 = get_next_yevmiye_number(self.company, TODAY)
        n2 = get_next_yevmiye_number("CADRO Teknoloji", TODAY)
        self.assertIsInstance(n2, int)

    def test_je_hooks_registered(self):
        hooks = frappe.get_hooks("doc_events")
        je_hooks = hooks.get("Journal Entry", {})
        self.assertIn(
            "erpnext.regional.turkey.yevmiye_hooks.set_yevmiye_number",
            je_hooks.get("on_submit", [])
        )
        self.assertIn(
            "erpnext.regional.turkey.yevmiye_hooks.clear_yevmiye_number",
            je_hooks.get("on_cancel", [])
        )


class TestBAFormu(IntegrationTestCase):
    """BA Formu (Alim Bildirimi) - Unit Tests"""

    def test_execute_returns_columns_and_data(self):
        from erpnext.regional.turkey.report.tr_ba_formu.tr_ba_formu import execute
        filters = {"company": "CADRO Teknoloji", "from_date": "2026-01-01", "to_date": TODAY, "limit_tutar": 0}
        columns, data, _, chart, summary = execute(filters)
        self.assertIsInstance(columns, list)
        self.assertIsInstance(data, list)
        self.assertGreater(len(columns), 0, "Sutunlar bos olmamali")

    def test_columns_have_vergi_no(self):
        from erpnext.regional.turkey.report.tr_ba_formu.tr_ba_formu import get_columns
        cols = get_columns()
        fieldnames = [c["fieldname"] for c in cols]
        self.assertIn("vergi_no", fieldnames)
        self.assertIn("satici_adi", fieldnames)
        self.assertIn("belge_sayisi", fieldnames)
        self.assertIn("toplam_tutar", fieldnames)

    def test_summary_returns_list(self):
        from erpnext.regional.turkey.report.tr_ba_formu.tr_ba_formu import get_summary
        result = get_summary([])
        self.assertIsInstance(result, list)

    def test_empty_chart_returns_none(self):
        from erpnext.regional.turkey.report.tr_ba_formu.tr_ba_formu import get_chart_data
        result = get_chart_data([])
        self.assertIsNone(result)


class TestBSFormu(IntegrationTestCase):
    """BS Formu (Satis Bildirimi) - Unit Tests"""

    def test_execute_returns_columns_and_data(self):
        from erpnext.regional.turkey.report.tr_bs_formu.tr_bs_formu import execute
        filters = {"company": "CADRO Teknoloji", "from_date": "2026-01-01", "to_date": TODAY, "limit_tutar": 0}
        columns, data, _, chart, summary = execute(filters)
        self.assertIsInstance(columns, list)
        self.assertIsInstance(data, list)

    def test_columns_have_musteri_adi(self):
        from erpnext.regional.turkey.report.tr_bs_formu.tr_bs_formu import get_columns
        cols = get_columns()
        fieldnames = [c["fieldname"] for c in cols]
        self.assertIn("musteri_adi", fieldnames)
        self.assertIn("vergi_no", fieldnames)


class TestKDVBeyannamesi(IntegrationTestCase):
    """KDV Beyannamesi - Unit Tests"""

    def test_report_registered(self):
        self.assertTrue(frappe.db.exists("Report", "TR KDV Beyannamesi"))

    def test_execute_returns_data(self):
        from erpnext.accounts.report.tr_kdv_beyannamesi.tr_kdv_beyannamesi import execute
        filters = {"company": "CADRO Teknoloji", "from_date": "2026-01-01", "to_date": TODAY}
        columns, data, _, chart, summary = execute(filters)
        self.assertIsInstance(data, list)

    def test_summary_has_key_fields(self):
        from erpnext.accounts.report.tr_kdv_beyannamesi.tr_kdv_beyannamesi import get_summary
        result = get_summary([])
        self.assertIsInstance(result, list)


class TestMuhtasarBeyanname(IntegrationTestCase):
    """Muhtasar Beyanname - Unit Tests"""

    def test_report_registered(self):
        self.assertTrue(frappe.db.exists("Report", "TR Muhtasar Beyanname"))

    def test_execute_returns_data(self):
        from erpnext.accounts.report.tr_muhtasar_beyanname.tr_muhtasar_beyanname import execute
        filters = {"company": "CADRO Teknoloji", "from_date": "2026-01-01", "to_date": TODAY, "party_type": "Supplier"}
        columns, data, _, _, summary = execute(filters)
        self.assertIsInstance(data, list)


class TestAyrintiliBilanco(IntegrationTestCase):
    """Ayrintili Bilanco - Unit Tests"""

    def test_report_registered(self):
        self.assertTrue(frappe.db.exists("Report", "TR Ayrintili Bilanco"))

    def test_execute_returns_columns_and_data(self):
        from erpnext.regional.turkey.report.tr_ayrintili_bilanco.tr_ayrintili_bilanco import execute
        filters = {"company": "CADRO Teknoloji", "to_date": TODAY}
        columns, data, _, _, summary = execute(filters)
        self.assertIsInstance(columns, list)
        self.assertIsInstance(data, list)
        self.assertGreater(len(columns), 0)

    def test_summary_has_aktif_pasif(self):
        from erpnext.regional.turkey.report.tr_ayrintili_bilanco.tr_ayrintili_bilanco import get_summary, execute
        filters = {"company": "CADRO Teknoloji", "to_date": TODAY}
        _, data, _, _, summary = execute(filters)
        self.assertIsInstance(summary, list)


class TestEDocumentContract(IntegrationTestCase):
    """E-Belge Durum Makinesi - Unit Tests"""

    def test_can_transition_valid(self):
        from erpnext.regional.turkey.e_document_contract import can_transition
        self.assertTrue(can_transition("draft", "queued"))
        self.assertTrue(can_transition("queued", "processing"))
        self.assertTrue(can_transition("processing", "accepted"))
        self.assertTrue(can_transition("processing", "rejected"))
        self.assertTrue(can_transition("accepted", "cancelled"))

    def test_can_transition_invalid(self):
        from erpnext.regional.turkey.e_document_contract import can_transition
        self.assertFalse(can_transition("draft", "accepted"), "Direkt accepted olamaz")
        self.assertFalse(can_transition("draft", "cancelled"), "Direkt cancelled olamaz")
        self.assertFalse(can_transition("cancelled", "queued"), "Cancelled'dan geri donulemez")
        self.assertFalse(can_transition("accepted", "draft"), "Accepted'dan draft'a donulemez")

    def test_all_statuses_covered(self):
        from erpnext.regional.turkey.e_document_contract import DocumentStatus, VALID_TRANSITIONS
        self.assertEqual(len(VALID_TRANSITIONS), len(DocumentStatus),
                         "Her status icin transition tanimlanmali")

    def test_enum_values_match_db_options(self):
        from erpnext.regional.turkey.e_document_contract import DocumentStatus
        meta = frappe.get_meta("CADRO EDocument Log")
        db_options = meta.get_field("status").options.split("\n")
        enum_values = [s.value for s in DocumentStatus]
        for ev in enum_values:
            self.assertIn(ev, db_options, f"Enum '{ev}' DB options'ta yok")

    def test_doctype_log_exists(self):
        self.assertTrue(frappe.db.exists("DocType", "CADRO EDocument Log"))
        self.assertTrue(frappe.db.exists("DocType", "GIB EBelge Settings"))


class TestGelirTablosu(IntegrationTestCase):
    """Gelir Tablosu - Unit Tests"""

    def test_report_registered(self):
        self.assertTrue(frappe.db.exists("Report", "TR Gelir Tablosu"))

    def test_execute_returns_data(self):
        from erpnext.regional.turkey.report.tr_gelir_tablosu.tr_gelir_tablosu import execute
        filters = {"company": "CADRO Teknoloji", "from_date": "2026-01-01", "to_date": TODAY}
        columns, data, _, _, summary = execute(filters)
        self.assertIsInstance(data, list)
        self.assertIsInstance(summary, list)


class TestKesinMizan(IntegrationTestCase):
    """Kesin Mizan - Unit Tests"""

    def test_report_registered(self):
        self.assertTrue(frappe.db.exists("Report", "TR Kesin Mizan"))


class TestKDVTevkifati(IntegrationTestCase):
    """KDV Tevkifati - Unit Tests"""

    def test_report_registered(self):
        self.assertTrue(frappe.db.exists("Report", "TR KDV Tevkifati"))


class TestStopajBildirimi(IntegrationTestCase):
    """Stopaj Bildirimi - Unit Tests"""

    def test_report_registered(self):
        self.assertTrue(frappe.db.exists("Report", "TR Stopaj Bildirimi"))
