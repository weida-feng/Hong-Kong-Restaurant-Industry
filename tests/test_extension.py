"""Checks on the extended tables and matched-period comparisons."""

import csv
import unittest
from fractions import Fraction
from pathlib import Path

from src import extension


class ExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Path("data/observations.csv").open(encoding="utf-8", newline="") as source:
            cls.core = list(csv.DictReader(source))
        cls.out = extension.calculate(cls.core)

    def check(self, key, expected, places=6):
        with self.subTest(series=key):
            self.assertAlmostEqual(self.out[key], float(Fraction(str(expected))), places=places)

    def test_historical_trading_and_composition(self):
        self.check("quarterly.2015.q1.index", 93.618466)
        self.check("quarterly.2025.q4.yoy", -0.174672)
        self.check("mix.2018_2025.within", -340618.884317)
        self.check("mix.2018_2025.mix", -151479.995981)
        self.check("mix.2018_2025.residual", -56.947608)
        self.check("mix.direct_share", 30.782431)
        self.check("mix.accumulated_share", 25.023938)

    def test_household_baskets_and_weights(self):
        self.check("baskets.C.relative_index", 104.535549)
        self.check("budgets.2019.public.dining.amount", 4268)
        self.check("budgets.2019.public.dining.share", 28.4)
        self.check("spending.average.change", "-3359024410019/4674691714")
        self.check("spending.aggregate.count", "2026039527976418750/2337345857")
        self.check("spending.aggregate.change", "-2151747081984712500/2337345857")

    def test_spending_controls_and_earlier_definition(self):
        self.check("spending.2014.6+.member", 1271)
        self.check("spending.2019.5+.mean_size", "171724/31809")
        self.check("spending.2024.5+.mean_size", "59520/11077")
        self.check("spending.2014.overall.count", 1892000)
        self.check("spending.2014.overall.household", 4948)
        self.check("spending.aggregate.nominal_change", "201319290787500/343273")
        self.check("spending.2019.fixed_change", "-1553013047/2716791")
        self.check("spending.2024.fixed_change", "-220401987505/404202667")

    def test_companies_and_context(self):
        self.check("companies.chinese.all.count.difference", -632)
        self.check("companies.chinese.all.persons.difference", -37118)
        self.check("companies.fast_food.all.persons.difference", -818)
        self.check("activity.per_person.change", 17.56, 2)
        self.check("activity.productivity.change", 21.07, 2)
        self.check("rent.change", -8.46, 2)
        self.check("imports.change", 0.10)
        self.check("departures.2018.mainland_land_rail", 71657891)
        self.check("departures.2025.mainland_land_rail", 93067068)

    def test_pay_definitions_and_peers(self):
        self.check("history.legacy.2015.real", 42.3)
        self.check("history.legacy.2018.real", 46.668135)
        self.check("history.expanded.2018.real", 46.481088)
        self.check("history.expanded.2025.real", 51.690531)
        self.check("peers.2019.retail.gap", 0)
        self.check("peers.2019.security.gap", 16.666667)
        self.check("peers.2025.all_industries.wage", 60.2)

    def test_part_time_identity(self):
        self.check("staffing.2019_2025.full_time", -39.3)
        self.check("staffing.2019_2025.part_time", -1.9)
        self.check("staffing.2019_2025.within", "2798550810069457123/1451528732766321864")
        self.check("staffing.2019_2025.between", "1049142011203704077/1451528732766321864")
        self.check("staffing.2019_2025.change", "751050/283331")

    def test_matched_payroll_and_precise_publication_levels(self):
        self.check("payroll.2018.employees", 259457)
        self.check("payroll.2021.employees", 208055)
        self.check("payroll.headcount", -9323.719809)
        self.check("payroll.average", -2408.480191)
        self.check("payroll.change", -11732.2)
        self.check("history.expanded.2020.level_based_change", -0.535219)
        self.check("history.expanded.2023.level_based_change", 2.684542)
        self.check("overseas.2015_2018.change", 13.832489)
        self.check("history.2025.dispersion", 2.008457)
        self.check("interim.non_chinese.q4_2025.published", 3.5)
        self.check("interim.non_chinese.q4_2025.growth", 3.550296)

    def test_interim_windows_and_published_rates(self):
        self.check("interim.total.ytd.growth", 0.7)
        self.check("interim.total.q3.growth", 2.1)
        self.check("interim.total.q3.seasonal", 1.6)
        self.check("interim.total.ytd.vs_2018", -20.775882)
        self.check("interim.total.ytd.vs_2017avg", -19.064104)
        self.check("interim.total.ytd.vs_2019", -16.420118)
        self.check("interim.breadth.q3", 4)
        self.check("interim.breadth.ytd", 2)
        self.check("interim.chinese.jul_aug.growth", -3.799318)
        self.check("interim.chinese.sep.growth", 9.2)
        self.check("interim.h1.per_unit.vs_2025", 0.022755)
        self.check("monitor.q3.affordability", 0.936494)
        self.check("monitor.june.vacancies", -13.702980)
        self.check("monitor.june.engaged", 0.027523)

    def test_reject_missing_and_duplicate_inputs(self):
        extra = extension.read_extra()
        self.assertEqual(len(extra), extension.COUNT)
        for rows in (extra[1:], extra + [extra[0]], extra + [self.core[0]]):
            with self.assertRaises(ValueError):
                extension.evaluate(self.core, rows)
