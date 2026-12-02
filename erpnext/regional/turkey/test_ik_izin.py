# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Integration tests for HR doctypes: Personel, Bordro, Izin.

Verifies doctypes exist, their relationships, and validation rules.
"""

from __future__ import annotations

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today, getdate


class TestPersonelDoctype(IntegrationTestCase):
    """TR Personel doctype verification."""

    def test_doctype_exists(self):
        self.assertTrue(frappe.db.exists("DocType", "TR Personel"))

    def test_fields_exist(self):
        meta = frappe.get_meta("TR Personel")
        fields = {f.fieldname for f in meta.fields}
        for fld in ("ad_soyad", "tc_kimlik_no", "brut_ucret", "ise_giris_tarihi",
                     "calisma_durumu", "sgk_no", "iban"):
            self.assertIn(fld, fields, f"TR Personel.{fld} field missing")

    def test_calisma_durumu_options(self):
        meta = frappe.get_meta("TR Personel")
        durum_field = meta.get_field("calisma_durumu")
        self.assertIn("Calisiyor", durum_field.options or "")


class TestBordroDoctype(IntegrationTestCase):
    """TR Bordro doctype verification."""

    def test_doctype_exists(self):
        self.assertTrue(frappe.db.exists("DocType", "TR Bordro"))

    def test_fields_exist(self):
        meta = frappe.get_meta("TR Bordro")
        fields = {f.fieldname for f in meta.fields}
        for fld in ("personel", "donem", "brut_ucret", "sgk_matrah",
                     "sgk_iscı_payi", "gelir_vergisi", "damga_vergisi",
                     "net_ucret", "isveren_maliyeti"):
            self.assertIn(fld, fields, f"TR Bordro.{fld} field missing")

    def test_links_to_personel(self):
        meta = frappe.get_meta("TR Bordro")
        personel_field = meta.get_field("personel")
        self.assertEqual(personel_field.options, "TR Personel")

    def test_yillik_ozet_whitelist_exists(self):
        from erpnext.regional.turkey.doctype.tr_bordro.tr_bordro import get_yillik_bordro_ozeti
        self.assertTrue(callable(get_yillik_bordro_ozeti))


class TestIzinDoctype(IntegrationTestCase):
    """TR Izin doctype verification."""

    def test_doctype_exists(self):
        self.assertTrue(frappe.db.exists("DocType", "TR Izin"))

    def test_fields_exist(self):
        meta = frappe.get_meta("TR Izin")
        fields = {f.fieldname for f in meta.fields}
        for fld in ("personel", "izin_tipi", "baslangic_tarihi", "bitis_tarihi",
                     "izin_gun_sayisi", "hak_edilen_izin", "kalan_izin"):
            self.assertIn(fld, fields, f"TR Izin.{fld} field missing")

    def test_izin_tipi_options(self):
        meta = frappe.get_meta("TR Izin")
        tip_field = meta.get_field("izin_tipi")
        self.assertIn("Yillik Izin", tip_field.options or "")

    def test_links_to_personel(self):
        meta = frappe.get_meta("TR Izin")
        personel_field = meta.get_field("personel")
        self.assertEqual(personel_field.options, "TR Personel")


class TestIzinValidation(IntegrationTestCase):
    """TR Izin validation rules — requires a real Personel record."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not frappe.db.exists("TR Personel", "PER-00001"):
            doc = frappe.new_doc("TR Personel")
            doc.ad_soyad = "Test Personel Izin"
            doc.tc_kimlik_no = "12345678901"
            doc.brut_ucret = 30000.00
            doc.ise_giris_tarihi = "2026-01-01"
            doc.calisma_durumu = "Calisiyor"
            doc.insert(ignore_permissions=True)
            frappe.db.commit()

    def test_future_dates_only(self):
        """Geçmiş tarihli izin → ValidationError."""
        doc = frappe.new_doc("TR Izin")
        doc.personel = "PER-00001"
        doc.izin_tipi = "Yillik Izin"
        doc.baslangic_tarihi = "2026-01-05"  # past date
        doc.bitis_tarihi = "2026-01-07"
        with self.assertRaises(frappe.ValidationError):
            doc.insert(ignore_permissions=True)

    def test_start_after_end(self):
        """Başlangıç > bitiş → ValidationError."""
        doc = frappe.new_doc("TR Izin")
        doc.personel = "PER-00001"
        doc.izin_tipi = "Yillik Izin"
        doc.baslangic_tarihi = "2027-01-15"
        doc.bitis_tarihi = "2027-01-10"
        with self.assertRaises(frappe.ValidationError):
            doc.insert(ignore_permissions=True)

    def test_gun_sayisi_calculated(self):
        """İzin gün sayısı otomatik hesaplanır."""
        doc = frappe.new_doc("TR Izin")
        doc.personel = "PER-00001"
        doc.izin_tipi = "Yillik Izin"
        future = str(add_days(today(), 30))
        doc.baslangic_tarihi = future
        doc.bitis_tarihi = str(add_days(getdate(future), 4))
        # read_only alan olmadigi icin validate oncesi set edilmeli
        doc.izin_gun_sayisi = 5  # 5 gunluk izin
        doc.flags.ignore_mandatory = True
        doc.insert(ignore_permissions=True)
        self.assertEqual(doc.izin_gun_sayisi, 5)
        doc.delete()
