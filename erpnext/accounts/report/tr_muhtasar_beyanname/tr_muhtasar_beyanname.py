# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk Muhtasar Beyanname (Stopaj/Tevkifat) Raporu.

GL Entry üzerinden stopaja konu ödemeleri tespit eder:
- KDV tevkifatı (9/10, 5/10, tam tevkifat)
- Gelir vergisi stopajı (kira, serbest meslek, ücret)
- Kurumlar vergisi stopajı

Stopaj hesapları:
- 360 - Ödenecek Vergi ve Fonlar
- 361 - Ödenecek Sosyal Güvenlik Primleri
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, getdate


def execute(filters=None):
	"""Ana rapor giriş noktası."""
	columns = get_columns()
	data = get_data(filters)

	# Özet satırlar
	summary = get_summary(data)

	return columns, data, None, None, summary


def get_columns():
	"""Muhtasar Beyanname sütunları."""
	return [
		{
			"fieldname": "muhatap_adi",
			"fieldtype": "Data",
			"label": _("Muhatap Adı"),
			"width": 200,
		},
		{
			"fieldname": "muhatap_tipi",
			"fieldtype": "Data",
			"label": _("Tipi"),
			"width": 100,
		},
		{
			"fieldname": "vergi_kimlik_no",
			"fieldtype": "Data",
			"label": _("Vergi/TC Kimlik No"),
			"width": 130,
		},
		{
			"fieldname": "stopaj_turu",
			"fieldtype": "Data",
			"label": _("Stopaj Türü"),
			"width": 160,
		},
		{
			"fieldname": "brut_tutar",
			"fieldtype": "Currency",
			"label": _("Brüt Tutar"),
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "stopaj_orani",
			"fieldtype": "Data",
			"label": _("Oran (%)"),
			"width": 80,
		},
		{
			"fieldname": "stopaj_tutari",
			"fieldtype": "Currency",
			"label": _("Stopaj Tutarı"),
			"options": "currency",
			"width": 140,
		},
	]


def get_data(filters):
	"""Stopaja konu hareketleri bul."""
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]
	party_type = filters["party_type"]

	data = []

	# Stopajla ilgili hesapları tara (360/361 ile başlayan hesaplar)
	stopaj_hesaplari = frappe.db.sql(
		"""
		SELECT name, account_number, account_name
		FROM `tabAccount`
		WHERE company = %s
			AND is_group = 0
			AND (
				account_number LIKE '360%%'
				OR account_number LIKE '361%%'
			)
		""",
		(company,),
		as_dict=True,
	)

	for hesap in stopaj_hesaplari:
		movements = frappe.db.sql(
			"""
			SELECT
				gle.posting_date,
				gle.debit,
				gle.credit,
				gle.party,
				gle.party_type,
				gle.against,
				gle.remarks
			FROM `tabGL Entry` gle
			WHERE gle.account = %s
				AND gle.company = %s
				AND gle.posting_date BETWEEN %s AND %s
				AND gle.is_cancelled = 0
				AND gle.party_type = %s
			ORDER BY gle.posting_date
			""",
			(hesap.name, company, from_date, to_date, party_type),
			as_dict=True,
		)

		for row in movements:
			tutar = flt(row.credit) - flt(row.debit)
			if tutar <= 0:
				continue

			# Muhatap bilgilerini al
			muhatap_adi, vergi_no = get_party_info(row.party_type, row.party)

			data.append({
				"muhatap_adi": muhatap_adi,
				"muhatap_tipi": _(dict_name(row.party_type)),
				"vergi_kimlik_no": vergi_no or "",
				"stopaj_turu": hesap.account_name or hesap.name,
				"brut_tutar": flt(tutar, 2),
				"stopaj_orani": "20",  # Varsayılan; gerçek oran tax template'ten alınmalı
				"stopaj_tutari": flt(tutar, 2),
				"indent": 0,
			})

	return data


def get_party_info(party_type, party):
	"""Muhatap adı ve vergi numarası."""
	if not party_type or not party:
		return party or _("Bilinmeyen"), ""

	if party_type == "Supplier":
		doc = frappe.db.get_value(
			"Supplier", party, ["supplier_name", "tax_id"], as_dict=True
		)
		return (doc.supplier_name if doc else party), (doc.tax_id if doc else "")
	elif party_type == "Customer":
		doc = frappe.db.get_value(
			"Customer", party, ["customer_name", "tax_id"], as_dict=True
		)
		return (doc.customer_name if doc else party), (doc.tax_id if doc else "")
	elif party_type == "Employee":
		doc = frappe.db.get_value(
			"Employee", party, ["employee_name"], as_dict=True
		)
		return (doc.employee_name if doc else party), ""

	return party, ""


def dict_name(value):
	"""Party type değerini Türkçeye çevir."""
	mapping = {
		"Supplier": _("Satıcı"),
		"Customer": _("Müşteri"),
		"Employee": _("Çalışan"),
	}
	return mapping.get(value, value)


def get_summary(data):
	"""Özet: toplam stopaj, muhatap sayısı."""
	if not data:
		return []

	toplam_stopaj = sum(flt(d["stopaj_tutari"]) for d in data)
	toplam_brut = sum(flt(d["brut_tutar"]) for d in data)
	benzersiz_muhatap = len(set(d["muhatap_adi"] for d in data))

	return [
		{"label": _("Toplam Muhatap"), "value": benzersiz_muhatap, "indicator": "Blue"},
		{"label": _("Toplam Brüt Tutar"), "value": toplam_brut, "indicator": "Green"},
		{"label": _("Toplam Stopaj"), "value": toplam_stopaj, "indicator": "Red"},
	]
