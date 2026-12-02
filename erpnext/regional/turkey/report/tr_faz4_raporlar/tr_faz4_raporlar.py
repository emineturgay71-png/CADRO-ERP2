# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Faz 4 Raporları: VUK 280 Kur Değerleme, Yeniden Değerleme, Adat, Damga Vergisi, E-Beraberlik."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate


# ===================== 4.1 - VUK 280 KUR DEĞERLEME =====================

def tr_kur_degerleme_execute(filters=None):
	"""VUK 280: Yabancı para cinsinden varlık ve yükümlülüklerin dönem sonu değerlemesi."""
	columns = [
		{"fieldname": "hesap_kodu", "fieldtype": "Data", "label": _("Hesap Kodu"), "width": 100},
		{"fieldname": "hesap_adi", "fieldtype": "Data", "label": _("Hesap Adı"), "width": 200},
		{"fieldname": "doviz_cinsi", "fieldtype": "Data", "label": _("Döviz Cinsi"), "width": 80},
		{"fieldname": "doviz_bakiye", "fieldtype": "Currency", "label": _("Döviz Bakiyesi"), "width": 140},
		{"fieldname": "tarihi_kur", "fieldtype": "Float", "label": _("Tarihi Kur"), "width": 100},
		{"fieldname": "degerleme_kuru", "fieldtype": "Float", "label": _("Değerleme Kuru"), "width": 110},
		{"fieldname": "tl_karsilik_tarihi", "fieldtype": "Currency", "label": _("TL Karşılık (Tarihi)"), "options": "currency", "width": 150},
		{"fieldname": "tl_karsilik_degerleme", "fieldtype": "Currency", "label": _("TL Karşılık (Değerleme)"), "options": "currency", "width": 160},
		{"fieldname": "kur_farki", "fieldtype": "Currency", "label": _("Kur Farkı"), "options": "currency", "width": 140},
	]
	data = []
	company = filters["company"]
	to_date = filters.get("to_date", nowdate())

	# Dövizli hesapları bul (currency != TRY)
	accounts = frappe.db.sql(
		"""
		SELECT name, account_number, account_name, account_currency
		FROM `tabAccount`
		WHERE company = %s AND is_group = 0
			AND account_currency != 'TRY' AND account_currency != ''
		ORDER BY CAST(REPLACE(account_number, '.', '') AS UNSIGNED)
		""", (company,), as_dict=True)

	total_kur_farki = 0.0
	for acc in accounts:
		# Döviz bakiyesini al
		balance = frappe.db.sql(
			"""SELECT SUM(debit - credit) FROM `tabGL Entry`
			WHERE account = %s AND company = %s AND posting_date <= %s AND is_cancelled = 0""",
			(acc.name, company, to_date))
		doviz_bakiye = flt(balance[0][0]) if balance and balance[0][0] else 0

		if abs(doviz_bakiye) < 0.01:
			continue

		# Tarihi kur (hareketli ortalama)
		tarihi_kur = get_weighted_avg_rate(acc.name, company, to_date)

		# Değerleme kuru (MB döviz alış/satış kuru)
		degerleme_kuru = frappe.db.get_value("Currency Exchange",
			{"from_currency": acc.account_currency, "to_currency": "TRY", "date": ("<=", to_date)},
			"exchange_rate", order_by="date desc")

		if not degerleme_kuru:
			degerleme_kuru = tarihi_kur or 1.0

		tl_tarihi = doviz_bakiye * (tarihi_kur or degerleme_kuru)
		tl_degerleme = doviz_bakiye * degerleme_kuru
		kur_farki = tl_degerleme - tl_tarihi

		if abs(kur_farki) < 0.01:
			continue

		total_kur_farki += kur_farki

		data.append({
			"hesap_kodu": acc.account_number or "",
			"hesap_adi": acc.account_name,
			"doviz_cinsi": acc.account_currency,
			"doviz_bakiye": flt(doviz_bakiye, 2),
			"tarihi_kur": flt(tarihi_kur or degerleme_kuru, 4),
			"degerleme_kuru": flt(degerleme_kuru, 4),
			"tl_karsilik_tarihi": flt(tl_tarihi, 2),
			"tl_karsilik_degerleme": flt(tl_degerleme, 2),
			"kur_farki": flt(kur_farki, 2),
			"indent": 0,
		})

	# Toplam
	if data:
		data.append({
			"hesap_kodu": "", "hesap_adi": _("TOPLAM KUR FARKI"),
			"doviz_cinsi": "", "doviz_bakiye": "", "tarihi_kur": "", "degerleme_kuru": "",
			"tl_karsilik_tarihi": "", "tl_karsilik_degerleme": "",
			"kur_farki": flt(total_kur_farki, 2),
			"indent": 0, "is_group": True, "bold": True,
		})

	# Özet
	ozet = []
	if total_kur_farki > 0:
		ozet.append({"label": _("Kambiyo Kârı (646)"), "value": flt(total_kur_farki, 2), "indicator": "Green"})
	else:
		ozet.append({"label": _("Kambiyo Zararı (656)"), "value": flt(-total_kur_farki, 2), "indicator": "Red"})

	return columns, data, None, None, ozet


