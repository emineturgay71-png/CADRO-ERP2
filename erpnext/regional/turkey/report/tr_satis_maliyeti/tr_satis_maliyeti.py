# Copyright (c) 2026, CADRO Teknoloji
import frappe, json, os

def execute(filters=None):
	base = os.path.dirname(__file__)
	parent = os.path.join(os.path.dirname(base), "tr_diger_tablolar", "tr_diger_tablolar.py")
	spec = frappe._import_file_as_module("tr_diger_tablolar", parent)
	return spec.tr_satis_maliyeti_execute(filters)
