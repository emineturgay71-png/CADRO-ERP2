# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""TDHP Satışların Maliyeti Tablosu + Öz Kaynak Değişim + Nakit Akış (SPK Formatı)."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, getdate


# ===================== SATIŞLARIN MALİYETİ =====================

def tr_satis_maliyeti_execute(filters=None):
	columns = [
		{"fieldname": "aciklama", "fieldtype": "Data", "label": _("Açıklama"), "width": 300},
		{"fieldname": "cari_donem", "fieldtype": "Currency", "label": _("Cari Dönem"), "options": "currency", "width": 150},
		{"fieldname": "onceki_donem", "fieldtype": "Currency", "label": _("Önceki Dönem"), "options": "currency", "width": 150},
	]
	data = []
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]

	items = [
		("620", _("Satılan Mamuller Maliyeti")),
		("621", _("Satılan Ticari Mallar Maliyeti")),
		("622", _("Satılan Hizmet Maliyeti")),
		("623", _("Diğer Satışların Maliyeti")),
	]

	total = 0.0
	for kod, ad in items:
		b = _get_period_net(company, from_date, to_date, f"{kod}%")
		if b == 0:
			continue
		total += abs(b)
		data.append({"aciklama": f"{ad}", "cari_donem": flt(abs(b), 2), "indent": 1})

	data.append({"aciklama": _("SATIŞLARIN MALİYETİ TOPLAMI"), "cari_donem": flt(total, 2), "indent": 0, "is_group": True})
	return columns, data


# ===================== ÖZ KAYNAK DEĞİŞİM =====================

def tr_ozkaynak_execute(filters=None):
	columns = [
		{"fieldname": "aciklama", "fieldtype": "Data", "label": _("Açıklama"), "width": 300},
		{"fieldname": "cari_donem", "fieldtype": "Currency", "label": _("Cari Dönem"), "options": "currency", "width": 150},
	]
	data = []
	company = filters["company"]
	to_date = filters.get("to_date", getdate().strftime("%Y-%m-%d"))

	# Özkaynak kodları: 50x
	items = [
		("500", _("Sermaye")),
		("501", _("Ödenmemiş Sermaye (-)")),
		("502", _("Sermaye Düzeltmesi Olumlu Farkları")),
		("503", _("Sermaye Düzeltmesi Olumsuz Farkları (-)")),
		("520", _("Hisse Senedi İhraç Primleri")),
		("521", _("Hisse Senedi İptal Kârları")),
		("522", _("MDV Yeniden Değerleme Artışları")),
		("529", _("Diğer Sermaye Yedekleri")),
		("540", _("Yasal Yedekler")),
		("541", _("Statü Yedekleri")),
		("542", _("Olağanüstü Yedekler")),
		("549", _("Diğer Kâr Yedekleri")),
		("570", _("Geçmiş Yıl Kârları")),
		("580", _("Geçmiş Yıl Zararları (-)")),
		("590", _("Dönem Net Kârı")),
		("591", _("Dönem Net Zararı (-)")),
	]

	for kod, ad in items:
		b = _get_cumulative(company, to_date, f"{kod}%")
		if b == 0:
			continue
		data.append({"aciklama": ad, "cari_donem": flt(abs(b), 2), "indent": 1})

	total = sum(d["cari_donem"] for d in data)
	data.append({"aciklama": _("ÖZ KAYNAK TOPLAMI"), "cari_donem": flt(total, 2), "indent": 0, "is_group": True})
	return columns, data


# ===================== NAKİT AKIŞ (SPK) =====================