def get_weighted_avg_rate(account, company, to_date):
	"""Hareketli ağırlıklı ortalama kur."""
	result = frappe.db.sql(
		"""SELECT SUM(debit_in_account_currency) + SUM(credit_in_account_currency) AS doviz,
			SUM(debit) + SUM(credit) AS tl
		FROM `tabGL Entry`
		WHERE account = %s AND company = %s AND posting_date <= %s AND is_cancelled = 0""",
		(account, company, to_date))
	if result and result[0][0] and result[0][1]:
		doviz = flt(result[0][0])
		tl = flt(result[0][1])
		return tl / doviz if doviz != 0 else 0
	return 0


# ===================== 4.2 - YENİDEN DEĞERLEME (VUK Geçici 31 / Mük 298) =====================

def tr_yeniden_degerleme_execute(filters=None):
	"""VUK Geçici 31 ve Mükerrer 298: Duran varlıkların yeniden değerlemesi."""
	columns = [
		{"fieldname": "varlik_kodu", "fieldtype": "Data", "label": _("Varlık Kodu"), "width": 100},
		{"fieldname": "varlik_adi", "fieldtype": "Data", "label": _("Varlık Adı"), "width": 200},
		{"fieldname": "alis_tarihi", "fieldtype": "Date", "label": _("Alış Tarihi"), "width": 100},
		{"fieldname": "maliyet_bedeli", "fieldtype": "Currency", "label": _("Maliyet Bedeli"), "options": "currency", "width": 140},
		{"fieldname": "birikmis_amortisman", "fieldtype": "Currency", "label": _("Birikmiş Amortisman"), "options": "currency", "width": 150},
		{"fieldname": "net_defter_degeri", "fieldtype": "Currency", "label": _("Net Defter Değeri"), "options": "currency", "width": 150},
		{"fieldname": "uye_fiyat_endeksi", "fieldtype": "Float", "label": _("ÜFE Endeks"), "width": 100},
		{"fieldname": "yeniden_degerlenmis", "fieldtype": "Currency", "label": _("Yeniden Değerlenmiş"), "options": "currency", "width": 160},
		{"fieldname": "deger_artisi", "fieldtype": "Currency", "label": _("Değer Artışı"), "options": "currency", "width": 140},
	]
	data = []
	company = filters["company"]
	to_date = filters.get("to_date", nowdate())

	# Asset doctype'ından duran varlıkları al
	assets = frappe.db.sql(
		"""
		SELECT name, asset_name, purchase_date, gross_purchase_amount,
			asset_category, asset_owner
		FROM `tabAsset`
		WHERE company = %s AND docstatus = 1
			AND status != 'Sold' AND status != 'Scrapped'
		ORDER BY purchase_date
		""", (company,), as_dict=True)

	for asset in assets:
		# Birikmiş amortisman
		depr = frappe.db.sql(
			"""SELECT SUM(depreciation_amount) FROM `tabDepreciation Schedule`
			WHERE parent = %s AND docstatus = 1 AND schedule_date <= %s""",
			(asset.name, to_date))
		birikmis = flt(depr[0][0]) if depr and depr[0][0] else 0

		maliyet = flt(asset.gross_purchase_amount)
		net_defter = maliyet - birikmis

		if net_defter <= 0:
			continue

		# ÜFE endeks oranı (basitleştirilmiş: %50 varsayım)
		# Gerçek implementasyonda TÜİK API'den çekilmeli
		uye_orani = flt(filters.get("uye_orani", 1.50))
		yeniden_deger = net_defter * uye_orani
		deger_artisi = yeniden_deger - net_defter

		data.append({
			"varlik_kodu": asset.name,
			"varlik_adi": asset.asset_name,
			"alis_tarihi": asset.purchase_date,
			"maliyet_bedeli": maliyet,
			"birikmis_amortisman": birikmis,
			"net_defter_degeri": net_defter,
			"uye_fiyat_endeksi": uye_orani,
			"yeniden_degerlenmis": flt(yeniden_deger, 2),
			"deger_artisi": flt(deger_artisi, 2),
			"indent": 0,
		})

	if data:
		toplam = sum(d["deger_artisi"] for d in data)
		data.append({
			"varlik_kodu": "", "varlik_adi": _("TOPLAM DEĞER ARTIŞI"),
			"deger_artisi": flt(toplam, 2),
			"indent": 0, "is_group": True, "bold": True,
		})

	return columns, data


