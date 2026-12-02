# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TR Denetim Iz Kaydi Doctype - Bagimsiz denetim audit trail.

KGK (Kamu Gozetimi Kurumu) ve VUK uyumlu degisiklik takibi.
Otomatik olarak belge uzerinde yapilan tum degisiklikleri kaydeder.
"""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import now_datetime, flt


class TRDenetimIzKaydi(Document):
	"""Denetim iz kaydi."""

	def before_insert(self):
		if not self.islem_tarihi:
			self.islem_tarihi = now_datetime()


@frappe.whitelist()
def log_audit_event(
	belge_turu: str,
	belge_adi: str,
	islem_tipi: str,
	kullanici: str | None = None,
	alan_adi: str | None = None,
	eski_deger: str | None = None,
	yeni_deger: str | None = None,
	aciklama: str | None = None,
):
	"""Harici sistemlerden denetim kaydi olusturmak icin yardimci fonksiyon.

	Args:
		belge_turu: DocType adi (orn: 'Sales Invoice')
		belge_adi: Belge adi
		islem_tipi: Olusturma/Guncelleme/Silme/Onaylama/Iptal
		kullanici: Kullanici (varsayilan: mevcut kullanici)
		alan_adi: Degisen alan
		eski_deger: Eski deger
		yeni_deger: Yeni deger
		aciklama: Aciklama
	"""
	try:
		from frappe.utils import get_url

		doc = frappe.get_doc({
			"doctype": "TR Denetim Iz Kaydi",
			"islem_tarihi": now_datetime(),
			"islem_tipi": islem_tipi,
			"kullanici": kullanici or frappe.session.user,
			"belge_turu": belge_turu,
			"belge_adi": belge_adi,
			"alan_adi": alan_adi,
			"eski_deger": eski_deger,
			"yeni_deger": yeni_deger,
			"aciklama": aciklama,
			"ip_adresi": frappe.local.request_ip if hasattr(frappe.local, "request_ip") else "",
		})
		doc.insert(ignore_permissions=True)
		frappe.db.commit()
	except Exception as e:
		frappe.log_error(f"Audit log failed: {e}", "TR Denetim Iz Kaydi")


@frappe.whitelist()
def get_audit_trail(belge_turu: str, belge_adi: str) -> list[dict]:
	"""Belirli bir belge icin tum denetim gecmisi."""
	return frappe.db.get_all(
		"TR Denetim Iz Kaydi",
		filters={"belge_turu": belge_turu, "belge_adi": belge_adi},
		fields=["islem_tarihi", "islem_tipi", "kullanici", "alan_adi",
				"eski_deger", "yeni_deger", "aciklama", "ip_adresi"],
		order_by="islem_tarihi DESC",
		limit=100,
	)


@frappe.whitelist()
def get_suspicious_activities() -> list[dict]:
	"""Supheli aktiviteleri listele (silme islemleri, yetkisiz erisim)."""
	return frappe.db.get_all(
		"TR Denetim Iz Kaydi",
		filters={
			"islem_tipi": ["in", ["Silme", "Iptal"]],
			"onay_durumu": ["in", ["Kayitli", "Supheli"]],
		},
		fields=["islem_tarihi", "islem_tipi", "kullanici", "belge_turu",
				"belge_adi", "aciklama"],
		order_by="islem_tarihi DESC",
		limit=50,
	)
