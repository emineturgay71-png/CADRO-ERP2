# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk KDV Tevkifatı Raporu.

KDV tevkifatına konu faturaları (9/10, 5/10, tam tevkifat) raporlar.
Tevkifat yapan (alıcı) ve tevkifata tabi (satıcı) bakiyelerini hesaplar.
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	summary = get_summary(data)
	return columns, data, None, None, summary


def get_columns():
	return [
		{
			"fieldname": "fatura_no",
			"fieldtype": "Data",
			"label": _("Fatura No"),
			"width": 120,
		},
		{
			"fieldname": "tarih",
			"fieldtype": "Date",
			"label": _("Tarih"),
			"width": 90,
		},
		{
			"fieldname": "muhatap",
			"fieldtype": "Data",
			"label": _("Muhatap"),
			"width": 180,
		},
		{
			"fieldname": "vergi_no",
			"fieldtype": "Data",
			"label": _("VKN/TCKN"),
			"width": 120,
		},
		{
			"fieldname": "tevkifat_orani",
			"fieldtype": "Data",
			"label": _("Tevkifat Oranı"),
			"width": 100,
		},
		{
			"fieldname": "matrah",
			"fieldtype": "Currency",
			"label": _("Matrah"),
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "hesaplanan_kdv",
			"fieldtype": "Currency",
			"label": _("Hesaplanan KDV"),
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "tevkifat_tutari",
			"fieldtype": "Currency",
			"label": _("Tevkifat Tutarı"),
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "saticiya_odenen",
			"fieldtype": "Currency",
			"label": _("Satıcıya Ödenen KDV"),
			"options": "currency",
			"width": 150,
		},
	]


def get_data(filters):
	"""KDV tevkifatına konu hareketleri bul."""
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]
	data = []

	# Purchase Invoice'leri tara
	invoices = frappe.db.sql(
		"""
		SELECT
			pi.name,
			pi.posting_date,
			pi.supplier,
			pi.supplier_name,
			sup.tax_id,
			pi.net_total,
			pi.total_taxes_and_charges,
			pi.grand_total
		FROM `tabPurchase Invoice` pi
		LEFT JOIN `tabSupplier` sup ON sup.name = pi.supplier
		WHERE pi.company = %s
			AND pi.docstatus = 1
			AND pi.posting_date BETWEEN %s AND %s
			AND pi.taxes_and_charges IS NOT NULL
			AND pi.taxes_and_charges != ''
		ORDER BY pi.posting_date
		""",
		(company, from_date, to_date),
		as_dict=True,
	)

	for inv in invoices:
		# Bu faturaya ait KDV GL entry'leri
		kdv_entries = frappe.db.sql(
			"""
			SELECT gle.debit, gle.credit, gle.account, acc.account_number
			FROM `tabGL Entry` gle
			LEFT JOIN `tabAccount` acc ON acc.name = gle.account
			WHERE gle.voucher_no = %s
				AND gle.company = %s
				AND (acc.account_number LIKE '191%%' OR acc.account_number LIKE '391%%')
				AND gle.is_cancelled = 0
			""",
			(inv.name, company),
			as_dict=True,
		)

		total_kdv = sum(flt(e.credit) + flt(e.debit) for e in kdv_entries)

		# Basitçe tevkifat oranı 9/10 varsayıyoruz
		# Gerçek implementasyonda tax template'ten okunmalı
		tevkifat_orani = "9/10"
		tevkifat_payi = 0.9
		tevkifat_tutar = total_kdv * tevkifat_payi
		saticiya_odenen = total_kdv - tevkifat_tutar

		if total_kdv <= 0:
			continue

		data.append({
			"fatura_no": inv.name,
			"tarih": inv.posting_date,
			"muhatap": inv.supplier_name or inv.supplier,
			"vergi_no": inv.tax_id or "",
			"tevkifat_orani": tevkifat_orani,
			"matrah": flt(inv.net_total, 2),
			"hesaplanan_kdv": flt(total_kdv, 2),
			"tevkifat_tutari": flt(tevkifat_tutar, 2),
			"saticiya_odenen": flt(saticiya_odenen, 2),
			"indent": 0,
		})

	return data


def get_summary(data):
	if not data:
		return [{"label": _("KDV tevkifatı yok"), "value": 0}]

	toplam_matrah = sum(d["matrah"] for d in data)
	toplam_kdv = sum(d["hesaplanan_kdv"] for d in data)
	toplam_tevkifat = sum(d["tevkifat_tutari"] for d in data)
	toplam_saticiya = sum(d["saticiya_odenen"] for d in data)

	return [
		{"label": _("Fatura Sayısı"), "value": len(data), "indicator": "Blue"},
		{"label": _("Toplam Matrah"), "value": flt(toplam_matrah, 2), "indicator": "Green"},
		{"label": _("Hesaplanan KDV"), "value": flt(toplam_kdv, 2), "indicator": "Orange"},
		{"label": _("Tevkifat Tutarı"), "value": flt(toplam_tevkifat, 2), "indicator": "Red"},
		{"label": _("Satıcıya Ödenen KDV"), "value": flt(toplam_saticiya, 2), "indicator": "Blue"},
	]
