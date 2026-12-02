# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk Stopaj (Tevkifat) Hesaplama Motoru.

KDV Tevkifatı ve Gelir/Kurumlar Vergisi Stopajı için hesaplama ve raporlama.

KDV Tevkifat Oranları (genel):
- Tam tevkifat
- 9/10 (kısmi tevkifat)
- 5/10 (kısmi tevkifat)
- 90/10 (yapı işlerinde)

Stopaj Türleri:
- GV Stopajı: Kira (720), Serbest Meslek (721), Ücret (722)
- KV Stopajı: Kurumlar vergisi tevkifatı
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt


# KDV tevkifat oranları: (tevkifat_payi, satici_payi, aciklama)
KDV_TEVKIFAT_ORANLARI = {
	"9/10": (9, 1, _("9/10 Tevkifat (Genel)")),
	"5/10": (5, 5, _("5/10 Tevkifat")),
	"Tam":  (10, 0, _("Tam Tevkifat")),
	"90/10": (9, 1, _("90/10 Yapı İşleri")),
}

# Stopaj hesap numaraları (360 - Ödenecek Vergi ve Fonlar)
STOPAJ_HESAP_KODLARI = ["360", "361"]


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	summary = get_summary(data)
	return columns, data, None, None, summary


def get_columns():
	return [
		{
			"fieldname": "muhatap",
			"fieldtype": "Data",
			"label": _("Muhatap"),
			"width": 180,
		},
		{
			"fieldname": "vergi_no",
			"fieldtype": "Data",
			"label": _("Vergi/TC No"),
			"width": 120,
		},
		{
			"fieldname": "tevkifat_turu",
			"fieldtype": "Data",
			"label": _("Tevkifat Türü"),
			"width": 140,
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
			"fieldname": "kdv_tutari",
			"fieldtype": "Currency",
			"label": _("KDV Tutarı"),
			"options": "currency",
			"width": 130,
		},
		{
			"fieldname": "tevkifat_tutari",
			"fieldtype": "Currency",
			"label": _("Tevkifat Tutarı"),
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "odenecek_tutar",
			"fieldtype": "Currency",
			"label": _("Ödenecek Tutar"),
			"options": "currency",
			"width": 140,
		},
	]


def get_data(filters):
	"""Stopaja konu faturaları GL Entry'den topla."""
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]
	party_type = filters.get("party_type", "Supplier")
	data = []

	# 360/361 hesaplarını bul
	stopaj_accounts = frappe.db.sql(
		"""
		SELECT name, account_number, account_name
		FROM `tabAccount`
		WHERE company = %s
			AND is_group = 0
			AND (account_number LIKE '360%%' OR account_number LIKE '361%%')
		""",
		(company,),
		as_dict=True,
	)

	for hesap in stopaj_accounts:
		gl_entries = frappe.db.sql(
			"""
			SELECT
				gle.posting_date,
				gle.party,
				gle.party_type,
				gle.credit,
				gle.debit,
				gle.voucher_no,
				gle.voucher_type,
				gle.remarks
			FROM `tabGL Entry` gle
			WHERE gle.account = %(account)s
				AND gle.company = %(company)s
				AND gle.posting_date BETWEEN %(from_date)s AND %(to_date)s
				AND gle.is_cancelled = 0
				AND gle.party_type = %(party_type)s
			ORDER BY gle.posting_date
			""",
			{
				"account": hesap.name,
				"company": company,
				"from_date": from_date,
				"to_date": to_date,
				"party_type": party_type,
			},
			as_dict=True,
		)

		for row in gl_entries:
			tutar = flt(row.credit) - flt(row.debit)
			if tutar <= 0:
				continue

			muhatap_adi, vergi_no = get_party_info(row.party_type, row.party)

			data.append({
				"muhatap": muhatap_adi,
				"vergi_no": vergi_no or "",
				"tevkifat_turu": hesap.account_name or hesap.name,
				"tevkifat_orani": "20%",  # Varsayılan
				"matrah": flt(tutar, 2),
				"kdv_tutari": flt(tutar * 0.20, 2),
				"tevkifat_tutari": flt(tutar, 2),
				"odenecek_tutar": flt(tutar * 0.80, 2),
				"indent": 0,
			})

	return data


def get_party_info(party_type, party):
	if party_type == "Supplier":
		doc = frappe.db.get_value("Supplier", party, ["supplier_name", "tax_id"], as_dict=True)
		return (doc.supplier_name if doc else party), (doc.tax_id if doc else "")
	elif party_type == "Customer":
		doc = frappe.db.get_value("Customer", party, ["customer_name", "tax_id"], as_dict=True)
		return (doc.customer_name if doc else party), (doc.tax_id if doc else "")
	elif party_type == "Employee":
		doc = frappe.db.get_value("Employee", party, ["employee_name"], as_dict=True)
		return (doc.employee_name if doc else party), ""
	return party, ""


def get_summary(data):
	if not data:
		return [{"label": _("Stopaj kaydı yok"), "value": 0}]

	toplam_matrah = sum(d["matrah"] for d in data)
	toplam_tevkifat = sum(d["tevkifat_tutari"] for d in data)
	toplam_odenecek = sum(d["odenecek_tutar"] for d in data)
	benzersiz_muhatap = len(set(d["muhatap"] for d in data))

	return [
		{"label": _("Muhatap Sayısı"), "value": benzersiz_muhatap, "indicator": "Blue"},
		{"label": _("Toplam Matrah"), "value": flt(toplam_matrah, 2), "indicator": "Green"},
		{"label": _("Toplam Tevkifat"), "value": flt(toplam_tevkifat, 2), "indicator": "Red"},
		{"label": _("Net Ödenecek"), "value": flt(toplam_odenecek, 2), "indicator": "Orange"},
	]
