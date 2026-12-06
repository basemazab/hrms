# Copyright (c) 2026, Basem Azab and contributors
# License: GNU General Public License v3. See license.txt

import itertools
import unittest

from hrms.regional.egypt.rules import (
	GRATUITY_RULES,
	calculate_gratuity,
	gratuity_amount,
)

FIXED_TERM = "Egypt - Fixed Term Contract Terminated by the Employer"
ECONOMIC = "Egypt - Termination for Economic Reasons"
BEYOND_AGE = "Egypt - Service Beyond Retirement Age"


class EgyptGratuityRulesTest(unittest.TestCase):
	"""The figures come from Labour Law No. 14 of 2025, so they are asserted
	against months of wage read from the articles, not against the slab walk."""

	def test_fixed_term_contract_ended_by_the_employer_pays_one_month_per_year(self):
		# Article 154: one month of wage for every year of service.
		self.assertEqual(calculate_gratuity(FIXED_TERM, 8, 15000), 8 * 15000)

	def test_economic_termination_pays_a_month_then_a_month_and_a_half(self):
		# Article 241: one month for each of the first five years, one and a half
		# months for every later year. 5 * 1 + 3 * 1.5 = 9.5 months.
		months = 5 * 1 + 3 * 1.5
		self.assertEqual(calculate_gratuity(ECONOMIC, 8, 15000), months * 15000)

	def test_service_beyond_retirement_age_pays_half_a_month_then_a_month(self):
		# Article 172: half a month for each of the first five years, one month for
		# every later year. 5 * 0.5 + 3 * 1 = 5.5 months.
		months = 5 * 0.5 + 3 * 1
		self.assertEqual(calculate_gratuity(BEYOND_AGE, 8, 15000), months * 15000)

	def test_service_inside_the_first_tier_only_uses_that_tier(self):
		self.assertEqual(calculate_gratuity(ECONOMIC, 3, 10000), 3 * 10000)
		self.assertEqual(calculate_gratuity(BEYOND_AGE, 5, 10000), 2.5 * 10000)

	def test_a_fraction_of_a_year_is_paid_in_proportion(self):
		self.assertEqual(calculate_gratuity(FIXED_TERM, 2.5, 8000), 2.5 * 8000)

	def test_no_service_no_gratuity(self):
		self.assertEqual(calculate_gratuity(FIXED_TERM, 0, 15000), 0)
		self.assertEqual(calculate_gratuity(ECONOMIC, 0, 15000), 0)

	def test_an_unknown_rule_name_is_refused(self):
		with self.assertRaises(ValueError):
			calculate_gratuity("Egypt - Made Up Rule", 5, 10000)

	def test_negative_inputs_are_refused(self):
		with self.assertRaises(ValueError):
			gratuity_amount(GRATUITY_RULES[0]["gratuity_rule_slabs"], -1, 10000)
		with self.assertRaises(ValueError):
			gratuity_amount(GRATUITY_RULES[0]["gratuity_rule_slabs"], 5, -1)


class EgyptGratuityRuleShapeTest(unittest.TestCase):
	"""Every rule has to be insertable as a `Gratuity Rule` document, or the
	country setup fails on a real site."""

	required_fields = (
		"doctype",
		"name",
		"calculate_gratuity_amount_based_on",
		"work_experience_calculation_function",
		"total_working_days_per_year",
		"applicable_earnings_component",
		"gratuity_rule_slabs",
	)

	def test_rule_names_are_unique(self):
		names = [rule["name"] for rule in GRATUITY_RULES]
		self.assertEqual(len(names), len(set(names)))

	def test_each_rule_carries_the_fields_the_doctype_needs(self):
		for rule in GRATUITY_RULES:
			for field in self.required_fields:
				self.assertIn(field, rule, f"{rule['name']} is missing {field}")
			self.assertEqual(rule["doctype"], "Gratuity Rule")
			self.assertTrue(rule["applicable_earnings_component"])
			self.assertEqual(
				rule["calculate_gratuity_amount_based_on"],
				"Sum of all previous slabs",
				"the tiered rates only add up with the sum method",
			)

	def test_slabs_start_at_zero_and_never_overlap(self):
		for rule in GRATUITY_RULES:
			slabs = rule["gratuity_rule_slabs"]
			self.assertEqual(slabs[0]["from_year"], 0, rule["name"])

			for slab in slabs:
				self.assertGreater(slab["fraction_of_applicable_earnings"], 0, rule["name"])
				if slab["to_year"]:
					self.assertGreater(slab["to_year"], slab["from_year"], rule["name"])

			for previous, current in itertools.pairwise(slabs):
				self.assertEqual(
					current["from_year"],
					previous["to_year"],
					f"{rule['name']}: slab from {previous['from_year']} to "
					f"{previous['to_year']} is followed by one starting at {current['from_year']}",
				)

	def test_only_the_last_slab_is_open_ended(self):
		for rule in GRATUITY_RULES:
			open_ended = [slab for slab in rule["gratuity_rule_slabs"] if slab["to_year"] == 0]
			self.assertLessEqual(len(open_ended), 1, rule["name"])
			if open_ended:
				self.assertIs(open_ended[0], rule["gratuity_rule_slabs"][-1], rule["name"])