# ===================== 4.3 - ADAT HESAPLAMA =====================

def tr_adat_execute(filters=None):
	"""Şirket ortağı cari hesaplarına adat (faiz) hesaplama."""
	columns = [
		{"fieldname": "ortak_adi", "fieldtype": "Data", "label": _("Ortak Adı"), "width": 200},
		{"fieldname": "bakiye_turu", "fieldtype": "Data", "label": _("Bakiye Türü"), "width": 100},
		{"fieldname": "ortalama_bakiye", "fieldtype": "Currency", "label": _("Ortalama Bakiye"), "options": "currency", "width": 150},
		{"fieldname": "gun_sayisi", "fieldtype": "Int", "label": _("Gün"), "width": 60},
		{"fieldname": "faiz_orani", "fieldtype": "Percent", "label": _("Faiz Oranı (%)"), "width": 100},
		{"fieldname": "adat_tutari", "fieldtype": "Currency", "label": _("Adat Tutarı"), "options": "currency", "width": 140},
	]
	data = []
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]

	# Ortak cari hesapları (331/431 - Ortaklara Borçlar, 131/231 - Ortaklardan Alacaklar)
	ortak_hesaplar = frappe.db.sql(
		"""SELECT name, account_number, account_name FROM `tabAccount`
		WHERE company = %s AND is_group = 0
		AND (account_number LIKE '131%%' OR account_number LIKE '231%%'
			OR account_number LIKE '331%%' OR account_number LIKE '431%%')""",
		(company,), as_dict=True)

	for hesap in ortak_hesaplar:
		# Ortalama bakiye
		result = frappe.db.sql(
			"""SELECT SUM(debit - credit) FROM `tabGL Entry`
			WHERE account = %s AND company = %s AND posting_date BETWEEN %s AND %s AND is_cancelled = 0""",
			(hesap.name, company, from_date, to_date))
		bakiye = flt(result[0][0]) if result and result[0][0] else 0

		if abs(bakiye) < 0.01:
			continue

		from datetime import datetime
		gun = (getdate(to_date) - getdate(from_date)).days or 1

		# TCMB avans faiz oranı (varsayılan %15)
		faiz_orani = flt(filters.get("faiz_orani", 15.0))

		# Adat = Bakiye * Gün * Faiz / 36500
		adat = abs(bakiye) * gun * faiz_orani / 36500

		bakiye_turu = _("Borç") if bakiye > 0 else _("Alacak")

		data.append({
			"ortak_adi": hesap.account_name,
			"bakiye_turu": bakiye_turu,
			"ortalama_bakiye": flt(abs(bakiye), 2),
			"gun_sayisi": gun,
			"faiz_orani": faiz_orani,
			"adat_tutari": flt(adat, 2),
			"indent": 0,
		})

	return columns, data


# ===================== 4.4 - DAMGA VERGİSİ =====================

def tr_damga_vergisi_execute(filters=None):
	"""Sözleşme, fatura vb. üzerinden hesaplanan damga vergisi özeti."""
	columns = [
		{"fieldname": "belge_turu", "fieldtype": "Data", "label": _("Belge Türü"), "width": 180},
		{"fieldname": "belge_sayisi", "fieldtype": "Int", "label": _("Belge Sayısı"), "width": 100},
		{"fieldname": "toplam_tutar", "fieldtype": "Currency", "label": _("Toplam Tutar"), "options": "currency", "width": 150},
		{"fieldname": "damga_orani", "fieldtype": "Percent", "label": _("Damga Oranı (‰)"), "width": 110},
		{"fieldname": "damga_vergisi", "fieldtype": "Currency", "label": _("Damga Vergisi"), "options": "currency", "width": 140},
	]
	data = []
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]

	# Sözleşmeler için binde 9.48
	contracts = frappe.db.sql(
		"""SELECT COUNT(*) AS cnt, SUM(contract_value) AS total
		FROM `tabContract` WHERE company = %s AND docstatus = 1
		AND contract_date BETWEEN %s AND %s""",
		(company, from_date, to_date), as_dict=True)

	if contracts and contracts[0].cnt:
		cnt = contracts[0].cnt
		total = flt(contracts[0].total) or 0
		oran = 9.48  # Binde 9.48
		vergi = total * oran / 1000
		data.append({"belge_turu": _("Sözleşmeler"), "belge_sayisi": cnt, "toplam_tutar": total, "damga_orani": oran, "damga_vergisi": flt(vergi, 2)})

	# Faturalar için (KDV hariç toplam)
	invoices = frappe.db.sql(
		"""SELECT COUNT(*) AS cnt, SUM(net_total) AS total
		FROM `tabSales Invoice` WHERE company = %s AND docstatus = 1
		AND posting_date BETWEEN %s AND %s""",
		(company, from_date, to_date), as_dict=True)

	if invoices and invoices[0].cnt:
		cnt = invoices[0].cnt
		total = flt(invoices[0].total) or 0
		oran = 1.89  # Maktu + nispi (basit)
		vergi = cnt * 0.50 + total * 0.00189
		data.append({"belge_turu": _("Faturalar"), "belge_sayisi": cnt, "toplam_tutar": total, "damga_orani": 1.89, "damga_vergisi": flt(vergi, 2)})

	if data:
		toplam = sum(d["damga_vergisi"] for d in data)
		data.append({"belge_turu": _("TOPLAM"), "belge_sayisi": "", "toplam_tutar": "", "damga_orani": "", "damga_vergisi": flt(toplam, 2), "indent": 0, "is_group": True})

	return columns, data


