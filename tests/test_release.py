"""Cross-language and integrity checks for the statistical edition."""
import unittest
from xml.etree import ElementTree as ET

import reproduce


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values = reproduce.calculate(reproduce.read_inputs())

    def test_translation_units(self):
        v = self.values
        base = "bridge.total.2022_2023."
        for name, expected in zip(("opening", "receipts", "compensation", "goods", "opex",
                                   "residual", "closing"), (39.16, 246.78, -55.33, -91.42,
                                                           -109.94, -0.01, 29.24), strict=True):
            self.assertAlmostEqual(v[base + name + "_yi"], expected)
            self.assertAlmostEqual(v[base + name + "_billion"] * 10, expected)

    def test_joint_comparison(self):
        v = self.values
        years = [y for y in range(2020, 2026) if v[f"affordability.pooled.{y}.yoy"] > 0
                 and v[f"accounts.total.{y}.margin_change_pp"] < 0
                 and v[f"wage.p50.{y}.real_yoy"] < 0]
        self.assertEqual(years, [2020, 2021])
        self.assertAlmostEqual(v["accounts.total.2020.margin_change_pp"], -0.065, places=3)
        self.assertAlmostEqual(v["wage.p50.2021.real_yoy"], -0.034, places=3)

    def test_figure_labels_and_credits(self):
        figures = reproduce.charts.render(self.values)
        self.assertEqual(len(figures), 11)
        for name, xml in figures.items():
            svg = ET.fromstring(xml)
            for tag in ("title", "desc"):
                self.assertTrue(svg.find("{http://www.w3.org/2000/svg}" + tag).text, name)
            self.assertIn("Government of the Hong Kong Special Administrative Region", xml)
            self.assertNotIn("href=", xml)

    def test_modified_snapshot_fails(self):
        with self.assertRaises(ValueError):
            reproduce.verify({"input": b"changed"}, {"input": reproduce.digest(b"original")})
        with self.assertRaises(ValueError):
            reproduce.verify({}, {"input": reproduce.digest(b"original")})
