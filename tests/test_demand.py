"""Checks on the household, employment and spending comparisons."""

import csv
import json
import unittest
from pathlib import Path

from src.demand import calculate


class DemandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Path("data/observations.csv").open(encoding="utf-8", newline="") as source:
            cls.rows = list(csv.DictReader(source))
        cls.metrics = calculate(cls.rows)

    def check_percent(self, key, expected, places=2):
        with self.subTest(metric=key):
            self.assertAlmostEqual(self.metrics[key], expected, places=places)

    def test_income_medians_and_price_benchmarks(self):
        m = self.metrics
        self.assertEqual(m["affordability.pooled.2018.income"], 28500)
        self.assertEqual(m["affordability.pooled.2025.income"], 30000)
        self.check_percent("affordability.dining.change", 17.08)
        self.check_percent("affordability.general.change", 12.50)
        self.check_percent("affordability.relative_price.change", 4.07)
        self.check_percent("affordability.real_income.change", -6.43)
        self.check_percent("affordability.pooled.change", 11.224280, 6)
        self.check_percent("affordability.pooled.avg_2017_2018.change", 9.03)
        self.check_percent("affordability.pooled.2019.change", 10.67)
        groups = {s: m[f"affordability.{s}.change"] for s in ("1", "2", "3", "4", "5", "6+")}
        self.assertEqual(max(groups, key=groups.get), "2")
        self.check_percent("affordability.2.change", 5.95)
        self.assertEqual(sum(x < 0 for x in groups.values()), 4)
        self.assertGreater(m["affordability.pooled.change"], max(groups.values()))

    def test_survey_size_pooling_and_two_fixed_profiles(self):
        m = self.metrics
        pooled = (196000 * 7089 + 80000 * 9246) / 276000
        self.assertAlmostEqual(m["hes.5+.2019.real"], pooled)
        for size in ("1", "2", "3", "4", "5+"):
            self.assertLess(m[f"hes.{size}.change"], 0)
        self.check_percent("hes.fixed.2019.change", -11.33)
        self.check_percent("hes.fixed.2024.change", -11.19)

    def test_hourly_distribution_and_workforce_composition(self):
        m = self.metrics
        self.assertEqual(m["wage.p50.2019.nominal"], 52.2)
        self.assertEqual(m["wage.p50.2025.nominal"], 62)
        self.check_percent("wage.p50.real_change", 9.008698, 6)
        self.check_percent("wage.p50.dining_change", 3.59)
        self.check_percent("wage.p5.real_change", -0.85)
        self.check_percent("wage.p5.dining_change", -5.78)
        self.check_percent("wage.p10.dining_change", -4.06)
        self.check_percent("wage.p15.dining_change", -1.79)
        self.check_percent("work.others.2019.share", 10.91)
        self.check_percent("work.others.2025.share", 9.67)
        self.check_percent("work.others.real_change", 16.38)
        self.check_percent("work.services.real_change", 9.32)

    def test_employee_counts_and_full_time_comparisons(self):
        m = self.metrics
        self.assertEqual(m["work.food.2019.employees"], 234600)
        self.assertEqual(m["work.food.2025.employees"], 193300)
        for group in ("tea_cafes", "chinese", "non_chinese", "fast_food", "other"):
            self.assertLess(m[f"work.{group}.employees_change"], 0)
            self.assertGreater(m[f"work.{group}.real_change"], 0)
        for group, hours, pay in (("food", 54, 17000), ("retail", 48, 16000)):
            self.assertEqual(m[f"work.{group}.2025.hours"], hours)
            self.assertEqual(m[f"work.{group}.2025.monthly"], pay)

    def test_quarter_end_means(self):
        self.check_percent("jobs.vacancies.change", -66.43)
        self.check_percent("jobs.engaged.change", -12.81)
        self.check_percent("jobs.vacancies.2019.change", -47.26)
        self.check_percent("jobs.engaged.avg_2017_2018.change", -11.61)
        m = self.metrics
        vacancies = m["jobs.2025.vacancies"]
        self.assertAlmostEqual(m["jobs.2025.rate"], 100 * vacancies / (m["jobs.2025.engaged"] + vacancies))

    def test_signed_changes_including_small_moves(self):
        # Divide the published hourly medians by their exact two-month CPI means.
        for end, affordability, pay in (
            (2020, 6.197183, -0.535218398),
            (2021, 1.798202, -0.034106220),
            (2023, -1.997154, 2.684542860),
        ):
            self.check_percent(f"affordability.pooled.{end}.yoy", affordability, 6)
            self.check_percent(f"wage.p50.{end}.real_yoy", pay, 9)

    def test_wider_spending_and_destination_bounds(self):
        self.check_percent("domestic.2023.change", 0.68)
        self.check_percent("abroad.2025.share", 8.79)
        self.check_percent("abroad.min", 8.55)
        self.check_percent("abroad.max", 9.08)
        self.check_percent("travel.2018.share", 28.64)
        self.check_percent("travel.2024.share", 41.23)
        self.check_percent("travel.2018.high", 31.65668, 5)
        self.check_percent("travel.2024.low", 34.41126, 5)
        self.assertGreater(self.metrics["travel.2024.low"], self.metrics["travel.2018.high"])

    def test_units_frequencies_and_revision_keys(self):
        target = next(r for r in self.rows if r["source_flag"] == "r" and r["source_id"] == "310-31011")
        for field, wrong in (("unit", "Index"), ("source_frequency", "M"), ("revision_status", "unmarked")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                calculate([{**r, field: wrong} if r is target else r for r in self.rows])

    def test_missing_month_duplicate_observation_or_inconsistent_control(self):
        month = next(r for r in self.rows if r["source_id"] == "cpi-e501" and r["source_period"] == "201910")
        with self.assertRaises(ValueError):
            calculate([r for r in self.rows if r is not month])
        with self.assertRaises(ValueError):
            calculate(self.rows + [month])
        for source, stat, dims in (
            ("510-60001", "CC_CM_1920", {}),
            ("HES", "dining_household", {"size": "overall"}),
            ("420-57001", "MS", {"EBOPS": "4"}),
        ):
            target = next(r for r in self.rows if r["source_id"] == source
                          and r["statistic"] == stat and json.loads(r["dimension_codes"]) == dims)
            with self.subTest(source=source), self.assertRaises(ValueError):
                calculate([{**r, "value": "1"} if r is target else r for r in self.rows])
