# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TR Bildirim Doctype - Akilli bildirim sistemi.

Otomatik bildirim tipleri:
- Vergi son tarih (vergi takviminden)
- Vadesi gecmis alacaklar (Sales Invoice'den)
- Stok kritik seviye (Bin'den)
- Onay bekleyen belgeler
- Banka mutabakat hatirlaticisi
"""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import flt, getdate, now_datetime, add_days, today


class TRBildirim(Document):
	"""Akilli bildirim."""

	def before_insert(self):
		if not self.olusturma_tarihi:
			self.olusturma_tarihi = now_datetime()


@frappe.whitelist()
def create_notification(
	bildirim_tipi: str,
	baslik: str,
	mesaj: str,
	oncelik: str = "Orta",
	belge_turu: str | None = None,
	belge_adi: str | None = None,
	alici: str | None = None,
):
	"""Programatik bildirim olustur."""
	try:
		doc = frappe.get_doc({
			"doctype": "TR Bildirim",
			"bildirim_tipi": bildirim_tipi,
			"baslik": baslik,
			"mesaj": mesaj,
			"oncelik": oncelik,
			"belge_turu": belge_turu,
			"belge_adi": belge_adi,
			"alici": alici or frappe.session.user,
			"olusturma_tarihi": now_datetime(),
		})
		doc.insert(ignore_permissions=True)
		frappe.db.commit()
		return doc.name
	except Exception as e:
		frappe.log_error(f"Bildirim olusturulamadi: {e}", "TR Bildirim")
		return None


@frappe.whitelist()
def check_overdue_receivables() -> int:
	"""Vadesi gecmis alacaklari kontrol et ve bildirim olustur.

	Returns:
		Olusturulan bildirim sayisi
	"""
	today_date = today()
	invoices = frappe.db.get_all(
		"Sales Invoice",
		filters={
			"docstatus": 1,
			"outstanding_amount": [">", 0],
			"due_date": ["<", add_days(today_date, -1)],
		},
		fields=["name", "customer_name", "outstanding_amount", "due_date", "company"],
		limit=100,
	)

	count = 0
	for inv in invoices:
		# Ayni fatura icin zaten bildirim var mi?
		existing = frappe.db.exists(
			"TR Bildirim",
			{"belge_turu": "Sales Invoice", "belge_adi": inv.name, "bildirim_tipi": "Vadesi Gecmis Alacak"},
		)
		if not existing:
			mesaj = _("{0} - {1} TL vadesi geçmiş alacak. Vade: {2}").format(
				inv.customer_name,
				"{:,.2f}".format(inv.outstanding_amount),
				str(inv.due_date),
			)
			create_notification(
				"Vadesi Gecmis Alacak",
				_("Vadesi Geçmiş Alacak: {0}").format(inv.customer_name),
				mesaj,
				oncelik="Yuksek" if flt(inv.outstanding_amount) > 10000 else "Orta",
				belge_turu="Sales Invoice",
				belge_adi=inv.name,
			)
			count += 1

	return count


@frappe.whitelist()
def check_critical_stock() -> int:
	"""Kritik stok seviyesi kontrolu."""
	items = frappe.db.sql(
		"""
		SELECT b.item_code, i.item_name, b.warehouse, b.actual_qty,
			   i.safety_stock, i.stock_uom
		FROM `tabBin` b
		JOIN `tabItem` i ON i.name = b.item_code
		WHERE b.actual_qty <= i.safety_stock
			AND i.safety_stock > 0
			AND i.disabled = 0
		LIMIT 50
		""",
		as_dict=True,
	)

	count = 0
	for item in items:
		# Son 7 gunde ayni bildirim var mi?
		existing = frappe.db.exists(
			"TR Bildirim",
			{
				"belge_turu": "Item",
				"belge_adi": item.item_code,
				"bildirim_tipi": "Stok Kritik Seviye",
				"olusturma_tarihi": [">=", str(add_days(today(), -7))],
			},
		)
		if not existing:
			mesaj = _("{0}: {1} adet kaldı (min: {2} {3}) - {4}").format(
				item.item_name, item.actual_qty, item.safety_stock, item.stock_uom, item.warehouse
			)
			create_notification(
				"Stok Kritik Seviye",
				_("Kritik Stok: {0}").format(item.item_name),
				mesaj,
				oncelik="Acil",
				belge_turu="Item",
				belge_adi=item.item_code,
			)
			count += 1

	return count


@frappe.whitelist()
def check_tax_deadlines() -> int:
	"""Yaklasan vergi tarihlerini kontrol et."""
	from erpnext.regional.turkey.doctype.tr_vergi_takvimi.tr_vergi_takvimi import get_dashboard_data

	data = get_dashboard_data()
	count = 0

	for entry in data:
		title = entry["title"]
		existing = frappe.db.exists(
			"TR Bildirim",
			{
				"baslik": _("Vergi Son Tarih: {0}").format(title),
				"olusturma_tarihi": [">=", str(add_days(today(), -1))],
			},
		)
		if not existing:
			mesaj = _("{0} için son {1} gün. Beyan tarihi: {2}").format(
				entry["vergi_turu"], entry["kalan_gun"], entry["beyan_son_tarih"]
			)
			create_notification(
				"Vergi Son Tarih",
				_("Vergi Son Tarih: {0}").format(title),
				mesaj,
				oncelik="Acil" if entry.get("acil") else "Yuksek",
			)
			count += 1

	return count


@frappe.whitelist()
def get_unread_notifications(user: str | None = None) -> dict:
	"""Kullanicinin okunmamis bildirimlerini dondur.

	Returns:
		{"count": ..., "items": [...]}
	"""
	filters = {"okundu_mu": 0}
	if user:
		filters["alici"] = user

	items = frappe.db.get_all(
		"TR Bildirim",
		filters=filters,
		fields=["name", "bildirim_tipi", "baslik", "mesaj", "oncelik",
				"belge_turu", "belge_adi", "olusturma_tarihi"],
		order_by="olusturma_tarihi DESC",
		limit=20,
	)

	return {
		"count": len(items),
		"items": items,
	}


@frappe.whitelist()
def mark_as_read(name: str) -> None:
	"""Bildirimi okundu olarak isaretle."""
	frappe.db.set_value("TR Bildirim", name, "okundu_mu", 1)
	frappe.db.set_value("TR Bildirim", name, "okunma_tarihi", now_datetime())
