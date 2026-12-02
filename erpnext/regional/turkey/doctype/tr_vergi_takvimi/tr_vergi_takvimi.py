# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk Vergi Takvimi Doctype.

KDV, Muhtasar, BA/BS, Geçici Vergi, Kurumlar Vergisi gibi beyanname ve ödeme
son tarihlerini takip eder. Dashboard'da yaklaşan tarihler için uyarı gösterir.
"""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, add_months, add_years, getdate, nowdate, formatdate


class TRVergiTakvimi(Document):
	"""Vergi takvimi kaydı."""

	# begin: auto-generated types
	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		aciklama: DF.SmallText | None
		aktif: DF.Check
		beyan_son_tarih: DF.Date
		donem_baslangic: DF.Date | None
		donem_bitis: DF.Date | None
		hatirlatici_gun_once: DF.Int
		odeme_son_tarih: DF.Date | None
		tekrarlayan: DF.Check
		title: DF.Data
		vergi_turu: DF.Literal[
			"", "KDV Beyannamesi", "Muhtasar Beyanname", "BA Formu",
			"BS Formu", "Geçici Vergi", "Kurumlar Vergisi", "Damga Vergisi", "Diğer"
		]
	# end: auto-generated types

	def validate(self):
		"""Beyan tarihi geçmişse uyarı."""
		if getdate(self.beyan_son_tarih) < getdate(nowdate()) and self.aktif:
			frappe.msgprint(
				frappe._("{0} için beyan son tarihi geçmiş: {1}").format(
					self.title, formatdate(self.beyan_son_tarih)
				),
				alert=True,
				indicator="orange",
			)

	def on_update(self):
		"""Tekrarlayan kayıtlar için bir sonraki dönem kaydını oluştur."""
		if not self.tekrarlayan:
			return
		next_title = self._next_title()
		if not frappe.db.exists("TR Vergi Takvimi", next_title):
			self._create_next_entry(next_title)

	def _next_title(self):
		"""Sonraki yıl için başlık üret."""
		parts = self.title.rsplit(" ", 1)
		if len(parts) == 2 and parts[1].isdigit():
			return f"{parts[0]} {int(parts[1]) + 1}"
		return f"{self.title} (Gelecek Yıl)"

	def _create_next_entry(self, next_title):
		"""Bir sonraki yılın takvim kaydını oluştur."""
		next_entry = frappe.copy_doc(self)
		next_entry.title = next_title
		next_entry.beyan_son_tarih = add_years(self.beyan_son_tarih, 1)
		if self.odeme_son_tarih:
			next_entry.odeme_son_tarih = add_years(self.odeme_son_tarih, 1)
		if self.donem_baslangic:
			next_entry.donem_baslangic = add_years(self.donem_baslangic, 1)
		if self.donem_bitis:
			next_entry.donem_bitis = add_years(self.donem_bitis, 1)
		next_entry.insert(ignore_permissions=True)


def get_dashboard_data():
	"""Dashboard kartı için yaklaşan vergi tarihlerini döndür.

	Returns:
		list[dict]: Her biri {title, vergi_turu, beyan_son_tarih, kalan_gun, odeme_son_tarih}
	"""
	today = getdate(nowdate())
	entries = frappe.db.get_all(
		"TR Vergi Takvimi",
		filters={"aktif": 1, "beyan_son_tarih": [">=", today]},
		fields=["title", "vergi_turu", "beyan_son_tarih", "odeme_son_tarih", "hatirlatici_gun_once"],
		order_by="beyan_son_tarih ASC",
		limit=10,
	)

	result = []
	for e in entries:
		son_tarih = getdate(e.beyan_son_tarih)
		kalan_gun = (son_tarih - today).days
		once = e.hatirlatici_gun_once or 7
		if kalan_gun <= once:
			result.append({
				"title": e.title,
				"vergi_turu": e.vergi_turu,
				"beyan_son_tarih": formatdate(e.beyan_son_tarih, "dd.MM.yyyy"),
				"odeme_son_tarih": formatdate(e.odeme_son_tarih, "dd.MM.yyyy") if e.odeme_son_tarih else "",
				"kalan_gun": kalan_gun,
				"acil": kalan_gun <= 3,
			})

	return result


@frappe.whitelist()
def install_default_tax_calendar():
	"""Sisteme varsayılan Türk vergi takvimini yükle.

	Called from setup.py or manually via bench execute.
	"""
	defaults = [
		{
			"title": "KDV Beyannamesi 2026-01",
			"vergi_turu": "KDV Beyannamesi",
			"donem_baslangic": "2026-01-01",
			"donem_bitis": "2026-01-31",
			"beyan_son_tarih": "2026-02-28",
			"odeme_son_tarih": "2026-02-28",
			"hatirlatici_gun_once": 5,
		},
		{
			"title": "Muhtasar Beyanname 2026-01",
			"vergi_turu": "Muhtasar Beyanname",
			"donem_baslangic": "2026-01-01",
			"donem_bitis": "2026-01-31",
			"beyan_son_tarih": "2026-02-28",
			"odeme_son_tarih": "2026-02-28",
			"hatirlatici_gun_once": 5,
		},
		{
			"title": "BA BS Formu 2026-Q1",
			"vergi_turu": "BA Formu",
			"donem_baslangic": "2026-01-01",
			"donem_bitis": "2026-03-31",
			"beyan_son_tarih": "2026-04-30",
			"hatirlatici_gun_once": 7,
		},
		{
			"title": "Gecici Vergi 2026-Q1",
			"vergi_turu": "Geçici Vergi",
			"donem_baslangic": "2026-01-01",
			"donem_bitis": "2026-03-31",
			"beyan_son_tarih": "2026-05-17",
			"odeme_son_tarih": "2026-05-17",
			"hatirlatici_gun_once": 7,
		},
		{
			"title": "Kurumlar Vergisi 2025",
			"vergi_turu": "Kurumlar Vergisi",
			"donem_baslangic": "2025-01-01",
			"donem_bitis": "2025-12-31",
			"beyan_son_tarih": "2026-04-30",
			"odeme_son_tarih": "2026-04-30",
			"hatirlatici_gun_once": 14,
		},
	]

	for entry in defaults:
		if not frappe.db.exists("TR Vergi Takvimi", entry["title"]):
			frappe.get_doc({"doctype": "TR Vergi Takvimi", **entry}).insert(ignore_permissions=True)
			frappe.db.commit()

	return len(defaults)
