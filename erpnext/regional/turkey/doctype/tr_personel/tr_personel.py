# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TR Personel Doctype - Turk personel ozluk yonetimi."""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe import _


class TRPersonel(Document):
	"""Turk personel ozluk dosyasi."""

	def validate(self):
		self._validate_tc_kimlik()
		if self.isten_cikis_tarihi and self.isten_cikis_tarihi < str(self.ise_giris_tarihi):
			frappe.throw(_("İşten çıkış tarihi, işe giriş tarihinden önce olamaz."))

	def _validate_tc_kimlik(self):
		"""TC Kimlik No dogrulama (11 haneli, algoritmik kontrol)."""
		tc = str(self.tc_kimlik_no or "").strip()
		if not tc:
			return
		if len(tc) != 11 or not tc.isdigit() or tc[0] == "0":
			frappe.throw(_("TC Kimlik No 11 haneli olmalı ve 0 ile başlamamalıdır."))
		# Basit checksum (Algoritma)
		tek = sum(int(tc[i]) for i in range(0, 9, 2))
		cift = sum(int(tc[i]) for i in range(1, 8, 2))
		h10 = (tek * 7 - cift) % 10
		if h10 != int(tc[9]):
			frappe.throw(_("Geçersiz TC Kimlik No."))

	def on_trash(self):
		linked_bordro = frappe.db.count("TR Bordro", {"personel": self.name})
		if linked_bordro:
			frappe.throw(
				_("Bu personele ait {0} bordro kaydı var. Önce bordroları silin.").format(linked_bordro)
			)


@frappe.whitelist()
def get_personel_by_tc(tc_kimlik_no: str) -> dict | None:
	"""TC Kimlik No'ya gore personel bilgilerini dondur."""
	personel = frappe.db.get_value(
		"TR Personel",
		{"tc_kimlik_no": tc_kimlik_no},
		["name", "ad_soyad", "brut_ucret", "sgk_no", "calisma_durumu"],
		as_dict=True,
	)
	return personel
