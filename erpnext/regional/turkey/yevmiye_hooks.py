# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk yevmiye numarası entegrasyon kancaları.

Journal Entry submit/cancel olaylarına bağlanarak:
- on_submit: otomatik yevmiye numarası atar
- on_cancel: numara atlanmaz (Türk mevzuatı gereği), sadece referans temizlenir
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import now_datetime


def set_yevmiye_number(doc, method=None):
	"""Journal Entry on_submit kancası: yevmiye numarası ata.

	Sadece manuel kayıtlar ve açılış fişleri için numara atanır.
	Sistem tarafından üretilen fişlere (exchange gain/loss vs.) numara atanmaz.
	"""
	if doc.get("yevmiye_numarasi"):
		return  # Zaten atanmış

	# Sadece manuel JE'ler ve açılış fişleri
	if doc.is_system_generated:
		return

	if doc.voucher_type not in ("Journal Entry", "Opening Entry", ""):
		return

	from erpnext.regional.turkey.doctype.tr_yevmiye_numarasi.tr_yevmiye_numarasi import (
		get_next_yevmiye_number,
		format_yevmiye_number,
	)

	number = get_next_yevmiye_number(doc.company, str(doc.posting_date))
	formatted = format_yevmiye_number(doc.company, number, str(doc.posting_date))

	doc.db_set("yevmiye_numarasi", formatted)
	doc.db_set("yevmiye_sira_no", number)

	frappe.msgprint(
		_("Yevmiye numarası atandı: {0}").format(formatted),
		alert=True,
		indicator="green",
	)


def clear_yevmiye_number(doc, method=None):
	"""Journal Entry on_cancel kancası: numara referansını temizle ama sayacı GERİ ALMA.

	Türk VUK ve TTK gereği yevmiye numarası atlanamaz, geri alınamaz.
	İptal edilen fişin numarası boş kalır, bir daha kullanılmaz.
	"""
	if doc.yevmiye_numarasi:
		doc.db_set("yevmiye_numarasi", None)
		doc.db_set("yevmiye_sira_no", 0)
