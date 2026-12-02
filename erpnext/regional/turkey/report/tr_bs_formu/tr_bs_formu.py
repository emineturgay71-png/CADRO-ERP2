# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk BS Formu (Mal ve Hizmet Satış Bildirimi).

VUK 396 ve ilgili tebliğler uyarınca:
- Aylık 5.000 TL üstü (güncel limit) her bir satış faturası
- Müşteri vergi kimlik no (TCKN/VKN), adı, belge sayısı, toplam tutar
- GİB formatına uygun rapor
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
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
			"fieldname": "musteri_adi",
			"fieldtype": "Data",
			"label": _("Müşteri Adı"),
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
		vergi_where = "AND cust.tax_id = %(vergi_no)s"
		params["vergi_no"] = vergi_no

	data = frappe.db.sql(
		f"""
		SELECT
			cust.name AS customer,
			cust.customer_name AS musteri_adi,
			cust.tax_id AS vergi_no,
			COUNT(si.name) AS belge_sayisi,
			SUM(si.grand_total) AS toplam_tutar,
			SUM(si.net_total) AS kdv_haric_tutar,
			SUM(si.total_taxes_and_charges) AS kdv_tutari
		FROM `tabSales Invoice` si
		INNER JOIN `tabCustomer` cust ON cust.name = si.customer
		WHERE si.company = %(company)s
			AND si.docstatus = 1
			AND si.posting_date BETWEEN %(from_date)s AND %(to_date)s
			AND si.grand_total >= %(limit)s
			{vergi_where}
		GROUP BY cust.name, cust.customer_name, cust.tax_id
		HAVING SUM(si.grand_total) >= %(limit)s
		ORDER BY SUM(si.grand_total) DESC
		""",
		params,
		as_dict=True,
	)

	result = []
	for row in data:
		result.append({
			"vergi_no": row.vergi_no or "",
			"musteri_adi": row.musteri_adi or row.customer,
			"belge_sayisi": row.belge_sayisi,
			"toplam_tutar": flt(row.toplam_tutar, 2),
			"kdv_haric_tutar": flt(row.kdv_haric_tutar, 2),
			"kdv_tutari": flt(row.kdv_tutari, 2),
			"indent": 0,
		})

	return result


def get_summary(data):
	if not data:
		return [{"label": _("Bildirime tabi satış yok"), "value": 0}]

	toplam_tutar = sum(d["toplam_tutar"] for d in data)
	toplam_musteri = len(data)
	toplam_belge = sum(d["belge_sayisi"] for d in data)

	return [
		{"label": _("Bildirilen Müşteri"), "value": toplam_musteri, "indicator": "Blue"},
		{"label": _("Toplam Belge"), "value": toplam_belge, "indicator": "Green"},
		{"label": _("Toplam Satış Tutarı"), "value": flt(toplam_tutar, 2), "indicator": "Red"},
	]


def get_chart_data(data):
	if not data:
		return None
	labels = [d["musteri_adi"][:25] for d in data[:10]]
	values = [flt(d["toplam_tutar"]) for d in data[:10]]
	return {
		"data": {
			"labels": labels,
			"datasets": [{"name": _("Satış Tutarı"), "values": values}],
		},
		"type": "bar",
	}
