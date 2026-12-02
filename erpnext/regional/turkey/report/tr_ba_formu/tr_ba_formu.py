# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk BA Formu (Mal ve Hizmet Alım Bildirimi).

VUK 396 ve ilgili tebliğler uyarınca:
- Aylık 5.000 TL üstü (güncel limit) her bir alım faturası
- Satıcı vergi kimlik no (TCKN/VKN), adı, belge sayısı, toplam tutar
- GİB formatına uygun rapor
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, getdate, formatdate


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)

	# Özet
	summary = get_summary(data)
	chart = get_chart_data(data)

	return columns, data, None, chart, summary


def get_columns():
	return [
		{
			"fieldname": "vergi_no",
			"fieldtype": "Data",
			"label": _("Vergi / TC Kimlik No"),
			"width": 140,
		},
		{
			"fieldname": "satici_adi",
			"fieldtype": "Data",
			"label": _("Satıcı Adı"),
			"width": 220,
		},
		{
			"fieldname": "belge_sayisi",
			"fieldtype": "Int",
			"label": _("Belge Sayısı"),
			"width": 100,
		},
		{
			"fieldname": "toplam_tutar",
			"fieldtype": "Currency",
			"label": _("Toplam Tutar"),
			"options": "currency",
			"width": 150,
		},
		{
			"fieldname": "kdv_haric_tutar",
			"fieldtype": "Currency",
			"label": _("KDV Hariç Tutar"),
			"options": "currency",
			"width": 150,
		},
		{
			"fieldname": "kdv_tutari",
			"fieldtype": "Currency",
			"label": _("KDV Tutarı"),
			"options": "currency",
			"width": 130,
		},
	]


def get_data(filters):
	"""Satıcı bazında alım fatura toplamları."""
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]
	limit = flt(filters.get("limit_tutar", 5000))
	vergi_no = filters.get("vergi_no", "").strip()

	params = {
		"company": company,
		"from_date": from_date,
		"to_date": to_date,
		"limit": limit,
	}

	vergi_where = ""
	if vergi_no:
		vergi_where = "AND supp.tax_id = %(vergi_no)s"
		params["vergi_no"] = vergi_no

	data = frappe.db.sql(
		f"""
		SELECT
			supp.name AS supplier,
			supp.supplier_name AS satici_adi,
			supp.tax_id AS vergi_no,
			COUNT(pi.name) AS belge_sayisi,
			SUM(pi.grand_total) AS toplam_tutar,
			SUM(pi.net_total) AS kdv_haric_tutar,
			SUM(pi.total_taxes_and_charges) AS kdv_tutari
		FROM `tabPurchase Invoice` pi
		INNER JOIN `tabSupplier` supp ON supp.name = pi.supplier
		WHERE pi.company = %(company)s
			AND pi.docstatus = 1
			AND pi.posting_date BETWEEN %(from_date)s AND %(to_date)s
			AND pi.grand_total >= %(limit)s
			{vergi_where}
		GROUP BY supp.name, supp.supplier_name, supp.tax_id
		HAVING SUM(pi.grand_total) >= %(limit)s
		ORDER BY SUM(pi.grand_total) DESC
		""",
		params,
		as_dict=True,
	)

	result = []
	for row in data:
		result.append({
			"vergi_no": row.vergi_no or "",
			"satici_adi": row.satici_adi or row.supplier,
			"belge_sayisi": row.belge_sayisi,
			"toplam_tutar": flt(row.toplam_tutar, 2),
			"kdv_haric_tutar": flt(row.kdv_haric_tutar, 2),
			"kdv_tutari": flt(row.kdv_tutari, 2),
			"indent": 0,
		})

	return result


def get_summary(data):
	if not data:
		return [{"label": _("Bildirime tabi alım yok"), "value": 0}]

	toplam_tutar = sum(d["toplam_tutar"] for d in data)
	toplam_satici = len(data)
	toplam_belge = sum(d["belge_sayisi"] for d in data)

	return [
		{"label": _("Bildirilen Satıcı"), "value": toplam_satici, "indicator": "Blue"},
		{"label": _("Toplam Belge"), "value": toplam_belge, "indicator": "Green"},
		{"label": _("Toplam Alım Tutarı"), "value": flt(toplam_tutar, 2), "indicator": "Red"},
	]


def get_chart_data(data):
	if not data:
		return None

	labels = [d["satici_adi"][:25] for d in data[:10]]
	values = [flt(d["toplam_tutar"]) for d in data[:10]]

	return {
		"data": {
			"labels": labels,
			"datasets": [{"name": _("Alım Tutarı"), "values": values}],
		},
		"type": "bar",
	}
