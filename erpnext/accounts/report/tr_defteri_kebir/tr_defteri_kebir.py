# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk Defter-i Kebir Raporu (TDHP Uyumlu).

Her hesap için:
- Açılış bakiyesi (varsa)
- Tarih sıralı borç/alacak hareketleri
- Dönem sonu bakiye
- TDHP kod sırasına göre gruplandırma
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, getdate


def execute(filters=None):
	"""Ana rapor giriş noktası."""
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	"""Defter-i Kebir sütunları."""
	return [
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
			"width": 220,
		},
		{
			"fieldname": "tarih",
			"fieldtype": "Date",
			"label": _("Tarih"),
			"width": 90,
		},
		{
			"fieldname": "yevmiye_no",
			"fieldtype": "Data",
			"label": _("Yevmiye No"),
			"width": 120,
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
		{
			"fieldname": "bakiye",
			"fieldtype": "Currency",
			"label": _("Bakiye"),
			"options": "currency",
			"width": 130,
		},
	]


def get_data(filters):
	"""Hesap bazında kebir verilerini getir."""
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]
	data = []

	# Hesap listesini al (TDHP kod sırasına göre)
	account_conditions = "AND acc.company = %(company)s"
	account_params = {"company": company}

	if filters.get("account"):
		account_conditions += " AND acc.name = %(account)s"
		account_params["account"] = filters["account"]
	elif filters.get("from_account") and filters.get("to_account"):
		account_conditions += " AND acc.name BETWEEN %(from_account)s AND %(to_account)s"
		account_params["from_account"] = filters["from_account"]
		account_params["to_account"] = filters["to_account"]

	accounts = frappe.db.sql(
		f"""
		SELECT name, account_number, account_name
		FROM `tabAccount` acc
		WHERE acc.is_group = 0
			{account_conditions}
		ORDER BY CAST(REPLACE(IFNULL(acc.account_number, '999999'), '.', '') AS UNSIGNED)
		""",
		account_params,
		as_dict=True,
	)

	for acc in accounts:
		running_balance = 0.0

		# Açılış bakiyesi
		if filters.get("show_opening"):
			opening = get_opening_balance(acc.name, company, from_date)
			if opening != 0:
				balance_type = "Borç" if opening > 0 else "Alacak"
				data.append({
					"hesap_kodu": acc.account_number or "",
					"hesap_adi": acc.account_name,
					"tarih": "",
					"yevmiye_no": "",
					"aciklama": _("AÇILIŞ BAKİYESİ ({0})").format(balance_type),
					"borc": opening if opening > 0 else 0,
					"alacak": abs(opening) if opening < 0 else 0,
					"bakiye": opening,
					"indent": 0,
				})
				running_balance = opening

		# Dönem hareketleri
		movements = frappe.db.sql(
			"""
			SELECT
				gle.posting_date,
				gle.voucher_no,
				gle.voucher_type,
				gle.debit,
				gle.credit,
				gle.against,
				gle.party,
				gle.party_type,
				gle.remarks,
				je.yevmiye_numarasi
			FROM `tabGL Entry` gle
			LEFT JOIN `tabJournal Entry` je ON
				je.name = gle.voucher_no AND gle.voucher_type = 'Journal Entry'
			WHERE gle.account = %(account)s
				AND gle.company = %(company)s
				AND gle.posting_date BETWEEN %(from_date)s AND %(to_date)s
			ORDER BY gle.posting_date, gle.creation
			""",
			{
				"account": acc.name,
				"company": company,
				"from_date": from_date,
				"to_date": to_date,
			},
			as_dict=True,
		)

		# Hesap başlığı
		data.append({
			"hesap_kodu": acc.account_number or "",
			"hesap_adi": f"** {acc.account_name} **",
			"tarih": "",
			"yevmiye_no": "",
			"aciklama": "",
			"borc": "",
			"alacak": "",
			"bakiye": "",
			"indent": 0,
			"is_group": True,
		})

		period_debit = 0.0
		period_credit = 0.0

		for row in movements:
			borc = flt(row.debit)
			alacak = flt(row.credit)
			running_balance += borc - alacak
			period_debit += borc
			period_credit += alacak

			yevmiye_no = row.yevmiye_numarasi or f"{row.voucher_type}:{row.voucher_no}"

			data.append({
				"hesap_kodu": acc.account_number or "",
				"hesap_adi": "",
				"tarih": row.posting_date,
				"yevmiye_no": yevmiye_no,
				"aciklama": row.remarks or row.against or "",
				"borc": borc if borc else "",
				"alacak": alacak if alacak else "",
				"bakiye": running_balance,
				"indent": 1,
			})

		# Hesap dönem toplamı
		if movements:
			data.append({
				"hesap_kodu": "",
				"hesap_adi": _("DÖNEM TOPLAMI"),
				"tarih": "",
				"yevmiye_no": "",
				"aciklama": "",
				"borc": period_debit,
				"alacak": period_credit,
				"bakiye": running_balance,
				"indent": 0,
				"is_group": True,
			})

	return data


def get_opening_balance(account, company, from_date):
	"""Tarihten önceki net bakiye."""
	result = frappe.db.sql(
		"""
		SELECT SUM(debit) - SUM(credit)
		FROM `tabGL Entry`
		WHERE account = %s
			AND company = %s
			AND posting_date < %s
			AND is_cancelled = 0
		""",
		(account, company, from_date),
	)
	return flt(result[0][0]) if result and result[0][0] else 0.0
