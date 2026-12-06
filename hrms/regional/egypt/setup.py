# Copyright (c) 2026, Basem Azab and contributors
# License: GNU General Public License v3. See license.txt

import frappe

from hrms.regional.egypt.rules import GRATUITY_RULES


def setup():
	create_gratuity_rules()


def create_gratuity_rules():
	"""Create the Egyptian gratuity rules once, so a company set up on Egypt has
	the three statutory rates instead of an empty list."""
	for rule in GRATUITY_RULES:
		doc = frappe.get_doc(rule)
		# On a fresh install the regional setup runs before the salary component
		# fixtures, so "Basic" may not exist yet and the link cannot be checked.
		doc.flags.ignore_links = True
		doc.insert(ignore_if_duplicate=True, ignore_permissions=True, ignore_mandatory=True)
