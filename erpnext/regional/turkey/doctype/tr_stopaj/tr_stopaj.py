# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TR Stopaj Doctype - Turk vergi kesintisi (stopaj) takibi.

GVK 94. madde kapsaminda stopaj kesintileri:
- Kira stopaji %20
- Serbest meslek stopaji %20
- Gider pusulasi stopaji % (degisken)
- Temettu stopaji %15
- Faiz stopaji %10
- Telif stopaji %20

Otomatik stopaj hesaplama ve muhtasar donemi takibi.
"""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import flt, getdate, formatdate


# Varsayilan stopaj oranlari (GVK 94)
DEFAULT_ORANLAR = {
	"Kira Stopajı": 20,
	"Serbest Meslek Stopajı": 20,
	"Gider Pusulası Stopajı": 10,
	"Temettü Stopajı": 15,
	"Faiz Stopajı": 10,
	"Telif Stopajı": 20,
	"Diğer": 10,
}


class TRStopaj(Document):
	"""Turk stopaj kaydi."""

	def validate(self):
		self._hesapla_stopaj()
		if not self.muhtasar_donemi:
			self._set_muhtasar_donemi()

	def _hesapla_stopaj(self):
		"""Brut uzerinden stopaj hesapla."""
		brut = flt(self.odeme_tutari)
		oran = flt(self.stopaj_orani) / 100.0
		self.stopaj_tutari = flt(brut * oran, 2)
		self.net_odeme = flt(brut - self.stopaj_tutari, 2)

	def _set_muhtasar_donemi(self):
		"""Muhtasar donemi: YYYY/AA formatinda."""
		if self.stopaj_tarihi:
			d = getdate(self.stopaj_tarihi)
			self.muhtasar_donemi = f"{d.year}/{d.month:02d}"
			self.donem = f"{d.year}-{d.month:02d}-01"

	def before_insert(self):
		if self.stopaj_turu in DEFAULT_ORANLAR and not self.stopaj_orani:
			self.stopaj_orani = DEFAULT_ORANLAR[self.stopaj_turu]


@frappe.whitelist()
def get_muhtasar_ozeti(donem: str) -> dict:
	"""Belirli bir muhtasar donemi icin stopaj ozeti.

	Args:
		donem: "2026/01" formatinda muhtasar donemi

	Returns:
		Stopaj turune gore toplamlar
	"""
	data = frappe.db.sql(
		"""
		SELECT stopaj_turu, COUNT(*) as adet, SUM(stopaj_tutari) as toplam
		FROM `tabTR Stopaj`
		WHERE muhtasar_donemi = %s AND durum != 'İptal' AND docstatus < 2
		GROUP BY stopaj_turu
		ORDER BY toplam DESC
		""",
		donem,
		as_dict=True,
	)

	genel_toplam = sum(d.toplam for d in data)

	return {
		"donem": donem,
		"kalemler": [
			{"stopaj_turu": d.stopaj_turu, "adet": d.adet, "toplam": flt(d.toplam, 2)}
			for d in data
		],
		"genel_toplam": flt(genel_toplam, 2),
	}
