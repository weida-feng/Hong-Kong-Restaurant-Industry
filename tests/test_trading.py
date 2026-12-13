"""Regression and data checks for the published trading and accounts series."""

import csv
import unittest

from src.trading import calculate


class TradingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open("data/observations.csv", encoding="utf-8", newline="") as file:
            cls.rows = list(csv.DictReader(file))
        cls.results = calculate(cls.rows)

    def check_values(self, prefix, **expected):
        for name, target in expected.items():
            key = f"{prefix}.{name}"
            with self.subTest(key=key):
                self.assertAlmostEqual(self.results[key], target, places=6)

    def test_industry_and_all_five_formats(self):
        counts = dict(chinese=4470, non_chinese=5940, fast_food=1820, bars=350,
                      miscellaneous=4980, total=17560)
        for group, units in counts.items():
            self.check_values(f"trade.{group}.2025", units=units)
            self.check_values(f"trade.{group}.2018", volume_index=100, nominal_index=100,
                              units_index=100, per_unit_index=100)
            for year in range(2015, 2026):
                prefix = f"trade.{group}.{year}."
                self.assertAlmostEqual(
                    self.results[prefix + "per_unit_index"] * self.results[prefix + "units_index"],
                    100 * self.results[prefix + "volume_index"],
                )
        self.check_values("trade.total.2025", nominal=109633, volume=112.8)
        self.check_values("trade.total.2018_2025", volume_pct=-21.229050, units_pct=-1.070423,
                          per_unit_pct=-20.376745, nominal_pct=-8.299109)

    def test_benchmarks_and_turning_points(self):
        # The two-year base averages each year's ratio separately.
        self.check_values("trade.total.2017avg_2025", volume_pct=-20, per_unit_pct=-21.419042)
        self.check_values("trade.total.2019_2025", volume_pct=-14.350797, per_unit_pct=-11.668163)
        self.check_values("trade.total.2018_2019", volume_pct=-8.030726)
        self.check_values("trade.total.2022_2023", volume_pct=21.689260)
        self.check_values("trade.total.2023_2025", volume_pct=-3.341902, nominal_pct=0.086728)
        self.check_values("trade.fast_food.2023_2025", volume_pct=3.577982, per_unit_pct=3.008872)
        self.check_values("trade.chinese.2023_2025", volume_pct=-10.717373, per_unit_pct=-8.919736)

    def test_fast_food_leads_over_industry(self):
        for measure, early, late in [("volume", 8.114268, 15.548181),
                                     ("per_unit", 15.629046, 16.768824)]:
            prefix = f"trade.lead.{measure}."
            self.assertAlmostEqual(self.results[prefix + "2019"], early, places=6)
            self.assertAlmostEqual(self.results[prefix + "2025"], late, places=6)
            self.assertAlmostEqual(self.results[prefix + "ratio_pct"], 100 * early / late, places=4)

    def test_gross_surplus_bridges(self):
        self.check_values("bridge.total.2018_2019", surplus_change=-1647, residual=1)
        self.check_values("bridge.total.2022_2023", opening=3916, receipts=24678,
                          compensation=-5533, goods=-9142, opex=-10994, residual=-1,
                          cost_increase=25669, closing=2924, surplus_change=-992)
        self.check_values("bridge.total.2023_2025", surplus_change=-504, residual=1)
        self.check_values("accounts.total.2025", margin=1.723622, opex_share=33.903363)
        self.check_values("bridge.total.2018_2025", margin_change_pp=-5.271782)
        self.check_values("bridge.total.2017avg_2025", margin_change_pp=-5.370688)

    def test_operating_expense_share(self):
        self.check_values("expense.2018", change_pp=3.308944, amount_pp=-0.400742,
                          denominator_pp=3.709686)
        self.check_values("expense.2017avg", change_pp=2.984890, amount_pp=0.546560,
                          denominator_pp=2.438330)
        self.check_values("expense.2019", change_pp=3.007391, amount_pp=2.691245,
                          denominator_pp=0.316147)

    def test_financial_groups_stop_in_2024(self):
        self.check_values("bridge.chinese.2018_2024", surplus_change=-2635, opex=3930)
        self.check_values("bridge.fast_food.2018_2024", surplus_change=-2616, opex=-3148)
        self.check_values("bridge.other.2018_2024", surplus_change=-3367, opex=343)
        for group in ("chinese", "fast_food", "other"):
            self.assertNotIn(f"accounts.{group}.2025.margin", self.results)

    def test_invalid_inputs_stop_calculation(self):
        i = next(i for i, row in enumerate(self.rows) if row["statistic"] == "VOL_IDX_RR")
        row = self.rows[i]
        rest = self.rows[:i] + self.rows[i + 1:]
        for replacement in [[], [row, row], [dict(row, value="0")], [dict(row, value="")],
                            [dict(row, unit="No.")], [dict(row, source_flag="*")],
                            [dict(row, source_frequency="Q")], [dict(row, revision_status="revised")]]:
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                calculate(rest + replacement)

    def test_denominators_and_rounded_totals(self):
        for stat, value in [("EST", "0"), ("TR", "0"), ("VAL_RR", "1")]:
            with self.subTest(stat=stat), self.assertRaises(ValueError):
                rows = self.rows.copy()
                i = next(i for i, row in enumerate(rows) if row["statistic"] == stat)
                rows[i] = dict(rows[i], value=value)
                calculate(rows)

    def test_accounts_must_reconcile(self):
        rows = [dict(row, value="0") if row["statistic"] == "GS" else row for row in self.rows]
        with self.assertRaises(ValueError):
            calculate(rows)
