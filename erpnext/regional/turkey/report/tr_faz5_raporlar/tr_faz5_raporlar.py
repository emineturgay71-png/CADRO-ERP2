# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Faz 5 Raporları: 7/A-7/B Maliyet, İndirimli Kurumlar Vergisi, Kesin Mizan."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, getdate, cint


# ===================== 5.1 - 7/A / 7/B MALİYET SEÇENEĞİ ANALİZİ =====================

def tr_7ab_maliyet_execute(filters=None):
	"""TDHP 7/A ve 7/B maliyet hesaplarının dönem karşılaştırması.

	7/A (Fonksiyonel): Giderler defter-i kebirde fonksiyon bazında izlenir.
	7/B (Çeşit Esasına Göre): Giderler çeşit bazında doğrudan gelir tablosuna yansır.
	"""
	columns = [
		{"fieldname": "hesap_kodu", "fieldtype": "Data", "label": _("Hesap Kodu"), "width": 100},
		{"fieldname": "hesap_adi", "fieldtype": "Data", "label": _("Hesap / Maliyet Unsuru"), "width": 260},
		{"fieldname": "onceki_donem", "fieldtype": "Currency", "label": _("Önceki Dönem"), "options": "currency", "width": 150},
		{"fieldname": "cari_donem", "fieldtype": "Currency", "label": _("Cari Dönem"), "options": "currency", "width": 150},
		{"fieldname": "degisim", "fieldtype": "Currency", "label": _("Değişim"), "options": "currency", "width": 140},
	]
	data = []
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]
	secenek = filters.get("maliyet_secenegi", "7/A")

	from datetime import timedelta
	from_dt = getdate(from_date)
	to_dt = getdate(to_date)
	prev_from = (from_dt - timedelta(days=366)).strftime("%Y-%m-%d")
	prev_to = (to_dt - timedelta(days=366)).strftime("%Y-%m-%d")

	# 7/A: Fonksiyonel gider hesapları (71-79)
	if secenek == "7/A":
		groups = [
			("71", _("Araştırma ve Geliştirme Giderleri")),
			("72", _("Pazarlama, Satış ve Dağıtım Giderleri")),
			("73", _("Genel Yönetim Giderleri")),
			("74", _("Finansman Giderleri")),
			("75", _("Üretim Giderleri")),
			("76", _("Çalışmayan Kısım Giderleri")),
		]
	# 7/B: Çeşit esasına göre gider hesapları (79)
	else:
		groups = [
			("790", _("İlk Madde ve Malzeme Giderleri")),
			("791", _("İşçi Ücret ve Giderleri")),
			("792", _("Memur Ücret ve Giderleri")),
			("793", _("Dışarıdan Sağlanan Fayda ve Hizmetler")),
			("794", _("Çeşitli Giderler")),
			("795", _("Vergi, Resim ve Harçlar")),
			("796", _("Amortismanlar ve Tükenme Payları")),
			("797", _("Finansman Giderleri")),
		]

	total_current = 0.0
	total_prev = 0.0

	for kod, ad in groups:
		current = _get_period_net_strict(company, from_date, to_date, f"{kod}%")
		previous = _get_period_net_strict(company, prev_from, prev_to, f"{kod}%")

		if current == 0 and previous == 0:
			continue

		degisim = current - previous
		total_current += current
		total_prev += previous

		data.append({
			"hesap_kodu": kod, "hesap_adi": ad,
			"onceki_donem": flt(abs(previous), 2),
			"cari_donem": flt(abs(current), 2),
			"degisim": flt(degisim, 2),
			"indent": 0,
		})

		# Alt hesapları göster
		subs = frappe.db.sql(
			"""SELECT account_number, account_name,
				(SELECT SUM(credit-debit) FROM `tabGL Entry` WHERE account=a.name
				 AND company=%s AND posting_date BETWEEN %s AND %s AND is_cancelled=0) AS cur,
				(SELECT SUM(credit-debit) FROM `tabGL Entry` WHERE account=a.name
				 AND company=%s AND posting_date BETWEEN %s AND %s AND is_cancelled=0) AS prev
			FROM `tabAccount` a WHERE a.company=%s AND a.is_group=0
			AND a.account_number LIKE %s ORDER BY a.account_number""",
			(company, from_date, to_date, company, prev_from, prev_to, company, f"{kod}%"),
			as_dict=True)

		for sub in subs:
			cur = flt(sub.cur) or 0
			prv = flt(sub.prev) or 0
			if cur == 0 and prv == 0:
				continue
			data.append({
				"hesap_kodu": sub.account_number or "",
				"hesap_adi": sub.account_name or "",
				"onceki_donem": flt(abs(prv), 2),
				"cari_donem": flt(abs(cur), 2),
				"degisim": flt(cur - prv, 2),
				"indent": 1,
			})

	if data:
		data.append({
			"hesap_kodu": "", "hesap_adi": _("TOPLAM"),
			"onceki_donem": flt(abs(total_prev), 2),
			"cari_donem": flt(abs(total_current), 2),
			"degisim": flt(total_current - total_prev, 2),
			"indent": 0, "is_group": True, "bold": True,
		})

	return columns, data


