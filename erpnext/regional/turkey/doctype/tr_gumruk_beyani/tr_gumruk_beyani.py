# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TR Gumruk Beyani Doctype - Gumruk ve dis ticaret evrak takibi."""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import flt


class TRGumrukBeyani(Document):
	"""Gumruk beyannamesi kaydi."""

	def validate(self):
		self._hesapla_toplam()

	def _hesapla_toplam(self):
		"""CIF maliyet ve genel toplam hesapla."""
		cif = (
			flt(self.mal_bedeli)
			+ flt(self.navlun)
			+ flt(self.sigorta)
			+ flt(self.ardiye)
			+ flt(self.diger_masraflar)
		)
		self.toplam_maliyet = flt(cif, 2)
		self.genel_toplam = flt(cif + flt(self.kdv_tutari), 2)
