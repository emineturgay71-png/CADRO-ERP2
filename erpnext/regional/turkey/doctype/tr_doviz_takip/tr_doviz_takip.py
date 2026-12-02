# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TR Doviz Takip Doctype - Dovizli islem takibi.

Doviz alim/satim, kur farki faturasi, doviz pozisyon raporu.
TCMB efektif kur referansi ile calisir (manuel giris).
"""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import flt, getdate, formatdate


class TRDovizTakip(Document):
	"""Dovizli islem kaydi."""

	def validate(self):
		self._hesapla_tl_karsiligi()
		self._kontrol_kur()

	def _hesapla_tl_karsiligi(self):
		"""Doviz tutari * kur = TL karsiligi."""
		self.tl_karsiligi = flt(self.doviz_tutari) * flt(self.doviz_kuru)

	def _kontrol_kur(self):
		"""Kur sifir veya negatif olamaz."""
		if flt(self.doviz_kuru) <= 0:
			frappe.throw(_("Döviz kuru 0'dan büyük olmalıdır."))
		if flt(self.doviz_tutari) <= 0:
			frappe.throw(_("Döviz tutarı 0'dan büyük olmalıdır."))


@frappe.whitelist()
def get_doviz_pozisyonu(doviz_cinsi: str | None = None) -> dict:
	"""Doviz pozisyon raporu.

	Returns:
		{
			"doviz_bazinda": [{"cins": "USD", "alim": ..., "satim": ..., "net": ...}],
			"toplam_tl_karsilik": ...
		}
	"""
	filters = "WHERE docstatus < 2"
	params = []

	if doviz_cinsi:
		filters += " AND doviz_cinsi = %s"
		params.append(doviz_cinsi)

	data = frappe.db.sql(
		f"""
		SELECT
			doviz_cinsi,
			SUM(CASE WHEN islem_turu IN ('Doviz Alim', 'Dovizli Tahsilat') THEN doviz_tutari ELSE 0 END) as alim,
			SUM(CASE WHEN islem_turu IN ('Doviz Satim', 'Dovizli Odeme') THEN doviz_tutari ELSE 0 END) as satim,
			SUM(tl_karsiligi) as tl_toplam
		FROM `tabTR Doviz Takip`
		{filters}
		GROUP BY doviz_cinsi
		ORDER BY tl_toplam DESC
		""",
		params,
		as_dict=True,
	)

	result = []
	for d in data:
		net = flt(d.alim) - flt(d.satim)
		result.append({
			"doviz_cinsi": d.doviz_cinsi,
			"alim": flt(d.alim, 2),
			"satim": flt(d.satim, 2),
			"net_pozisyon": flt(net, 2),
			"tl_karsilik": flt(d.tl_toplam, 2),
		})

	return {
		"doviz_bazinda": result,
		"toplam_tl_karsilik": sum(d["tl_karsilik"] for d in result),
	}
