# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TDHP Uyumlu Ayrıntılı Bilanço.

Tek Düzen Hesap Planı kod gruplarına göre:
- 1xx: Dönen Varlıklar
- 2xx: Duran Varlıklar
- 3xx: Kısa Vadeli Yabancı Kaynaklar
- 4xx: Uzun Vadeli Yabancı Kaynaklar
- 5xx: Özkaynaklar
- 900: Dönem Net Kârı/Zararı

Her kod grubu alt hesap bakiyeleriyle detaylandırılır.
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, getdate, fmt_money


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	summary = get_summary(data)
	return columns, data, None, None, summary


def get_columns():
	"""Karşılaştırmalı bilanço sütunları (Cari Dönem / Önceki Dönem)."""
	return [
		{"fieldname": "hesap_kodu", "fieldtype": "Data", "label": _("Kod"), "width": 90},
		{"fieldname": "hesap_adi", "fieldtype": "Data", "label": _("Hesap Adı"), "width": 280},
		{"fieldname": "cari_donem", "fieldtype": "Currency", "label": _("Cari Dönem"), "options": "currency", "width": 150},
		{"fieldname": "onceki_donem", "fieldtype": "Currency", "label": _("Önceki Dönem"), "options": "currency", "width": 150},
	]


def get_data(filters):
	"""TDHP grup koduna göre bilanço verileri."""
	company = filters["company"]
	to_date = filters.get("to_date", getdate().strftime("%Y-%m-%d"))
	from_date = filters.get("from_date")

	# Önceki dönem bitiş tarihi
	from erpnext.accounts.utils import get_fiscal_year
	fy = get_fiscal_year(to_date, company=company)
	fy_start = fy[1] if fy else None

	# Önceki dönem: cari yıl başından bir gün önce
	if fy_start:
		from datetime import timedelta
		prev_date = (getdate(fy_start) - timedelta(days=1)).strftime("%Y-%m-%d")
	else:
		prev_date = to_date

	data = []

	# TDHP Ana Grupları ve kod aralıkları
	tdhp_groups = [
		("1", _("DÖNEN VARLIKLAR"), "10", "19", "AKTİF"),
		("2", _("DURAN VARLIKLAR"), "20", "29", "AKTİF"),
		("3", _("KISA VADELİ YABANCI KAYNAKLAR"), "30", "39", "PASİF"),
		("4", _("UZUN VADELİ YABANCI KAYNAKLAR"), "40", "49", "PASİF"),
		("5", _("ÖZKAYNAKLAR"), "50", "59", "PASİF"),
	]

	aktif_toplam = 0.0
	pasif_toplam = 0.0
	aktif_prev = 0.0
	pasif_prev = 0.0

	for grup_kod, grup_ad, kod_bas, kod_son, taraf in tdhp_groups:
		# Grup başlığı
		data.append({
			"hesap_kodu": grup_kod,
			"hesap_adi": grup_ad,
			"cari_donem": "",
			"onceki_donem": "",
			"indent": 0,
			"is_group": True,
			"bold": True,
		})

		grup_toplam = 0.0
		grup_prev = 0.0

		# İkinci seviye (10, 11, 12...) hesapları bul
		level2 = frappe.db.sql(
			"""
			SELECT name, account_number, account_name, is_group
			FROM `tabAccount`
			WHERE company = %s
				AND is_group = 1
				AND account_number >= %s
				AND account_number < %s
			ORDER BY CAST(REPLACE(account_number, '.', '') AS UNSIGNED)
			""",
			(company, kod_bas, kod_son),
			as_dict=True,
		)

		for l2 in level2:
			if not l2.account_number:
				continue

			# Bu 2. seviye grubun altındaki tüm yaprak hesapların bakiyelerini topla
			balance = get_account_group_balance(l2.name, company, to_date)
			prev_balance = get_account_group_balance(l2.name, company, prev_date)

			if balance == 0 and prev_balance == 0:
				continue

			grup_toplam += balance
			grup_prev += prev_balance

			data.append({
				"hesap_kodu": l2.account_number,
				"hesap_adi": l2.account_name,
				"cari_donem": flt(abs(balance), 2),
				"onceki_donem": flt(abs(prev_balance), 2),
				"indent": 1,
			})

			# 3. seviye detay (100, 101, 102...)
			level3 = frappe.db.sql(
				"""
				SELECT name, account_number, account_name,
					(SELECT SUM(debit - credit) FROM `tabGL Entry`
					 WHERE account = a.name AND company = %s
					 AND posting_date <= %s AND is_cancelled = 0) AS balance,
					(SELECT SUM(debit - credit) FROM `tabGL Entry`
					 WHERE account = a.name AND company = %s
					 AND posting_date <= %s AND is_cancelled = 0) AS prev_balance
				FROM `tabAccount` a
				WHERE a.company = %s
					AND a.parent_account = %s
					AND a.is_group = 0
				ORDER BY CAST(REPLACE(a.account_number, '.', '') AS UNSIGNED)
				""",
				(company, to_date, company, prev_date, company, l2.name),
				as_dict=True,
			)

			for l3 in level3:
				b = flt(l3.balance)
				pb = flt(l3.prev_balance)
				if b == 0 and pb == 0:
					continue

				data.append({
					"hesap_kodu": l3.account_number or "",
					"hesap_adi": l3.account_name,
					"cari_donem": flt(abs(b), 2),
					"onceki_donem": flt(abs(pb), 2),
					"indent": 2,
				})

		# Grup toplamı
		data.append({
			"hesap_kodu": "",
			"hesap_adi": f"{grup_ad} TOPLAMI",
			"cari_donem": flt(abs(grup_toplam), 2),
			"onceki_donem": flt(abs(grup_prev), 2),
			"indent": 0,
			"is_group": True,
			"bold": True,
		})

		if taraf == "AKTİF":
			aktif_toplam += grup_toplam
			aktif_prev += grup_prev
		else:
			pasif_toplam += grup_toplam
			pasif_prev += grup_prev

	# Dönem Net Kârı (Aktif-Pasif denkleştirici)
	donem_kari = aktif_toplam - pasif_toplam
	donem_kari_prev = aktif_prev - pasif_prev

	if donem_kari != 0:
		data.append({
			"hesap_kodu": "900",
			"hesap_adi": _("DÖNEM NET KÂRI (ZARARI)"),
			"cari_donem": flt(abs(donem_kari), 2),
			"onceki_donem": flt(abs(donem_kari_prev), 2),
			"indent": 0,
			"is_group": True,
		})

	# Genel Toplamlar
	data.append({
		"hesap_kodu": "",
		"hesap_adi": _("AKTİF (VARLIKLAR) TOPLAMI"),
		"cari_donem": flt(abs(aktif_toplam + max(donem_kari, 0)), 2),
		"onceki_donem": flt(abs(aktif_prev + max(donem_kari_prev, 0)), 2),
		"indent": 0, "is_group": True, "bold": True,
	})
	data.append({
		"hesap_kodu": "",
		"hesap_adi": _("PASİF (KAYNAKLAR) TOPLAMI"),
		"cari_donem": flt(abs(pasif_toplam + max(-donem_kari, 0)), 2),
		"onceki_donem": flt(abs(pasif_prev + max(-donem_kari_prev, 0)), 2),
		"indent": 0, "is_group": True, "bold": True,
	})

	return data


def get_account_group_balance(parent_account, company, to_date):
	"""Üst hesap grubunun altındaki tüm yaprak hesapların net bakiyesi."""
	result = frappe.db.sql(
		"""
		SELECT SUM(gle.debit - gle.credit)
		FROM `tabGL Entry` gle
		INNER JOIN `tabAccount` acc ON acc.name = gle.account
		WHERE acc.parent_account = %s
			AND gle.company = %s
			AND gle.posting_date <= %s
			AND gle.is_cancelled = 0
		""",
		(parent_account, company, to_date),
	)
	return flt(result[0][0]) if result and result[0][0] else 0.0


def get_summary(data):
	aktif = sum(d["cari_donem"] for d in data if d.get("hesap_adi", "").startswith("AKTİF"))
	pasif = sum(d["cari_donem"] for d in data if d.get("hesap_adi", "").startswith("PASİF"))
	return [
		{"label": _("Aktif Toplam"), "value": flt(aktif, 2), "indicator": "Blue"},
		{"label": _("Pasif Toplam"), "value": flt(pasif, 2), "indicator": "Blue"},
		{"label": _("Fark"), "value": flt(aktif - pasif, 2), "indicator": "Green" if abs(aktif - pasif) < 1 else "Red"},
	]