# ===================== 5.2 - İNDİRİMLİ KURUMLAR VERGİSİ =====================

def tr_indirimli_kv_execute(filters=None):
	"""Yatırım teşvik belgesi kapsamında indirimli kurumlar vergisi hesaplama."""
	columns = [
		{"fieldname": "kalem", "fieldtype": "Data", "label": _("Kalem"), "width": 300},
		{"fieldname": "tutar", "fieldtype": "Currency", "label": _("Tutar"), "options": "currency", "width": 180},
	]
	data = []
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]

	# Dönem kârı (6xx gelir - gider)
	gelir = _get_period_net_strict(company, from_date, to_date, "60%") + \
		_get_period_net_strict(company, from_date, to_date, "64%")
	gider = _get_period_net_strict(company, from_date, to_date, "62%") + \
		_get_period_net_strict(company, from_date, to_date, "63%") + \
		_get_period_net_strict(company, from_date, to_date, "65%") + \
		_get_period_net_strict(company, from_date, to_date, "66%")

	ticari_kar = gelir - abs(gider)
	vergi_orani = flt(filters.get("vergi_orani", 25.0))
	indirim_orani = flt(filters.get("indirim_orani", 55.0))
	yatirim_tutari = flt(filters.get("yatirim_tutari", 0))
	katki_orani = flt(filters.get("katki_orani", 30.0))

	# Normal KV
	normal_kv = ticari_kar * (vergi_orani / 100.0) if ticari_kar > 0 else 0

	# İndirimli KV = Normal KV - (Normal KV * İndirim Oranı)
	indirim_tutari = normal_kv * (indirim_orani / 100.0)
	indirimli_kv = normal_kv - indirim_tutari

	# Yatırıma katkı tutarı (toplam)
	yatirim_katki = yatirim_tutari * (katki_orani / 100.0)
	# Bu dönem kullanılan katkı
	kullanilan_katki = min(normal_kv * (indirim_orani / 100.0), yatirim_katki)
	kalan_katki = max(yatirim_katki - kullanilan_katki, 0)

	data.extend([
		{"kalem": _("Ticari Kâr"), "tutar": flt(ticari_kar, 2), "indent": 0},
		{"kalem": _(f"Normal KV (%{vergi_orani})"), "tutar": flt(normal_kv, 2), "indent": 0},
		{"kalem": _(f"İndirim Tutarı (%{indirim_orani})"), "tutar": flt(-indirim_tutari, 2), "indent": 1},
		{"kalem": _("İNDİRİMLİ KURUMLAR VERGİSİ"), "tutar": flt(indirimli_kv, 2), "indent": 0, "is_group": True, "bold": True},
		{"kalem": "", "tutar": "", "indent": 0},
		{"kalem": _("Toplam Yatırıma Katkı Tutarı"), "tutar": flt(yatirim_katki, 2), "indent": 0},
		{"kalem": _("Bu Dönem Kullanılan"), "tutar": flt(kullanilan_katki, 2), "indent": 1},
		{"kalem": _("Kalan Yatırıma Katkı"), "tutar": flt(kalan_katki, 2), "indent": 1},
	])

	return columns, data


# ===================== 5.3 - KESİN MİZAN =====================

