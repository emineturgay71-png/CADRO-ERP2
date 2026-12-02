# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Child table for TR Banka Formati — stores column mappings."""

from __future__ import annotations

from frappe.model.document import Document


class TRBankaFormatiKolon(Document):
	"""Child table row mapping a standard field to a bank file column name."""
	dosya_kolon_adi: str
	standart_alan: str
	pass
