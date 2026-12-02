# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Unit tests for Parasut e-invoice adapter.

These tests mock HTTP calls — no real Parasut API calls are made.
"""

from __future__ import annotations

import json
import unittest
from unittest.mock import MagicMock, patch, mock_open

from erpnext.regional.turkey.e_document_contract import DocumentStatus
from erpnext.regional.turkey.parasut_adapter import (
    ParasutEInvoiceAdapter,
    ParasutEArsivAdapter,
    ParasutEIrsaliyeAdapter,
    _map_parasut_status,
)

# Sample invoice data matching what send_einvoice() in e_document_contract.py produces
SAMPLE_INVOICE = {
    "name": "FAT-2026-00042",
    "posting_date": "2026-11-29",
    "currency": "TRY",
    "company": "CADRO Teknoloji A.S.",
    "customer": "MUSTERI-001",
    "customer_name": "Ornek Musteri A.S.",
    "net_total": 10000.0,
    "grand_total": 12000.0,
    "total_taxes_and_charges": 2000.0,
    "company_tax_id": "1234567890",
    "customer_tax_id": "9876543210",
    "is_return": False,
    "items": [
        {"item_name": "Test Urun 1", "qty": 10, "rate": 1000, "amount": 10000},
    ],
    "taxes": [
        {"tax_rate": 20.0, "tax_amount": 2000},
    ],
}


class TestParasutStatusMapping(unittest.TestCase):
    """Status string mapping tests — no HTTP calls."""

    def test_known_statuses_map_correctly(self):
        self.assertEqual(_map_parasut_status("draft"), DocumentStatus.QUEUED)
        self.assertEqual(_map_parasut_status("sent"), DocumentStatus.PROCESSING)
        self.assertEqual(_map_parasut_status("accepted"), DocumentStatus.ACCEPTED)
        self.assertEqual(_map_parasut_status("rejected"), DocumentStatus.REJECTED)
        self.assertEqual(_map_parasut_status("cancelled"), DocumentStatus.CANCELLED)
        self.assertEqual(_map_parasut_status("error"), DocumentStatus.FAILED)

    def test_unknown_status_defaults_to_processing(self):
        self.assertEqual(_map_parasut_status("bilinmeyen_durum"), DocumentStatus.PROCESSING)

    def test_empty_status_defaults_to_processing(self):
        self.assertEqual(_map_parasut_status(""), DocumentStatus.PROCESSING)

    def test_alternate_spellings(self):
        self.assertEqual(_map_parasut_status("canceled"), DocumentStatus.CANCELLED)
        self.assertEqual(_map_parasut_status("approved"), DocumentStatus.ACCEPTED)
        self.assertEqual(_map_parasut_status("denied"), DocumentStatus.REJECTED)
        self.assertEqual(_map_parasut_status("failed"), DocumentStatus.FAILED)
        self.assertEqual(_map_parasut_status("waiting"), DocumentStatus.QUEUED)
        self.assertEqual(_map_parasut_status("processing"), DocumentStatus.PROCESSING)


class TestParasutAdapterInit(unittest.TestCase):
    """Adapter initialization tests."""

    def test_init_with_key_and_url(self):
        adapter = ParasutEInvoiceAdapter(
            api_key="test-key-123",
            base_url="https://api.parasut.com/v4",
        )
        self.assertEqual(adapter._api_key, "test-key-123")
        self.assertEqual(adapter._base_url, "https://api.parasut.com/v4")

    def test_init_defaults_to_sandbox(self):
        adapter = ParasutEInvoiceAdapter()
        self.assertEqual(adapter._base_url, "https://api.parasut.com/v4")

    def test_init_strips_trailing_slash(self):
        adapter = ParasutEInvoiceAdapter(base_url="https://api.parasut.com/v4/")
        self.assertEqual(adapter._base_url, "https://api.parasut.com/v4")


class TestParasutBuildPayload(unittest.TestCase):
    """Payload construction tests — no HTTP calls."""

    def test_build_invoice_payload_structure(self):
        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        payload = adapter._build_einvoice_payload(SAMPLE_INVOICE)

        self.assertIn("data", payload)
        self.assertEqual(payload["data"]["type"], "e_invoices")

        attrs = payload["data"]["attributes"]
        self.assertEqual(attrs["invoice_number"], "FAT-2026-00042")
        self.assertEqual(attrs["customer_name"], "Ornek Musteri A.S.")
        self.assertEqual(attrs["total"], 12000.0)
        self.assertEqual(attrs["currency"], "TRY")
        self.assertEqual(attrs["invoice_type"], "SATIS")

        self.assertEqual(len(attrs["items"]), 1)
        self.assertEqual(attrs["items"][0]["item_code"], "Test Urun 1")
        self.assertEqual(attrs["items"][0]["quantity"], 10)
        self.assertEqual(attrs["items"][0]["unit_price"], 1000)

    def test_build_return_invoice_has_iade_type(self):
        return_invoice = {**SAMPLE_INVOICE, "is_return": True}
        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        payload = adapter._build_einvoice_payload(return_invoice)
        self.assertEqual(payload["data"]["attributes"]["invoice_type"], "IADE")

    def test_build_payload_handles_empty_items(self):
        empty = {**SAMPLE_INVOICE, "items": [], "taxes": []}
        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        payload = adapter._build_einvoice_payload(empty)
        self.assertEqual(payload["data"]["attributes"]["items"], [])


class TestParasutSend(unittest.TestCase):
    """Send method tests with mocked HTTP."""

    @patch("urllib.request.urlopen")
    @patch("urllib.request.Request")
    def test_send_returns_correlation_id(self, mock_request, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "data": {"id": "einv-12345", "type": "e_invoices"}
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        cid = adapter.send(SAMPLE_INVOICE)

        self.assertTrue(cid.startswith("PARASUT-"))
        self.assertEqual(len(cid), 20)  # "PARASUT-" + 12 hex chars

    @patch("urllib.request.urlopen")
    def test_send_handles_missing_data_id(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"meta": {"status": "ok"}}).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        cid = adapter.send(SAMPLE_INVOICE)

        self.assertTrue(cid.startswith("PARASUT-"))

    @patch("urllib.request.urlopen")
    def test_send_retries_on_timeout(self, mock_urlopen):
        import socket
        call_count = [0]

        def side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] < 3:
                raise socket.timeout("timed out")
            mock_resp = MagicMock()
            mock_resp.read.return_value = json.dumps({"data": {"id": "late-id"}}).encode()
            return mock_resp

        mock_urlopen.return_value.__enter__.side_effect = side_effect

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        cid = adapter.send(SAMPLE_INVOICE)

        self.assertTrue(cid.startswith("PARASUT-"))


class TestParasutStatus(unittest.TestCase):
    """Status polling tests with mocked HTTP."""

    @patch("urllib.request.urlopen")
    def test_status_maps_accepted(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "data": {"attributes": {"status": "accepted"}}
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        status = adapter.status("PARASUT-corr-001")
        self.assertEqual(status, DocumentStatus.ACCEPTED)

    @patch("urllib.request.urlopen")
    def test_status_returns_failed_on_http_error(self, mock_urlopen):
        import urllib.error
        mock_urlopen.return_value.__enter__.side_effect = urllib.error.HTTPError(
            url="", code=500, msg="Error", hdrs=None, fp=None
        )

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        status = adapter.status("PARASUT-corr-001")
        self.assertEqual(status, DocumentStatus.FAILED)

    @patch("urllib.request.urlopen")
    def test_status_maps_queued(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "data": {"attributes": {"status": "draft"}}
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        status = adapter.status("PARASUT-corr-002")
        self.assertEqual(status, DocumentStatus.QUEUED)


class TestParasutCancel(unittest.TestCase):
    """Cancel method tests with mocked HTTP."""

    @patch("urllib.request.urlopen")
    def test_cancel_returns_new_id(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"data": {"id": "cancel-123"}}).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        cancel_id = adapter.cancel("PARASUT-corr-001")
        self.assertTrue(cancel_id.startswith("CANCEL-"))


class TestParasutDownload(unittest.TestCase):
    """Download methods tests with mocked HTTP."""

    @patch("urllib.request.urlopen")
    def test_download_pdf_returns_bytes(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = b"%PDF-1.4 test pdf content"
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        pdf = adapter.download_pdf("PARASUT-corr-001")
        self.assertIsInstance(pdf, bytes)
        self.assertTrue(pdf.startswith(b"%PDF"))

    @patch("urllib.request.urlopen")
    def test_download_pdf_returns_none_on_404(self, mock_urlopen):
        import urllib.error
        mock_urlopen.return_value.__enter__.side_effect = urllib.error.HTTPError(
            url="", code=404, msg="Not Found", hdrs=None, fp=None
        )

        adapter = ParasutEInvoiceAdapter(api_key="test-key")
        pdf = adapter.download_pdf("PARASUT-corr-001")
        self.assertIsNone(pdf)


class TestParasutEArsivAdapter(unittest.TestCase):
    """E-arsiv adapter tests."""

    @patch("urllib.request.urlopen")
    def test_earsiv_send_delegates_to_einvoice(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"data": {"id": "einv-999"}}).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = ParasutEArsivAdapter(api_key="test-key")
        cid = adapter.send(SAMPLE_INVOICE)
        self.assertTrue(cid.startswith("PARASUT-"))


class TestParasutEIrsaliyeAdapter(unittest.TestCase):
    """E-irsaliye adapter tests."""

    @patch("urllib.request.urlopen")
    def test_despatch_send_returns_correlation_id(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"data": {"id": "desp-001"}}).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = ParasutEIrsaliyeAdapter(api_key="test-key")
        cid = adapter.send({
            "name": "IRS-2026-00001",
            "posting_date": "2026-11-29",
            "company": "Test Sirket",
            "customer_name": "Test Musteri",
            "customer_tax_id": "1111111111",
            "items": [{"item_name": "Urun A", "qty": 5}],
        })
        self.assertTrue(cid.startswith("DESPATCH-"))
