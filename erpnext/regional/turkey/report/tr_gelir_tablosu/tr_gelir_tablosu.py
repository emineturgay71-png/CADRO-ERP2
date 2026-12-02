# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TDHP Uyumlu Ayrıntılı Gelir Tablosu.

6 Kod Grubu formatında:
- 60: Brüt Satışlar
- 61: Satış İndirimleri (-)
- 62: Satışların Maliyeti (-)
- 63: Faaliyet Giderleri (-)
- 64: Diğer Faaliyetlerden Gelir ve Kârlar
- 65: Diğer Faaliyetlerden Gider ve Zararlar (-)
- 66: Finansman Giderleri (-)
- 67: Olağandışı Gelir ve Kârlar
- 68: Olağandışı Gider ve Zararlar (-)
- 69: Dönem Net Kârı/Zararı
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, getdate


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	summary = get_summary(data)
	return columns, data, None, None, summary


def get_columns():
	return [
		{"fieldname": "kod", "fieldtype": "Data", "label": _("Kod"), "width": 70},
		{"fieldname": "aciklama", "fieldtype": "Data", "label": _("Açıklama"), "width": 280},
		{"fieldname": "cari_donem", "fieldtype": "Currency", "label": _("Cari Dönem"), "options": "currency", "width": 150},
		{"fieldname": "onceki_donem", "fieldtype": "Currency", "label": _("Önceki Dönem"), "options": "currency", "width": 150},
	]


