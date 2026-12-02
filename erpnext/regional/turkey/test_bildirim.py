# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Smart notification system tests.

Tests TR Bildirim doctype, create_notification, check_* sweep
functions, get_unread_notifications, and mark_as_read.
"""

from __future__ import annotations

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import now_datetime


class TestBildirimDoctype(IntegrationTestCase):
    """TR Bildirim doctype verification."""

    def test_doctype_exists(self):
        self.assertTrue(frappe.db.exists("DocType", "TR Bildirim"))

    def test_all_bildirim_tipleri(self):
        meta = frappe.get_meta("TR Bildirim")
        opts = meta.get_field("bildirim_tipi").options or ""
        for tip in ("Vergi Son Tarih", "Vadesi Gecmis Alacak", "Stok Kritik Seviye",
                     "Onay Bekleyen Belge", "Banka Mutabakat", "Genel Uyari"):
            self.assertIn(tip, opts)

    def test_oncelik_options(self):
        meta = frappe.get_meta("TR Bildirim")
        opts = meta.get_field("oncelik").options or ""
        for level in ("Dusuk", "Orta", "Yuksek", "Acil"):
            self.assertIn(level, opts)


class TestCreateNotification(IntegrationTestCase):
    """create_notification() programmatic API tests."""

    def test_create_simple_notification(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import create_notification

        name = create_notification(
            bildirim_tipi="Genel Uyari",
            baslik="Test Bildirim",
            mesaj="Bu bir test bildirimidir.",
            oncelik="Orta",
        )
        self.assertIsNotNone(name)
        self.assertTrue(frappe.db.exists("TR Bildirim", name))

        doc = frappe.get_doc("TR Bildirim", name)
        self.assertEqual(doc.bildirim_tipi, "Genel Uyari")
        self.assertEqual(doc.baslik, "Test Bildirim")
        self.assertEqual(doc.oncelik, "Orta")
        self.assertEqual(doc.okundu_mu, 0)

        doc.delete()

    def test_create_high_priority_notification(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import create_notification

        name = create_notification(
            bildirim_tipi="Genel Uyari",
            baslik="Acil Uyarı Testi",
            mesaj="Bu bir acil uyaridir.",
            oncelik="Acil",
        )
        self.assertIsNotNone(name)

        doc = frappe.get_doc("TR Bildirim", name)
        self.assertEqual(doc.oncelik, "Acil")
        doc.delete()

    def test_create_vadesi_gecmis_notification(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import create_notification

        name = create_notification(
            bildirim_tipi="Vadesi Gecmis Alacak",
            baslik="Vade Uyarısı: Test",
            mesaj="5.000 TL vadesi geçmiş alacak.",
            oncelik="Yuksek",
        )
        self.assertIsNotNone(name)

        doc = frappe.get_doc("TR Bildirim", name)
        self.assertEqual(doc.bildirim_tipi, "Vadesi Gecmis Alacak")
        doc.delete()

    def test_create_multiple_notifications(self):
        """Birden fazla bildirim oluşturulabilir."""
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import create_notification

        names = []
        for i in range(3):
            name = create_notification(
                bildirim_tipi="Genel Uyari",
                baslik=f"Toplu Test {i}",
                mesaj=f"Bildirim {i}",
                oncelik="Dusuk",
            )
            self.assertIsNotNone(name)
            names.append(name)

        self.assertEqual(len(names), 3)
        self.assertEqual(len(set(names)), 3, "Tüm bildirimler farklı olmalı")

        for name in names:
            frappe.delete_doc("TR Bildirim", name)


class TestSweepFunctions(IntegrationTestCase):
    """check_overdue_receivables, check_critical_stock, check_tax_deadlines."""

    def test_check_overdue_receivables_runs(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import check_overdue_receivables
        count = check_overdue_receivables()
        self.assertGreaterEqual(count, 0)
        self.assertIsInstance(count, int)

    def test_check_critical_stock_runs(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import check_critical_stock
        count = check_critical_stock()
        self.assertGreaterEqual(count, 0)
        self.assertIsInstance(count, int)

    def test_check_tax_deadlines_runs(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import check_tax_deadlines
        count = check_tax_deadlines()
        self.assertGreaterEqual(count, 0)
        self.assertIsInstance(count, int)

    def test_sweep_all_three(self):
        """All three sweep functions run without errors."""
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import (
            check_overdue_receivables,
            check_critical_stock,
            check_tax_deadlines,
        )
        c1 = check_overdue_receivables()
        c2 = check_critical_stock()
        c3 = check_tax_deadlines()
        self.assertGreaterEqual(c1 + c2 + c3, 0)


class TestNotificationQuery(IntegrationTestCase):
    """get_unread_notifications and mark_as_read tests."""

    def setUp(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import create_notification
        self.notif_name = create_notification(
            bildirim_tipi="Genel Uyari",
            baslik="Okuma Testi",
            mesaj="Okundu olarak işaretlenecek.",
            oncelik="Orta",
        )

    def tearDown(self):
        if self.notif_name and frappe.db.exists("TR Bildirim", self.notif_name):
            frappe.delete_doc("TR Bildirim", self.notif_name)

    def test_get_unread_notifications(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import get_unread_notifications

        result = get_unread_notifications()
        self.assertIsInstance(result, dict)
        self.assertIn("count", result)
        self.assertIn("items", result)
        self.assertGreaterEqual(result["count"], 1)
        # Our test notification should be in the list
        found = any(n.get("name") == self.notif_name for n in result["items"])
        self.assertTrue(found, f"Notification {self.notif_name} not in unread list")

    def test_mark_as_read(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import mark_as_read

        mark_as_read(self.notif_name)
        doc = frappe.get_doc("TR Bildirim", self.notif_name)
        self.assertEqual(doc.okundu_mu, 1)
        self.assertIsNotNone(doc.okunma_tarihi)

    def test_after_mark_read_not_in_unread(self):
        from erpnext.regional.turkey.doctype.tr_bildirim.tr_bildirim import (
            mark_as_read,
            get_unread_notifications,
        )

        mark_as_read(self.notif_name)
        result = get_unread_notifications()
        found = any(n.get("name") == self.notif_name for n in result["items"])
        self.assertFalse(found, "Read notification should not be in unread list")
