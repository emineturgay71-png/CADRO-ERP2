# Copyright (c) 2026, CADRO Teknoloji
"""GİB E-Belge Ayarları doctype."""

import frappe
from frappe.model.document import Document


class GIBEBelgeSettings(Document):
	"""GİB e-Fatura/e-Arşiv entegrasyon ayarları."""

	# begin: auto-generated types
	from typing import TYPE_CHECKING
	if TYPE_CHECKING:
		from frappe.types import DF
		adaptor_type: DF.Literal["GIB", "Parasut", "Logo", "Uyumsoft"]
		api_key: DF.Data | None
		api_secret: DF.Password | None
		company: DF.Link
		company_tax_id: DF.Data | None
		entegrator_vkn: DF.Data | None
		etiket: DF.Data | None
		id: DF.Data
		is_e_arsiv: DF.Check
		last_sync: DF.DateTime | None
		mali_muhur_password: DF.Password | None
		mali_muhur_path: DF.Data | None
		production_mode: DF.Check
		provider_api_key: DF.Password | None
		provider_api_url: DF.Data | None
		test_credentials: DF.Check
		total_errors: DF.Int
		total_sent: DF.Int
		webservis_kullanici: DF.Data | None
		webservis_sifre: DF.Password | None
	# end: auto-generated types
