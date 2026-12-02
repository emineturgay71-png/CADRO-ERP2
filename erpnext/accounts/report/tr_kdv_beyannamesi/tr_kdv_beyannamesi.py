# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Türk KDV Beyannamesi (KDV1) Raporu.

KDV hesaplarını (191 - İndirilecek KDV, 391 - Hesaplanan KDV)
tarayarak KDV1 beyannamesi formatında raporlar.

KDV Oranları:
- %1  → 191.01.03 / 391.01.03
- %10 → 191.01.05 / 391.01.05
- %20 → 191.01.04 / 391.01.04

Yapı KDV matrahını Sales Invoice ve Purchase Invoice tablolarından çeker;
KDV tutarını GL Entry'den ilgili KDV hesaplarından toplar.
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt


# KDV hesap numarası → oran eşleşmesi
KDV_HESAP_ORAN = {
	# %1 KDV
	"191.01.03": ("1", "İndirilecek KDV"),
	"391.01.03": ("1", "Hesaplanan KDV"),
	# %10 KDV
	"191.01.05": ("10", "İndirilecek KDV"),
	"391.01.05": ("10", "Hesaplanan KDV"),
	# %20 KDV
	"191.01.04": ("20", "İndirilecek KDV"),
	"391.01.04": ("20", "Hesaplanan KDV"),
}


def execute(filters=None):
	"""Ana rapor giriş noktası."""
	columns = get_columns()
	data = get_data(filters)

	# Özet satırlar
	summary = get_summary(data)
	chart = get_chart_data(summary)

	return columns, data, None, chart, summary


def get_columns():
	"""KDV Beyannamesi sütunları."""
	return [
		{
			"fieldname": "kdv_turu",
			"fieldtype": "Data",
			"label": _("KDV Türü"),
			"width": 160,
		},
		{
			"fieldname": "oran",
			"fieldtype": "Data",
			"label": _("Oran (%)"),
			"width": 80,
		},
		{
			"fieldname": "matrah",
			"fieldtype": "Currency",
			"label": _("Matrah"),
			"options": "currency",
			"width": 150,
		},
		{
			"fieldname": "kdv_tutari",
			"fieldtype": "Currency",
			"label": _("KDV Tutarı"),
			"options": "currency",
			"width": 150,
		},
	]


def get_data(filters):
	"""KDV hesaplarından dönem hareketlerini topla."""
	data = []

	for account_number, (oran, kdv_turu) in KDV_HESAP_ORAN.items():
		account = frappe.db.get_value(
			"Account",
			{"account_number": account_number, "company": filters["company"]},
			"name",
		)
		if not account:
			continue

		# Bu KDV hesabının dönem toplamı
		kdv_result = frappe.db.sql(
			"""
			SELECT
				SUM(gle.debit) AS toplam_borc,
				SUM(gle.credit) AS toplam_alacak
			FROM `tabGL Entry` gle
			WHERE gle.account = %s
				AND gle.company = %s
				AND gle.posting_date BETWEEN %s AND %s
				AND gle.is_cancelled = 0
			""",
			(account, filters["company"], filters["from_date"], filters["to_date"]),
			as_dict=True,
		)[0]

		if not kdv_result:
			continue

		# İndirilecek KDV (191) → borç tarafı, Hesaplanan KDV (391) → alacak tarafı
		if account_number.startswith("191"):
			kdv_tutar = flt(kdv_result.toplam_borc) - flt(kdv_result.toplam_alacak)
		elif account_number.startswith("391"):
			kdv_tutar = flt(kdv_result.toplam_alacak) - flt(kdv_result.toplam_borc)
		else:
			continue

		if kdv_tutar == 0:
			continue

		# Matrahı hesapla: KDV / oran * 100
		oran_float = float(oran) / 100.0
		matrah = abs(kdv_tutar) / oran_float if oran_float > 0 else 0

		data.append({
			"kdv_turu": kdv_turu,
			"oran": f"%{oran}",
			"matrah": flt(matrah, 2),
			"kdv_tutari": flt(abs(kdv_tutar), 2),
			"is_indirilecek": account_number.startswith("191"),
		})

	return data


def get_summary(data):
	"""Özet: toplam indirilecek KDV, hesaplanan KDV, ödenecek/devreden."""
	toplam_indirilecek = sum(
		flt(d["kdv_tutari"]) for d in data if d.get("is_indirilecek")
	)
	toplam_hesaplanan = sum(
		flt(d["kdv_tutari"]) for d in data if not d.get("is_indirilecek")
	)
	fark = toplam_hesaplanan - toplam_indirilecek

	# Önceki dönemden devreden (sonraki versiyonda implement edilecek)
	devreden_kdv = 0.0
	sonraki_doneme_devreden = max(0, toplam_indirilecek - toplam_hesaplanan)
	odenecek_kdv = max(0, fark)

	return [
		{"label": _("Hesaplanan KDV Toplamı"), "value": toplam_hesaplanan, "indicator": "Red"},
		{"label": _("İndirilecek KDV Toplamı"), "value": toplam_indirilecek, "indicator": "Green"},
		{"label": _("Önceki Dönemden Devreden KDV"), "value": devreden_kdv, "indicator": "Blue"},
		{"label": _("Fark"), "value": fark, "indicator": "Orange"},
		{"label": _("Ödenecek KDV"), "value": odenecek_kdv, "indicator": "Red" if odenecek_kdv > 0 else "Green"},
		{"label": _("Sonraki Döneme Devreden KDV"), "value": sonraki_doneme_devreden, "indicator": "Green"},
	]


def get_chart_data(summary):
	"""Pasta grafik için KDV dağılımı."""
	return {
		"data": {
			"labels": [s["label"] for s in summary],
			"datasets": [{"values": [s["value"] for s in summary]}],
		},
		"type": "pie",
	}