def tr_kesin_mizan_execute(filters=None):
	"""Yıl sonu kesin mizan: Tüm hesapların dönem başı, hareket ve dönem sonu bakiyeleri."""
	columns = [
		{"fieldname": "hesap_kodu", "fieldtype": "Data", "label": _("Kod"), "width": 90},
		{"fieldname": "hesap_adi", "fieldtype": "Data", "label": _("Hesap Adı"), "width": 220},
		{"fieldname": "acilis_borc", "fieldtype": "Currency", "label": _("Açılış Borç"), "options": "currency", "width": 130},
		{"fieldname": "acilis_alacak", "fieldtype": "Currency", "label": _("Açılış Alacak"), "options": "currency", "width": 130},
		{"fieldname": "donem_borc", "fieldtype": "Currency", "label": _("Dönem Borç"), "options": "currency", "width": 130},
		{"fieldname": "donem_alacak", "fieldtype": "Currency", "label": _("Dönem Alacak"), "options": "currency", "width": 130},
		{"fieldname": "kapanis_borc", "fieldtype": "Currency", "label": _("Kapanış Borç"), "options": "currency", "width": 130},
		{"fieldname": "kapanis_alacak", "fieldtype": "Currency", "label": _("Kapanış Alacak"), "options": "currency", "width": 130},
	]

	data = []
	company = filters["company"]
	from_date = filters["from_date"]
	to_date = filters["to_date"]

	accounts = frappe.db.sql(
		"""SELECT name, account_number, account_name, is_group, root_type
		FROM `tabAccount` WHERE company = %s
		ORDER BY CAST(REPLACE(IFNULL(account_number,'999999'),'.','') AS UNSIGNED)""",
		(company,), as_dict=True)

	total_acilis_borc = total_acilis_alacak = 0.0
	total_donem_borc = total_donem_alacak = 0.0
	total_kapanis_borc = total_kapanis_alacak = 0.0

	for acc in accounts:
		# Açılış bakiyesi (from_date öncesi)
		opening = frappe.db.sql(
			"""SELECT SUM(debit), SUM(credit) FROM `tabGL Entry`
			WHERE account=%s AND company=%s AND posting_date < %s AND is_cancelled=0""",
			(acc.name, company, from_date))
		acilis_borc = flt(opening[0][0]) if opening else 0
		acilis_alacak = flt(opening[0][1]) if opening else 0

		# Dönem hareketleri
		period = frappe.db.sql(
			"""SELECT SUM(debit), SUM(credit) FROM `tabGL Entry`
			WHERE account=%s AND company=%s AND posting_date BETWEEN %s AND %s AND is_cancelled=0""",
			(acc.name, company, from_date, to_date))
		donem_borc = flt(period[0][0]) if period else 0
		donem_alacak = flt(period[0][1]) if period else 0

		# Kapanış = Açılış + Dönem
		kapanis_borc = acilis_borc + donem_borc
		kapanis_alacak = acilis_alacak + donem_alacak

		if acilis_borc == 0 and acilis_alacak == 0 and donem_borc == 0 and donem_alacak == 0:
			continue

		total_acilis_borc += acilis_borc
		total_acilis_alacak += acilis_alacak
		total_donem_borc += donem_borc
		total_donem_alacak += donem_alacak
		total_kapanis_borc += kapanis_borc
		total_kapanis_alacak += kapanis_alacak

		data.append({
			"hesap_kodu": acc.account_number or "",
			"hesap_adi": acc.account_name,
			"acilis_borc": flt(acilis_borc, 2) or "",
			"acilis_alacak": flt(acilis_alacak, 2) or "",
			"donem_borc": flt(donem_borc, 2) or "",
			"donem_alacak": flt(donem_alacak, 2) or "",
			"kapanis_borc": flt(kapanis_borc, 2) or "",
			"kapanis_alacak": flt(kapanis_alacak, 2) or "",
			"indent": 0,
		})

	# Genel toplam
	data.append({
		"hesap_kodu": "", "hesap_adi": _("GENEL TOPLAM"),
		"acilis_borc": flt(total_acilis_borc, 2), "acilis_alacak": flt(total_acilis_alacak, 2),
		"donem_borc": flt(total_donem_borc, 2), "donem_alacak": flt(total_donem_alacak, 2),
		"kapanis_borc": flt(total_kapanis_borc, 2), "kapanis_alacak": flt(total_kapanis_alacak, 2),
		"indent": 0, "is_group": True, "bold": True,
	})

	return columns, data


# ===================== YARDIMCI FONKSİYONLAR =====================

def _get_period_net_strict(company, from_date, to_date, code_like):
	result = frappe.db.sql(
		"""SELECT SUM(gle.credit - gle.debit)
		FROM `tabGL Entry` gle
		INNER JOIN `tabAccount` acc ON acc.name = gle.account AND acc.company = %s
		WHERE gle.company = %s AND gle.posting_date BETWEEN %s AND %s
		AND gle.is_cancelled = 0 AND acc.account_number LIKE %s""",
		(company, company, from_date, to_date, code_like),
	)
	return flt(result[0][0]) if result and result[0][0] else 0.0
