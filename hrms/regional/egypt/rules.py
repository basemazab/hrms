# Copyright (c) 2026, Basem Azab and contributors
# License: GNU General Public License v3. See license.txt

"""Egyptian end-of-service gratuity, expressed as `Gratuity Rule` documents.

Labour Law No. 14 of 2025 replaced Law No. 12 of 2003 on 1 September 2025 and
does not give a single gratuity for every termination: the rate depends on how
the service ended, and old-age insurance is meant to cover the ordinary case.
Three rates are statutory:

* Article 154 - a fixed-term contract ended by the employer: one month of wage
  for every year of service.
* Article 241 - termination for economic reasons: one month for each of the
  first five years and one and a half months for every later year.
* Article 172 - service beyond the age of 60 where no social insurance rights
  cover that period: half a month for each of the first five years and one month
  for every later year.

Every rule uses the "Sum of all previous slabs" method, so the tiers add up the
way the articles read instead of picking one rate for the whole service.

This module imports nothing, on purpose: the statutory figures can be checked
without a site. See test_egypt_rules.py.
"""

# The salary component the gratuity is calculated on. "Basic" is the component
# Frappe HR creates on every site, so a fresh Egypt company gets a usable rule.
APPLICABLE_EARNINGS_COMPONENT = "Basic"

GRATUITY_RULES: list[dict] = [
	{
		"doctype": "Gratuity Rule",
		"name": "Egypt - Fixed Term Contract Terminated by the Employer",
		"calculate_gratuity_amount_based_on": "Sum of all previous slabs",
		"work_experience_calculation_function": "Take Exact Completed Years",
		"total_working_days_per_year": 365,
		"minimum_year_for_gratuity": 0,
		"applicable_earnings_component": [{"salary_component": APPLICABLE_EARNINGS_COMPONENT}],
		"gratuity_rule_slabs": [
			{"from_year": 0, "to_year": 0, "fraction_of_applicable_earnings": 1},
		],
	},
	{
		"doctype": "Gratuity Rule",
		"name": "Egypt - Termination for Economic Reasons",
		"calculate_gratuity_amount_based_on": "Sum of all previous slabs",
		"work_experience_calculation_function": "Take Exact Completed Years",
		"total_working_days_per_year": 365,
		"minimum_year_for_gratuity": 0,
		"applicable_earnings_component": [{"salary_component": APPLICABLE_EARNINGS_COMPONENT}],
		"gratuity_rule_slabs": [
			{"from_year": 0, "to_year": 5, "fraction_of_applicable_earnings": 1},
			{"from_year": 5, "to_year": 0, "fraction_of_applicable_earnings": 1.5},
		],
	},
	{
		"doctype": "Gratuity Rule",
		"name": "Egypt - Service Beyond Retirement Age",
		"calculate_gratuity_amount_based_on": "Sum of all previous slabs",
		"work_experience_calculation_function": "Take Exact Completed Years",
		"total_working_days_per_year": 365,
		"minimum_year_for_gratuity": 0,
		"applicable_earnings_component": [{"salary_component": APPLICABLE_EARNINGS_COMPONENT}],
		"gratuity_rule_slabs": [
			{"from_year": 0, "to_year": 5, "fraction_of_applicable_earnings": 0.5},
			{"from_year": 5, "to_year": 0, "fraction_of_applicable_earnings": 1},
		],
	},
]


def gratuity_amount(slabs: list[dict], years_of_service: float, monthly_earnings: float) -> float:
	"""Amount for one set of slabs, following `Gratuity.get_gratuity_amount`.

	Kept here so the rules can be checked without a site: the same slabs and the
	same walk over them, with `monthly_earnings` standing in for the salary slip.
	"""
	if years_of_service < 0:
		raise ValueError("years_of_service cannot be negative")
	if monthly_earnings < 0:
		raise ValueError("monthly_earnings cannot be negative")

	amount = 0.0
	years_left = float(years_of_service)
	slab_found = False

	for slab in slabs:
		from_year = slab["from_year"]
		to_year = slab["to_year"]
		fraction = slab["fraction_of_applicable_earnings"]

		# A single 0 -> 0 slab applies its fraction to every year of service.
		if from_year == 0 and to_year == 0:
			amount += years_left * monthly_earnings * fraction
			slab_found = True
			break

		# The service covers this whole slab, so charge it and move on.
		if from_year < years_of_service and to_year != 0 and to_year < years_of_service:
			amount += (to_year - from_year) * monthly_earnings * fraction
			years_left -= to_year - from_year
			slab_found = True
		# The remaining years fall inside this slab (to_year 0 means no limit).
		elif from_year <= years_of_service and (to_year == 0 or years_of_service <= to_year):
			amount += years_left * monthly_earnings * fraction
			slab_found = True
			break

	if not slab_found:
		raise ValueError(f"No slab covers {years_of_service} years of service")

	return round(amount, 2)


def calculate_gratuity(rule_name: str, years_of_service: float, monthly_earnings: float) -> float:
	"""Amount for one of the rules above, by its name."""
	for rule in GRATUITY_RULES:
		if rule["name"] == rule_name:
			return gratuity_amount(rule["gratuity_rule_slabs"], years_of_service, monthly_earnings)

	known = ", ".join(rule["name"] for rule in GRATUITY_RULES)
	raise ValueError(f"Unknown gratuity rule {rule_name!r}. Known rules: {known}")