# ===================== 4.5 - E-BERABERLİK (BA/BS Mutabakat) =====================

def tr_eberaberlik_execute(filters=None):
	"""BA ve BS formları arasındaki mutabakat kontrolü."""
	columns = [
		{"fieldname": "vergi_no", "fieldtype": "Data", "label": _("Vergi No"), "width": 120},
		{"fieldname": "karsi_taraf", "fieldtype": "Data", "label": _("Karşı Taraf"), "width": 200},
		{"fieldname": "bizim_alim", "fieldtype": "Currency", "label": _("Bizim Alım (BA)"), "options": "currency", "width": 150},
		{"fieldname": "karsi_satis", "fieldtype": "Currency", "label": _("Karşı Satış (BS)"), "options": "currency", "width": 150},
		{"fieldname": "fark", "fieldtype": "Currency", "label": _("Fark"), "options": "currency", "width": 140},
		{"fieldname": "durum", "fieldtype": "Data", "label": _("Durum"), "width": 100},
	]
	data = []
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]
	limit = flt(filters.get("limit_tutar", 5000))

	# BA: Bizim alımlarımız
	alimlar = frappe.db.sql(
		"""SELECT sup.tax_id, sup.supplier_name, SUM(pi.grand_total) AS total
		FROM `tabPurchase Invoice` pi INNER JOIN `tabSupplier` sup ON sup.name = pi.supplier
		WHERE pi.company = %s AND pi.docstatus = 1
		AND pi.posting_date BETWEEN %s AND %s AND pi.grand_total >= %s
		GROUP BY sup.tax_id, sup.supplier_name""",
		(company, from_date, to_date, limit), as_dict=True)

	# BS: Bizim satışlarımız (aynı vergi numarası için)
	satislar = {s.tax_id: (s.customer_name, s.total) for s in frappe.db.sql(
		"""SELECT cust.tax_id, cust.customer_name, SUM(si.grand_total) AS total
		FROM `tabSales Invoice` si INNER JOIN `tabCustomer` cust ON cust.name = si.customer
		WHERE si.company = %s AND si.docstatus = 1
		AND si.posting_date BETWEEN %s AND %s AND si.grand_total >= %s
		GROUP BY cust.tax_id, cust.customer_name""",
		(company, from_date, to_date, limit), as_dict=True)}

	# Tüm benzersiz vergi numaralarını birleştir
	all_tax_ids = set(d.vergi_no for d in alimlar) | set(satislar.keys())

	for tax_id in all_tax_ids:
		bizim_alim = 0.0
		karsi_satis = 0.0

		for a in alimlar:
			if a.vergi_no == tax_id:
				bizim_alim = flt(a.toplam)
				break

		if tax_id in satislar:
			karsi_satis = flt(satislar[tax_id][1])

		if bizim_alim == 0 and karsi_satis == 0:
			continue

		fark = bizim_alim - karsi_satis
		tolerans = 100  # 100 TL tolerans
		durum = _("Mutabık") if abs(fark) <= tolerans else _("Fark Var")

		ad = (next((a.satici_adi for a in alimlar if a.vergi_no == tax_id), None) or
			(satislar.get(tax_id, ("",))[0]))

		data.append({
			"vergi_no": tax_id or "", "karsi_taraf": ad,
			"bizim_alim": bizim_alim, "karsi_satis": karsi_satis,
			"fark": flt(fark, 2), "durum": durum,
			"indent": 0,
		})

	return columns, data
