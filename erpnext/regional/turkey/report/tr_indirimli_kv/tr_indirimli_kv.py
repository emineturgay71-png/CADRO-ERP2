import frappe, os
def execute(filters=None):
	base = os.path.dirname(__file__)
	parent = os.path.join(os.path.dirname(base), "tr_faz5_raporlar", "tr_faz5_raporlar.py")
	spec = frappe._import_file_as_module("tr_faz5_raporlar", parent)
	return spec.tr_indirimli_kv_execute(filters)
