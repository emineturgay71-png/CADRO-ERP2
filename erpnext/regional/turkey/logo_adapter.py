# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Logo API adapter placeholder for Turkish e-document compliance.

Logo (Logo Yazilim) is one of Turkey's largest ERP vendors. Their e-document
API typically uses SOAP/XML. This adapter provides the interface skeleton;
a concrete implementation requires Logo API documentation and credentials.

IMPORTANT: This adapter is a PLACEHOLDER. It will raise NotImplementedError
for all methods until a concrete Logo API integration is built.
"""

from __future__ import annotations

import logging
from typing import Any

from erpnext.regional.turkey.e_document_contract import (
    DocumentStatus,
    EInvoice,
    EDespatch,
)

logger = logging.getLogger(__name__)


class LogoEInvoiceAdapter(EInvoice):
    """Logo e-invoice adapter (placeholder).

    Logo uses SOAP/XML for e-invoice integration. This adapter will be
    implemented once Logo API documentation and sandbox credentials are
    available.

    Expected integration points:
    - Logo API endpoint (SOAP web service)
    - Authentication via API key or certificate
    - UBL-TR 1.0 XML submission
    - Status polling via SOAP calls
    """

    def __init__(self, api_key: str = "", base_url: str = "") -> None:
        self._api_key = api_key
        self._base_url = (base_url or "https://api.logo.com.tr").rstrip("/")
        logger.warning("Logo adapter is a placeholder — all methods raise NotImplementedError")

    def send(self, invoice_doc: dict[str, Any]) -> str:
        """Submit e-invoice via Logo SOAP API — NOT YET IMPLEMENTED."""
        raise NotImplementedError(
            "Logo e-invoice adapter is not yet implemented. "
            "Please select 'Parasut' or 'GIB' as the e-document provider in GIB EBelge Settings."
        )

    def cancel(self, correlation_id: str) -> str:
        raise NotImplementedError("Logo cancel not yet implemented")

    def status(self, correlation_id: str) -> DocumentStatus:
        raise NotImplementedError("Logo status not yet implemented")

    def download_pdf(self, correlation_id: str) -> bytes | None:
        raise NotImplementedError("Logo PDF download not yet implemented")

    def download_ubl(self, correlation_id: str) -> bytes | None:
        raise NotImplementedError("Logo UBL download not yet implemented")


class LogoEArsivAdapter(EInvoice):
    """Logo e-archive adapter (placeholder)."""

    def __init__(self, api_key: str = "", base_url: str = "") -> None:
        self._inner = LogoEInvoiceAdapter(api_key=api_key, base_url=base_url)

    def send(self, invoice_doc: dict[str, Any]) -> str:
        return self._inner.send(invoice_doc)

    def cancel(self, correlation_id: str) -> str:
        return self._inner.cancel(correlation_id)

    def status(self, correlation_id: str) -> DocumentStatus:
        return self._inner.status(correlation_id)

    def download_pdf(self, correlation_id: str) -> bytes | None:
        return self._inner.download_pdf(correlation_id)

    def download_ubl(self, correlation_id: str) -> bytes | None:
        return self._inner.download_ubl(correlation_id)


class LogoEIrsaliyeAdapter(EDespatch):
    """Logo e-irsaliye adapter (placeholder)."""

    def send(self, despatch_doc: dict[str, Any]) -> str:
        raise NotImplementedError("Logo e-irsaliye not yet implemented")

    def status(self, correlation_id: str) -> DocumentStatus:
        raise NotImplementedError("Logo e-irsaliye status not yet implemented")


class UyumsoftEInvoiceAdapter(EInvoice):
    """Uyumsoft e-invoice adapter (placeholder).

    Uyumsoft is another major Turkish e-document integrator. This adapter
    will be implemented once Uyumsoft API documentation is available.
    """

    def __init__(self, api_key: str = "", base_url: str = "") -> None:
        self._api_key = api_key
        self._base_url = (base_url or "https://api.uyumsoft.com.tr").rstrip("/")
        logger.warning("Uyumsoft adapter is a placeholder — all methods raise NotImplementedError")

    def send(self, invoice_doc: dict[str, Any]) -> str:
        raise NotImplementedError("Uyumsoft adapter not yet implemented")

    def cancel(self, correlation_id: str) -> str:
        raise NotImplementedError("Uyumsoft cancel not yet implemented")

    def status(self, correlation_id: str) -> DocumentStatus:
        raise NotImplementedError("Uyumsoft status not yet implemented")

    def download_pdf(self, correlation_id: str) -> bytes | None:
        raise NotImplementedError("Uyumsoft PDF not yet implemented")

    def download_ubl(self, correlation_id: str) -> bytes | None:
        raise NotImplementedError("Uyumsoft UBL not yet implemented")