def tr_nakit_akis_execute(filters=None):
	columns = [
		{"fieldname": "aciklama", "fieldtype": "Data", "label": _("Açıklama"), "width": 300},
		{"fieldname": "tutar", "fieldtype": "Currency", "label": _("Tutar"), "options": "currency", "width": 150},
	]
	data = []
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]

	# A. İşletme Faaliyetlerinden Nakit Akışı
	data.append({"aciklama": _("A. İŞLETME FAALİYETLERİNDEN NAKİT AKIŞI"), "tutar": "", "indent": 0, "is_group": True})

	# Faaliyet Kârı = 6xx gelir - 6xx gider dönem bakiyesi
	gider = _get_period_net(company, from_date, to_date, "62%") + _get_period_net(company, from_date, to_date, "63%")
	gelir = _get_period_net(company, from_date, to_date, "60%") + _get_period_net(company, from_date, to_date, "64%")
	faaliyet_kari = gelir - gider

	# Çalışma sermayesi değişimleri (basit yaklaşım: cari hesaplar)
	stok_degisim = _get_balance_change(company, from_date, to_date, ["15%"])
	alacak_degisim = _get_balance_change(company, from_date, to_date, ["12%"])
	borc_degisim = _get_balance_change(company, from_date, to_date, ["32%"])

	isletme_nakit = faaliyet_kari - stok_degisim - alacak_degisim + borc_degisim

	data.append({"aciklama": _("  Faaliyet Kârı"), "tutar": flt(faaliyet_kari, 2), "indent": 1})
	data.append({"aciklama": _("  Stok Değişimi"), "tutar": flt(-stok_degisim, 2), "indent": 1})
	data.append({"aciklama": _("  Ticari Alacak Değişimi"), "tutar": flt(-alacak_degisim, 2), "indent": 1})
	data.append({"aciklama": _("  Ticari Borç Değişimi"), "tutar": flt(borc_degisim, 2), "indent": 1})
	data.append({"aciklama": _("İşletme Faaliyetleri Net Nakit"), "tutar": flt(isletme_nakit, 2), "indent": 0, "is_group": True})

	# B. Yatırım Faaliyetleri
	data.append({"aciklama": _("B. YATIRIM FAALİYETLERİNDEN NAKİT AKIŞI"), "tutar": "", "indent": 0, "is_group": True})
	duran_degisim = _get_balance_change(company, from_date, to_date, ["25%", "26%", "27%"])
	data.append({"aciklama": _("  Maddi/Maddi Olmayan Duran Varlık Alımı"), "tutar": flt(-duran_degisim, 2), "indent": 1})
	data.append({"aciklama": _("Yatırım Faaliyetleri Net Nakit"), "tutar": flt(-duran_degisim, 2), "indent": 0, "is_group": True})

	# Net Nakit
	net_nakit = isletme_nakit - duran_degisim
	data.append({"aciklama": _("NET NAKİT ARTIŞI (AZALIŞI)"), "tutar": flt(net_nakit, 2), "indent": 0, "is_group": True, "bold": True})

	return columns, data


# ===================== ORTAK YARDIMCI FONKSİYONLAR =====================

def _get_period_net(company, from_date, to_date, code_like):
	result = frappe.db.sql(
		"""SELECT SUM(gle.credit - gle.debit)
		FROM `tabGL Entry` gle
		INNER JOIN `tabAccount` acc ON acc.name = gle.account AND acc.company = %s
		WHERE gle.company = %s AND gle.posting_date BETWEEN %s AND %s
		AND gle.is_cancelled = 0 AND acc.account_number LIKE %s""",
		(company, company, from_date, to_date, code_like),
	)
	return flt(result[0][0]) if result and result[0][0] else 0.0


def _get_cumulative(company, to_date, code_like):
	result = frappe.db.sql(
		"""SELECT SUM(gle.credit - gle.debit)
		FROM `tabGL Entry` gle
		INNER JOIN `tabAccount` acc ON acc.name = gle.account AND acc.company = %s
		WHERE gle.company = %s AND gle.posting_date <= %s
		AND gle.is_cancelled = 0 AND acc.account_number LIKE %s""",
		(company, company, to_date, code_like),
	)
	return flt(result[0][0]) if result and result[0][0] else 0.0


def _get_balance_change(company, from_date, to_date, code_patterns):
	"""Hesap kodlarına göre dönem başı/sonu net bakiye farkı."""
	change = 0.0
	for pattern in code_patterns:
		end_bal = _get_cumulative(company, to_date, pattern)
		start_bal = _get_cumulative(company, from_date, pattern)
		change += end_bal - start_bal
	return change
