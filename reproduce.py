"""Rebuild the Hong Kong restaurant study from the distributed statistical cells."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import unittest

from src import charts, demand, trading, extension, figure_values


INPUTS = ("data/observations.csv", "data/sources.json") + extension.INPUTS + ("data/figure-rows.csv",)
CREDIT = ("Census and Statistics Department website · Original statistics © Government of the "
          "Hong Kong Special Administrative Region · Weida Feng, matched series and calculations")
REFERENCES = {
    "trade": "625-68003 / 215-16010",
    "accounts": "625-76101", "bridge": "625-76101", "expense": "625-76101",
    "affordability": "130-06606 / E501-1 / 510-60001", "hes": "HES Tables 7 and 3.5 / E501-1",
    "wage": "220-23025 / E501-1 / 510-60001",
    "work": "220-23004/15/25/34 / E501-1 / 510-60001",
    "jobs": "215-16003", "domestic": "310-31012", "abroad": "310-31011",
    "travel": "420-57001 / 420-57002",
}


REFERENCES.update(extension.REFERENCES)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def read_inputs():
    sources = json.loads(Path(INPUTS[1]).read_bytes())
    with Path(INPUTS[0]).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    coordinates = set()
    cards = set()
    for row in rows:
        source = row["source_id"]
        period = row["source_period"]
        cards.add("HES " + period if source == "HES" else source)
        key = (source, period, row["source_frequency"], row["statistic"], row["unit"],
               tuple(sorted(json.loads(row["dimension_codes"]).items())))
        if (key in coordinates or row["credit"] != sources["credit"] or not row["source_locator"]
                or not math.isfinite(float(row["value"]))):
            raise ValueError(f"Invalid or duplicate source cell {key}")
        coordinates.add(key)
    if len(coordinates) != 966 or cards != set(sources["sources"]):
        raise ValueError("Incomplete statistical sample or source cards")
    return rows


def calculate(rows):
    values = trading.calculate(rows) | demand.calculate(rows)
    for year in range(2020, 2026):
        values[f"accounts.total.{year}.margin_change_pp"] = (
            values[f"accounts.total.{year}.margin"] - values[f"accounts.total.{year - 1}.margin"])
    for k in ("opening", "receipts", "compensation", "goods", "opex", "residual", "closing",
              "surplus_change", "cost_increase"):
        key = "bridge.total.2022_2023." + k
        values[key + "_billion"] = values[key] / 1000
        values[key + "_yi"] = values[key] / 100
    values.update(extension.calculate(rows))
    return values


def outputs(values, rows):
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(["measure", "value", "source_family", "credit"])
    for key, value in sorted(values.items()):
        if not math.isfinite(value):
            raise ValueError(key)
        writer.writerow([key, f"{value:.9f}".rstrip("0").rstrip("."),
                         REFERENCES[key.split(".")[0]], extension.CREDITS.get(key.split(".")[0], CREDIT)])
    files = {"results/metrics.csv": table.getvalue().encode()}
    for name, svg in charts.render(values).items():
        files[f"results/{name}.svg"] = svg.encode()
    files["results/figure-values.csv"] = figure_values.calculate(rows, values)
    return files


def verify(files, expected):
    if files.keys() != expected.keys():
        raise ValueError("Unexpected file set")
    for name, content in files.items():
        if digest(content) != expected[name]:
            raise ValueError(f"SHA-256 mismatch for {name}")


def main():
    if sys.version_info[:3] != (3, 13, 2):
        raise SystemExit("Use the locked Python version 3.13.2")
    expected = json.loads(Path("expected.json").read_bytes())
    verify({name: Path(name).read_bytes() for name in INPUTS}, expected["inputs"])
    rows = read_inputs()
    values = calculate(rows)
    files = outputs(values, rows)
    tests = unittest.defaultTestLoader.discover("tests")
    if tests.countTestCases() != expected["tests"] or not unittest.TextTestRunner().run(tests).wasSuccessful():
        raise SystemExit("Regression checks failed")
    verify(files, expected["results"])
    Path("results").mkdir(exist_ok=True)
    for name, content in files.items():
        Path(name).write_bytes(content)
    verify({name: Path(name).read_bytes() for name in files}, expected["results"])
    print(f"Verified {966 + extension.COUNT:,} statistical cells, {len(values):,} measures plus 1,443 figure entries and {len(files)-2} SVGs.")
    print("Every regenerated file matches expected.json.")


if __name__ == "__main__":
    main()
