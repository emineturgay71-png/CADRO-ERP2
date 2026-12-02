# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk Yevmiye Defteri Raporu (TDHP Uyumlu).

VUK ve TTK'ya uygun format:
- Yevmiye numarası sıralı
- Tarih, hesap kodu, hesap adı, açıklama, borç, alacak
- Her fiş sonunda toplam
- Sayfa başı mali yıl ve şirket bilgisi
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, fmt_money


def execute(filters=None):
	"""Ana rapor giriş noktası."""
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	"""TDHP Yevmiye Defteri sütunları."""
	return [
		{
			"fieldname": "yevmiye_no",
			"fieldtype": "Data",
			"label": _("Yevmiye No"),
			"width": 120,
		},
		{
			"fieldname": "tarih",
			"fieldtype": "Date",
			"label": _("Tarih"),
			"width": 90,
		},
		{
			"fieldname": "hesap_kodu",
			"fieldtype": "Data",
			"label": _("Hesap Kodu"),
			"width": 100,
		},
		{
			"fieldname": "hesap_adi",
			"fieldtype": "Data",
			"label": _("Hesap Adı"),
			"width": 200,
		},
		{
			"fieldname": "aciklama",
			"fieldtype": "Data",
			"label": _("Açıklama"),
			"width": 250,
		},
		{
			"fieldname": "borc",
			"fieldtype": "Currency",
			"label": _("Borç"),
			"options": "currency",
			"width": 130,
		},
		{
			"fieldname": "alacak",
			"fieldtype": "Currency",
			"label": _("Alacak"),
			"options": "currency",
			"width": 130,
		},
	]


def get_data(filters):
	"""Yevmiye defteri verilerini GL Entry'den topla."""
	conditions = get_conditions(filters)
	data = []

	journal_entries = frappe.db.sql(
		f"""
		SELECT
			je.name AS voucher_no,
			je.posting_date,
			je.yevmiye_numarasi,
			je.user_remark,
			je.voucher_type,
			je.docstatus
		FROM `tabJournal Entry` je
		WHERE je.company = %(company)s
			AND je.posting_date BETWEEN %(from_date)s AND %(to_date)s
			AND (je.is_system_generated = 0 OR je.is_system_generated IS NULL)
			{conditions.get("docstatus_condition", "")}
		ORDER BY je.posting_date, je.yevmiye_sira_no, je.name
		""",
		filters,
		as_dict=True,
	)

	for je in journal_entries:
		# Her fiş için GL satırlarını getir
		gle = frappe.db.sql(
			"""
			SELECT
				gle.account,
				acc.account_number,
				acc.account_name,
				gle.debit,
				gle.credit,
				gle.against,
				gle.party_type,
				gle.party
			FROM `tabGL Entry` gle
			LEFT JOIN `tabAccount` acc ON acc.name = gle.account
			WHERE gle.voucher_type = 'Journal Entry'
				AND gle.voucher_no = %(voucher_no)s
				AND gle.company = %(company)s
			ORDER BY gle.debit DESC, gle.credit DESC
			""",
			{"voucher_no": je.voucher_no, "company": filters["company"]},
			as_dict=True,
		)

		total_debit = 0.0
		total_credit = 0.0

		for row in gle:
			borc = flt(row.debit)
			alacak = flt(row.credit)
			total_debit += borc
			total_credit += alacak

			data.append({
				"yevmiye_no": je.yevmiye_numarasi or je.name,
				"tarih": je.posting_date,
				"hesap_kodu": row.account_number or "",
				"hesap_adi": row.account_name or row.account,
				"aciklama": je.user_remark or f"{je.voucher_type} - {je.name}",
				"borc": borc if borc else "",
				"alacak": alacak if alacak else "",
				"indent": 1,
				"is_group": False,
			})

		# Fiş toplam satırı
		if gle:
			data.append({
				"yevmiye_no": je.yevmiye_numarasi or je.name,
				"tarih": "",
				"hesap_kodu": "",
				"hesap_adi": f"TOPLAM ({je.name})",
				"aciklama": "",
				"borc": total_debit,
				"alacak": total_credit,
				"indent": 0,
				"is_group": True,
			})

	return data


def get_conditions(filters):
	"""Dinamik WHERE koşulları."""
	conditions = {}

	if not filters.get("show_cancelled"):
		conditions["docstatus_condition"] = "AND je.docstatus != 2"
	else:
		conditions["docstatus_condition"] = ""

	return conditions


@frappe.whitelist()
def get_currency(filters):
	"""Rapor para birimini döndür (şirket default para birimi)."""
	company = filters.get("company")
	if not company:
		return "TRY"
	default_currency = frappe.db.get_value("Company", company, "default_currency")
	return default_currency or "TRY"
