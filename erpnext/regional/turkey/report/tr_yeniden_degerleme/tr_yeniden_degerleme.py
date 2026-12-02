import frappe, os

def execute(filters=None):
	base = os.path.dirname(__file__)
	parent = os.path.join(os.path.dirname(base), "tr_faz4_raporlar", "tr_faz4_raporlar.py")
	spec = frappe._import_file_as_module("tr_faz4_raporlar", parent)
	return spec.tr_yeniden_degerleme_execute(filters)