def get_data(filters):
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]
	data = []

	# Önceki dönem
	from datetime import timedelta
	from_date_dt = getdate(from_date)
	to_date_dt = getdate(to_date)
	days = (to_date_dt - from_date_dt).days
	prev_from = (from_date_dt - timedelta(days=days + 1)).strftime("%Y-%m-%d")
	prev_to = (from_date_dt - timedelta(days=1)).strftime("%Y-%m-%d")

	# Gelir/Gider kod grupları
	groups = [
		# (grup_kod, grup_ad, alt_gruplar_listesi, is_gelir, is_gider)
		("A", _("BRÜT SATIŞLAR"), [
			("600", _("Yurtiçi Satışlar")),
			("601", _("Yurtdışı Satışlar")),
		], True, False),
		("B", _("SATIŞ İNDİRİMLERİ (-)"), [
			("610", _("Satıştan İadeler (-)")),
			("611", _("Satış İskontoları (-)")),
			("612", _("Diğer İndirimler (-)")),
		], False, True),
		("C", _("NET SATIŞLAR (A-B)"), [], False, False),  # Hesaplanacak
		("D", _("SATIŞLARIN MALİYETİ (-)"), [
			("620", _("Satılan Mamuller Maliyeti (-)")),
			("621", _("Satılan Ticari Mallar Maliyeti (-)")),
			("622", _("Satılan Hizmet Maliyeti (-)")),
			("623", _("Diğer Satışların Maliyeti (-)")),
		], False, True),
		("E", _("FAALİYET GİDERLERİ (-)"), [
			("630", _("Araştırma ve Geliştirme Giderleri (-)")),
			("631", _("Pazarlama Giderleri (-)")),
			("632", _("Genel Yönetim Giderleri (-)")),
		], False, True),
		("F", _("DİĞER FAALİYETLERDEN GELİR VE KÂRLAR"), [
			("640", _("İştiraklerden Temettü Gelirleri")),
			("641", _("Bağlı Ortaklıklardan Temettü Gelirleri")),
			("642", _("Faiz Gelirleri")),
			("643", _("Komisyon Gelirleri")),
			("644", _("Konusu Kalmayan Karşılıklar")),
			("645", _("Menkul Kıymet Satış Kârları")),
			("646", _("Kambiyo Kârları")),
			("647", _("Reeskont Faiz Gelirleri")),
			("648", _("Diğer Olağan Gelir ve Kârlar")),
		], True, False),
		("G", _("DİĞER FAALİYETLERDEN GİDER VE ZARARLAR (-)"), [
			("650", _("Komisyon Giderleri (-)")),
			("653", _("Banka Masrafları (-)")),
			("654", _("Karşılık Giderleri (-)")),
			("655", _("Menkul Kıymet Satış Zararları (-)")),
			("656", _("Kambiyo Zararları (-)")),
			("657", _("Reeskont Faiz Giderleri (-)")),
			("659", _("Diğer Olağan Gider ve Zararlar (-)")),
		], False, True),
		("H", _("FİNANSMAN GİDERLERİ (-)"), [
			("660", _("Kısa Vadeli Borçlanma Giderleri (-)")),
			("661", _("Uzun Vadeli Borçlanma Giderleri (-)")),
		], False, True),
	]

	net_satis = 0.0
	net_satis_prev = 0.0
	total_gelir = 0.0
	total_gider = 0.0
	total_gelir_prev = 0.0
	total_gider_prev = 0.0

	for grup_kod, grup_ad, alt_gruplar, is_gelir, is_gider in groups:
		# Grup başlığı (hesaplanabilir olanlar hariç)
		if alt_gruplar:
			data.append({
				"kod": grup_kod,
				"aciklama": grup_ad,
				"cari_donem": "",
				"onceki_donem": "",
				"indent": 0, "is_group": True, "bold": True,
			})

		grup_toplam = 0.0
		grup_prev = 0.0

		for hesap_kodu, hesap_adi in alt_gruplar:
			balance = get_period_balance_for_code(hesap_kodu, company, from_date, to_date)
			prev_balance = get_period_balance_for_code(hesap_kodu, company, prev_from, prev_to)

			if balance == 0 and prev_balance == 0:
				continue

			grup_toplam += balance
			grup_prev += prev_balance

			data.append({
				"kod": hesap_kodu,
				"aciklama": hesap_adi,
				"cari_donem": flt(abs(balance), 2),
				"onceki_donem": flt(abs(prev_balance), 2),
				"indent": 1,
			})

		# Grup toplamı
		if alt_gruplar and (grup_toplam != 0 or grup_prev != 0):
			data.append({
				"kod": "",
				"aciklama": f"{grup_ad} TOPLAMI",
				"cari_donem": flt(abs(grup_toplam), 2),
				"onceki_donem": flt(abs(grup_prev), 2),
				"indent": 0, "is_group": True,
			})

		if is_gelir and not is_gider:
			total_gelir += grup_toplam
			total_gelir_prev += grup_prev
		elif is_gider and not is_gelir:
			total_gider += grup_toplam
			total_gider_prev += grup_prev

		# Net satışları hesapla
		if grup_kod == "B":
			# Net satış = A - B (sonraki adımda hesaplanacak)
			pass

	# Dönem Net Kârı/Zararı
	donem_kari = total_gelir - total_gider
	donem_kari_prev = total_gelir_prev - total_gider_prev

	data.append({
		"kod": "",
		"aciklama": _("FAALİYET KÂRI (ZARARI)"),
		"cari_donem": flt(max(donem_kari, 0), 2),
		"onceki_donem": flt(max(donem_kari_prev, 0), 2),
		"indent": 0, "is_group": True, "bold": True,
	})

	data.append({
		"kod": "690",
		"aciklama": _("DÖNEM NET KÂRI (ZARARI)"),
		"cari_donem": flt(abs(donem_kari), 2),
		"onceki_donem": flt(abs(donem_kari_prev), 2),
		"indent": 0, "is_group": True, "bold": True,
	})

	return data


def get_period_balance_for_code(code_prefix, company, from_date, to_date):
	"""Belirtilen hesap kodu öneki için dönem net bakiyesi (Alacak - Borç, gelir hesapları için)."""
	result = frappe.db.sql(
		"""
		SELECT SUM(gle.credit - gle.debit)
		FROM `tabGL Entry` gle
		INNER JOIN `tabAccount` acc ON acc.name = gle.account AND acc.company = %s
		WHERE gle.company = %s
			AND gle.posting_date BETWEEN %s AND %s
			AND gle.is_cancelled = 0
			AND acc.account_number LIKE %s
		""",
		(company, company, from_date, to_date, f"{code_prefix}%"),
	)
	return flt(result[0][0]) if result and result[0][0] else 0.0


def get_summary(data):
	gelir = sum(flt(d.get("cari_donem", 0) or 0) for d in data if d.get("aciklama", "").startswith("FAALİYET"))
	net_kar = sum(flt(d.get("cari_donem", 0) or 0) for d in data if "DÖNEM NET" in d.get("aciklama", ""))
	return [
		{"label": _("Toplam Gelir"), "value": flt(gelir, 2), "indicator": "Green"},
		{"label": _("Dönem Net Kârı"), "value": flt(net_kar, 2), "indicator": "Red" if net_kar < 0 else "Green"},
	]
