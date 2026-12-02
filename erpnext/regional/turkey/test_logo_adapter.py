# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Unit tests for Logo adapter placeholders.

These tests verify the placeholder behavior — all methods raise
NotImplementedError as expected.
"""

from __future__ import annotations

import unittest

from erpnext.regional.turkey.logo_adapter import (
    LogoEInvoiceAdapter,
    LogoEArsivAdapter,
    LogoEIrsaliyeAdapter,
    UyumsoftEInvoiceAdapter,
)


class TestLogoEInvoiceAdapter(unittest.TestCase):

    def test_send_raises_not_implemented(self):
        adapter = LogoEInvoiceAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.send({"name": "TEST"})

    def test_cancel_raises_not_implemented(self):
        adapter = LogoEInvoiceAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.cancel("corr-001")

    def test_status_raises_not_implemented(self):
        adapter = LogoEInvoiceAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.status("corr-001")

    def test_download_pdf_raises_not_implemented(self):
        adapter = LogoEInvoiceAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.download_pdf("corr-001")

    def test_download_ubl_raises_not_implemented(self):
        adapter = LogoEInvoiceAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.download_ubl("corr-001")

    def test_init_stores_api_key_and_url(self):
        adapter = LogoEInvoiceAdapter(api_key="logo-key", base_url="https://test.logo.com.tr")
        self.assertEqual(adapter._api_key, "logo-key")
        self.assertEqual(adapter._base_url, "https://test.logo.com.tr")


class TestLogoEArsivAdapter(unittest.TestCase):

    def test_send_raises_not_implemented(self):
        adapter = LogoEArsivAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.send({"name": "TEST"})


class TestLogoEIrsaliyeAdapter(unittest.TestCase):

    def test_send_raises_not_implemented(self):
        adapter = LogoEIrsaliyeAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.send({"name": "TEST"})


class TestUyumsoftAdapter(unittest.TestCase):

    def test_send_raises_not_implemented(self):
        adapter = UyumsoftEInvoiceAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.send({"name": "TEST"})

    def test_init_defaults_url(self):
        adapter = UyumsoftEInvoiceAdapter()
        self.assertEqual(adapter._base_url, "https://api.uyumsoft.com.tr")
