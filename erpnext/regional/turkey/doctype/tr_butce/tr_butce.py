# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TR Butce Doctype - Yillik butce planlama ve gerceklesen karsilastirma."""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import flt, getdate


class TRButce(Document):
	"""Turk butce yonetimi."""

	def validate(self):
		self._hesapla_yillik_toplam()

	def _hesapla_yillik_toplam(self):
		"""Her kalem icin yillik butce ve genel toplami hesapla."""
		total_budget = 0
		for item in self.butce_kalemleri:
			item.yillik_butce = flt(
				flt(item.ay1) + flt(item.ay2) + flt(item.ay3) +
				flt(item.ay4) + flt(item.ay5) + flt(item.ay6) +
				flt(item.ay7) + flt(item.ay8) + flt(item.ay9) +
				flt(item.ay10) + flt(item.ay11) + flt(item.ay12), 2
			)
			total_budget += flt(item.yillik_butce)

		self.toplam_butce = flt(total_budget, 2)
		self.sapma = flt(self.toplam_butce - flt(self.toplam_gerceklesen), 2)
		if self.toplam_butce:
			self.sapma_yuzde = flt((self.sapma / self.toplam_butce) * 100, 2)


@frappe.whitelist()
def get_butce_vs_gerceklesen(yil: int) -> dict:
	"""Yillik butce vs gerceklesen karsilastirmasi.

	Returns:
		{"butceler": [...], "toplam_butce": ..., "toplam_gerceklesen": ...}
	"""
	butceler = frappe.db.get_all(
		"TR Butce",
		filters={"yil": yil, "docstatus": ["<", 2]},
		fields=["name", "butce_adi", "butce_tipi", "toplam_butce", "toplam_gerceklesen", "sapma", "sapma_yuzde"],
		order_by="toplam_butce DESC",
	)

	total_b = sum(flt(b.toplam_butce) for b in butceler)
	total_g = sum(flt(b.toplam_gerceklesen) for b in butceler)

	return {
		"butceler": [
			{
				"adi": b.butce_adi,
				"tip": b.butce_tipi,
				"butce": flt(b.toplam_butce, 2),
				"gerceklesen": flt(b.toplam_gerceklesen, 2),
				"sapma": flt(b.sapma, 2),
				"sapma_yuzde": flt(b.sapma_yuzde, 2),
			}
			for b in butceler
		],
		"toplam_butce": flt(total_b, 2),
		"toplam_gerceklesen": flt(total_g, 2),
	}
