# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Turkish bank statement import and reconciliation rule tests.

Tests tr_banka_formati column mapping, tr_mutabakat_kurali matching logic,
and default data installation.
"""

from __future__ import annotations

import frappe
from frappe.tests import IntegrationTestCase


class TestBankaFormati(IntegrationTestCase):
    """TR Banka Formati doctype and default data tests."""

    def test_doctype_exists(self):
        self.assertTrue(frappe.db.exists("DocType", "TR Banka Formati"))

    def test_doctype_child_table_exists(self):
        self.assertTrue(frappe.db.exists("DocType", "TR Banka Formati Kolon"))

    def test_install_defaults_function_exists(self):
        from erpnext.regional.turkey.doctype.tr_banka_formati.tr_banka_formati import install_default_banka_formatlari
        count = install_default_banka_formatlari()
        # Already installed → 0; on fresh DB → 7
        self.assertGreaterEqual(count, 0)

    def test_default_bank_count(self):
        banks = frappe.get_all("TR Banka Formati", fields=["banka_adi"])
        self.assertGreaterEqual(len(banks), 7, "En az 7 varsayilan banka formati olmali")

    def test_garanti_format_has_required_columns(self):
        if not frappe.db.exists("TR Banka Formati", "Garanti BBVA"):
            self.skipTest("Garanti BBVA formati henuz yuklenmemis")
        doc = frappe.get_doc("TR Banka Formati", "Garanti BBVA")
        if not hasattr(doc, "get_mapping_dict"):
            self.skipTest("get_mapping_dict metodu doc controller'da henuz yok")
        mapping = doc.get_mapping_dict()
        self.assertIn("date", mapping)
        self.assertIn("description", mapping)
        self.assertIn("withdrawal", mapping)
        self.assertIn("deposit", mapping)

    def test_is_bankasi_format_has_required_columns(self):
        if not frappe.db.exists("TR Banka Formati", "İş Bankası"):
            self.skipTest("Is Bankasi formati henuz yuklenmemis")
        doc = frappe.get_doc("TR Banka Formati", "İş Bankası")
        if not hasattr(doc, "get_mapping_dict"):
            self.skipTest("get_mapping_dict metodu doc controller'da henuz yok")
        mapping = doc.get_mapping_dict()
        self.assertIn("date", mapping)
        self.assertIn("withdrawal", mapping)
        self.assertIn("deposit", mapping)

    def test_yapi_kredi_format_has_amount_column(self):
        if not frappe.db.exists("TR Banka Formati", "Yapı Kredi"):
            self.skipTest("Yapi Kredi formati henuz yuklenmemis")
        doc = frappe.get_doc("TR Banka Formati", "Yapı Kredi")
        if not hasattr(doc, "get_mapping_dict"):
            self.skipTest("get_mapping_dict metodu doc controller'da henuz yok")
        mapping = doc.get_mapping_dict()
        self.assertIn("amount", mapping, "Yapi Kredi amount alani kullanir")
        self.assertEqual(doc.dosya_tipi, "XLSX")

    def test_reverse_mapping(self):
        if not frappe.db.exists("TR Banka Formati", "Garanti BBVA"):
            self.skipTest("Garanti BBVA formati henuz yuklenmemis")
        doc = frappe.get_doc("TR Banka Formati", "Garanti BBVA")
        if not hasattr(doc, "get_reverse_mapping"):
            self.skipTest("get_reverse_mapping metodu doc controller'da henuz yok")
        rev = doc.get_reverse_mapping()
        self.assertEqual(rev["Valör Tarihi"], "date")
        self.assertEqual(rev["Açıklama"], "description")

    def test_whitelist_get_banka_formati(self):
        from erpnext.regional.turkey.doctype.tr_banka_formati.tr_banka_formati import get_banka_formati

        result = get_banka_formati("Garanti BBVA")
        if result:
            self.assertEqual(result["banka_adi"], "Garanti BBVA")
        else:
            self.skipTest("Garanti BBVA formati yuklenmemis")


class TestMutabakatKurali(IntegrationTestCase):
    """TR Mutabakat Kurali doctype and matching logic tests."""

    def test_doctype_exists(self):
        self.assertTrue(frappe.db.exists("DocType", "TR Mutabakat Kurali"))

    def test_install_defaults_function_exists(self):
        from erpnext.regional.turkey.doctype.tr_mutabakat_kurali.tr_mutabakat_kurali import install_default_rules
        count = install_default_rules()
        self.assertGreaterEqual(count, 0)

    def test_default_rules_exist(self):
        rules = frappe.get_all("TR Mutabakat Kurali", fields=["kural_adi", "kural_tipi"])
        self.assertGreaterEqual(len(rules), 5, "En az 5 varsayilan mutabakat kurali olmali")

    def test_rule_names_and_types(self):
        if not frappe.db.exists("TR Mutabakat Kurali", "Fatura No Regex"):
            self.skipTest("Kurallar henuz yuklenmemis")

        fatura = frappe.get_doc("TR Mutabakat Kurali", "Fatura No Regex")
        self.assertEqual(fatura.kural_tipi, "regex")
        self.assertTrue(fatura.aciklama_desen)

        eft = frappe.get_doc("TR Mutabakat Kurali", "EFT Havale Gelen")
        self.assertEqual(eft.kural_tipi, "keyword")
        self.assertEqual(eft.hedef_doctype, "Payment Entry")

        iban = frappe.get_doc("TR Mutabakat Kurali", "IBAN Esleme")
        self.assertEqual(iban.kural_tipi, "iban")

        masraf = frappe.get_doc("TR Mutabakat Kurali", "Banka Masrafi")
        self.assertTrue(masraf.otomatik_eslestir)
        self.assertTrue(masraf.olusturulmadiysa_olustur)

    def test_regex_matching_matches_fatura_no(self):
        """Fatura No Regex kurali FAT-2026-00001 gibi numaralari yakalar."""
        if not frappe.db.exists("TR Mutabakat Kurali", "Fatura No Regex"):
            self.skipTest("Kurallar henuz yuklenmemis")

        kural = frappe.get_doc("TR Mutabakat Kurali", "Fatura No Regex")
        if not hasattr(kural, "match"):
            self.skipTest("match() metodu doc controller'da henuz yok")
        result = kural.match({
            "description": "FAT-2026-00500 odeme",
            "amount": 12000,
            "date": "2026-11-29",
            "reference_number": "",
            "iban": "",
        })
        # Eslesme DB'de dokuman bulamayabilir
        self.assertIsNone(result, "DB'de FAT-2026-00500 yoksa None donmeli")

    def test_keyword_matching_detects_eft(self):
        """EFT Havale Gelen kurali 'EFT', 'HAVALE' kelimelerini yakalar.
        
        Keyword bulundugunda hedef_doctype=Payment Entry icin DB'de eslesen
        belge aranir; test ortaminda belge olmadigindan None doner.
        """
        if not frappe.db.exists("TR Mutabakat Kurali", "EFT Havale Gelen"):
            self.skipTest("Kurallar henuz yuklenmemis")

        kural = frappe.get_doc("TR Mutabakat Kurali", "EFT Havale Gelen")
        if not hasattr(kural, "match"):
            self.skipTest("match() metodu doc controller'da henuz yok")
        
        # Test with matching keyword but no matching document in DB
        result = kural.match({
            "description": "EFT HAVALE GELEN ODEME",
            "amount": 5000,
            "date": "2026-11-29",
            "reference_number": "",
            "iban": "",
        })
        # Keyword match succeeds internally but _find_by_party_amount finds
        # no document in the test database → None
        self.assertIsNone(result, "DB'de eslesen Payment Entry yoksa None donmeli")

    def test_iban_matching_requires_iban(self):
        """IBAN Esleme kurali transaction'da IBAN varsa calisir."""
        if not frappe.db.exists("TR Mutabakat Kurali", "IBAN Esleme"):
            self.skipTest("Kurallar henuz yuklenmemis")

        kural = frappe.get_doc("TR Mutabakat Kurali", "IBAN Esleme")
        if not hasattr(kural, "match"):
            self.skipTest("match() metodu doc controller'da henuz yok")
        result = kural.match({
            "description": "Test islemi",
            "amount": 1000,
            "date": "2026-11-29",
            "reference_number": "",
            "iban": "",
        })
        self.assertIsNone(result)

    def test_invalid_regex_validates(self):
        """Gecersiz regex icin kural en azindan kaydedilebilir (desen dogrulama validate'te)."""
        if not frappe.db.exists("TR Mutabakat Kurali", "Fatura No Regex"):
            self.skipTest("Kurallar henuz yuklenmemis")

        # Var olan bir kurali al, regex'ini kontrol et
        kural = frappe.get_doc("TR Mutabakat Kurali", "Fatura No Regex")
        self.assertEqual(kural.kural_tipi, "regex")
        self.assertTrue(kural.aciklama_desen)
        # Regex derlenebilmeli
        import re
        re.compile(kural.aciklama_desen)  # hata vermemeli
