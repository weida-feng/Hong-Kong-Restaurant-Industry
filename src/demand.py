"""Household budgets, pay, employment and wider spending in Hong Kong.

All ratios use exact reported levels until export. Changes and shares are
percentages. HES years refer to October of the starting year through September
of the next year. Pay refers to May–June. Other annual series use calendar years.
"""

import json
from fractions import Fraction
from statistics import mean


YEARS = range(2015, 2026)
PAY_YEARS = range(2019, 2026)
PERCENTILES = (5, 10, 15, 20, 25, 50, 75, 90)
FOOD = "ind_AEHS_Ver2_9"
INDUSTRIES = {
    "food": FOOD,
    "tea_cafes": "ind_AEHS_9.1",
    "chinese": "ind_AEHS_9.2",
    "non_chinese": "ind_AEHS_9.3",
    "fast_food": "ind_AEHS_9.4",
    "other": "ind_AEHS_9.5",
}
OCCUPATIONS = {"services": "occ_new_9_5", "others": "occ_new_12"}
SOURCES = {
    "cpi-e501", "510-60001", "130-06606", "HES",
    "220-23025", "220-23004", "220-23015", "220-23034", "215-16003",
    "310-31012", "310-31011", "420-57001", "420-57002",
}
UNITS = {
    "CPI": "Index (2019-10 to 2020-09 = 100)", "CC_CM_1920": "Index",
    "MED_DH_INC": "HK$", "households": "households", "dining_household": "HK$ per household per month",
    "EE": "Number ('000)", "MW": "50th percentile (HK$)", "WWH": "50th percentile (Hours)",
    "PE": "No.", "VAC": "No.", "CUR": "HK$ million", "CON": "HK$ million", "MS": "HK$ million",
}
REVISIONS = {("310-31011", "2024"), ("310-31011", "2025"), ("310-31012", "2025")}


class Observations:
    """Look up one positive observation by its public table and dimensions."""

    def __init__(self, rows):
        self.values = {}
        self.used = set()
        for row in rows:
            source = row["source_id"]
            if source not in SOURCES:
                continue
            period, statistic = row["source_period"], row["statistic"]
            dimensions = json.loads(row["dimension_codes"])
            # The hourly wage table encodes the percentile in the unit field.
            unit = row["unit"] if statistic == "HW" else None
            frequency = "S" if source == "HES" else "M" if len(period) == 6 else "Y"
            flags = ("r", "revised") if (source, period) in REVISIONS else ("", "unmarked")
            if (row["source_frequency"] != frequency or row["unit"] != UNITS.get(statistic, unit)
                    or (row["source_flag"], row["revision_status"]) != flags):
                raise ValueError(f"Unexpected frequency, unit or revision in {source} for {period}")
            key = (source, period, statistic, unit, tuple(sorted(dimensions.items())))
            value = Fraction(row["value"])
            if value <= 0 or key in self.values:
                raise ValueError(f"Nonpositive or duplicate observation {key}")
            self.values[key] = value

    def __call__(self, source, period, statistic, unit=None, **dimensions):
        key = (source, str(period), statistic, unit, tuple(sorted(dimensions.items())))
        if key not in self.values:
            raise ValueError(f"Missing observation {key}")
        self.used.add(key)
        return self.values[key]

    def price(self, period, section):
        """Composite CPI for all items (0) or meals out and takeaway food (1.1)."""
        value = self("cpi-e501", period, "CPI", basket="composite", section=section)
        if section == "0" and value != self("510-60001", period, "CC_CM_1920"):
            raise ValueError(f"All-items CPI series disagree for {period}")
        return value


def change(start, end):
    """Signed percentage change in a positive level."""
    return 100 * (end / start - 1)


def affordability(data, out):
    """Compare a common price index with each independently published median."""
    dining = {y: data.price(y, "1.1") for y in YEARS}
    general = {y: data.price(y, "0") for y in YEARS}
    for code in ("", "1", "2", "3", "4", "5", "6_and_over"):
        size = "6+" if code == "6_and_over" else code or "pooled"
        key = f"affordability.{size}"
        income = {y: data("130-06606", y, "MED_DH_INC", HHSIZE=code) for y in YEARS}
        ratio = {y: dining[y] / income[y] for y in YEARS}
        for y in YEARS:
            out[f"{key}.{y}.income"] = income[y]
            out[f"{key}.{y}.index"] = 100 * ratio[y] / ratio[2018]
            if y > 2015:
                out[f"{key}.{y}.yoy"] = change(ratio[y - 1], ratio[y])
        out[f"{key}.change"] = change(ratio[2018], ratio[2025])
        if size == "pooled":
            # Use the ratio of two mean levels for the two-year reference.
            base = mean([dining[2017], dining[2018]]) / mean([income[2017], income[2018]])
            out[f"{key}.avg_2017_2018.change"] = change(base, ratio[2025])
            out[f"{key}.2019.change"] = change(ratio[2019], ratio[2025])
            levels = {
                "dining": dining, "general": general, "income": income,
                "relative_price": {y: dining[y] / general[y] for y in YEARS},
                "real_income": {y: income[y] / general[y] for y in YEARS},
            }
            for name, series in levels.items():
                out[f"affordability.{name}.change"] = change(series[2018], series[2025])
                for y in YEARS:
                    out[f"affordability.{name}.{y}.index"] = 100 * series[y] / series[2018]


def survey(data, period, sizes):
    """Check the HES counts and HK$ monthly means against the published totals."""
    counts = {s: data("HES", period, "households", size=s) for s in sizes}
    amounts = {s: data("HES", period, "dining_household", size=s) for s in sizes}
    total = data("HES", period, "households", size="overall")
    overall = data("HES", period, "dining_household", size="overall")
    n = sum(counts.values())
    weighted = sum(counts[s] * amounts[s] for s in sizes) / n
    # Counts are rounded to 1,000 and monthly means to HK$1. Bound the
    # reweighting error using the largest possible deviation in each count.
    distance = sum(abs(value - weighted) for value in amounts.values())
    tolerance = 1 + 500 * distance / (n - 500 * len(sizes))
    if abs(n - total) > 500 * (1 + len(sizes)) or abs(weighted - overall) > tolerance:
        raise ValueError(f"Inconsistent household expenditure controls in {period}")
    if "6+" in sizes:
        counts["5+"] = counts["5"] + counts["6+"]
        amounts["5+"] = sum(counts[s] * amounts[s] for s in ("5", "6+")) / counts["5+"]
        for s in ("5", "6+"):
            del counts[s], amounts[s]
    # Normalize each profile on the sum of its printed group counts.
    weights = {s: count / n for s, count in counts.items()}
    return weights, {**amounts, "overall": overall}


def expenditure(data, out):
    """Deflate each survey window, then hold each size profile fixed in turn."""
    sizes = ("1", "2", "3", "4")
    weights, amounts, prices = {}, {}, {}
    weights[2019], amounts[2019] = survey(data, "2019/20", (*sizes, "5", "6+"))
    weights[2024], amounts[2024] = survey(data, "2024/25", (*sizes, "5+"))
    for start in (2019, 2024):
        months = [start * 100 + m for m in (10, 11, 12)]
        months.extend((start + 1) * 100 + m for m in range(1, 10))
        prices[start] = mean(data.price(m, "1.1") for m in months)
        out[f"hes.{start}.price"] = prices[start]
        for size, amount in amounts[start].items():
            key = f"hes.{size}.{start}"
            out[f"{key}.nominal"] = amount
            out[f"{key}.real"] = amount * prices[2019] / prices[start]
            if size != "overall":
                out[f"{key}.weight"] = 100 * weights[start][size]
    for size in amounts[2019]:
        out[f"hes.{size}.change"] = change(out[f"hes.{size}.2019.real"], out[f"hes.{size}.2024.real"])
    for profile, shares in weights.items():
        fixed = {}
        for y in (2019, 2024):
            fixed[y] = sum(w * out[f"hes.{s}.{y}.real"] for s, w in shares.items())
            out[f"hes.fixed.{profile}.{y}.real"] = fixed[y]
        out[f"hes.fixed.{profile}.change"] = change(fixed[2019], fixed[2024])


def earnings(data, out):
    """Track hourly pay at reported percentiles using the matching two-month CPI."""
    def wage(y, percentile=50, industry=FOOD, occupation=""):
        return data("220-23025", y, "HW", f"{percentile}th percentile (HK$)", IND=industry, OCC=occupation)

    def pay_prices(section):
        return {y: mean(data.price(y * 100 + m, section) for m in (5, 6)) for y in PAY_YEARS}

    general, dining = pay_prices("0"), pay_prices("1.1")
    for p in PERCENTILES:
        key = f"wage.p{p}"
        pay = {y: wage(y, p) for y in PAY_YEARS}
        for y in PAY_YEARS:
            out[f"{key}.{y}.nominal"] = pay[y]
            for name, prices in (("real", general), ("dining", dining)):
                out[f"{key}.{y}.{name}_index"] = 100 * (pay[y] / pay[2019]) * (prices[2019] / prices[y])
            if y > 2019:
                out[f"{key}.{y}.real_yoy"] = change(pay[y - 1] / general[y - 1], pay[y] / general[y])
        out[f"{key}.nominal_change"] = change(pay[2019], pay[2025])
        for name in ("real", "dining"):
            out[f"{key}.{name}_change"] = out[f"{key}.2025.{name}_index"] - 100
    for y in PAY_YEARS:
        for p, q in zip(PERCENTILES, PERCENTILES[1:]):
            if out[f"wage.p{p}.{y}.nominal"] > out[f"wage.p{q}.{y}.nominal"]:
                raise ValueError(f"Hourly wage percentiles out of order in {y}")

    # Counts are published in thousands. Occupation shares use the published
    # industry denominator because rounded subgroup counts may not add to it.
    for y in (2019, 2025):
        for name, industry in INDUSTRIES.items():
            out[f"work.{name}.{y}.nominal"] = wage(y, industry=industry)
            count = data("220-23004", y, "EE", IND=industry, EMP_NATURE="")
            out[f"work.{name}.{y}.employees"] = 1000 * count
        total = out[f"work.food.{y}.employees"]
        for name, occupation in OCCUPATIONS.items():
            out[f"work.{name}.{y}.nominal"] = wage(y, occupation=occupation)
            count = data("220-23025", y, "EE", IND=FOOD, OCC=occupation)
            out[f"work.{name}.{y}.employees"] = 1000 * count
            out[f"work.{name}.{y}.share"] = 100 * 1000 * count / total
        for groups in (set(INDUSTRIES) - {"food"}, OCCUPATIONS):
            subtotal = sum(out[f"work.{g}.{y}.employees"] for g in groups)
            if abs(subtotal - total) > 50 * (len(groups) + 1):
                raise ValueError(f"Employee counts do not reconcile in {y}")
    for group in (*INDUSTRIES, *OCCUPATIONS):
        key = f"work.{group}"
        out[f"{key}.employees_change"] = change(out[f"{key}.2019.employees"], out[f"{key}.2025.employees"])
        out[f"{key}.real_change"] = change(
            out[f"{key}.2019.nominal"] / general[2019], out[f"{key}.2025.nominal"] / general[2025]
        )
    for name, industry in (("food", FOOD), ("retail", "ind_AEHS_6")):
        out[f"work.{name}.2025.hours"] = data("220-23034", 2025, "WWH", IND=industry, EMP_NATURE="1")
        out[f"work.{name}.2025.monthly"] = data("220-23015", 2025, "MW", IND=industry, EMP_NATURE="1")


def employment(data, out):
    """Average four quarter-end stocks for Division 56, then calculate the rate."""
    for y in YEARS:
        periods = [y * 100 + month for month in (3, 6, 9, 12)]
        engaged = mean(data("215-16003", p, "PE", IND="ind_56", SEX="") for p in periods)
        vacancies = mean(data("215-16003", p, "VAC", IND="ind_56") for p in periods)
        out[f"jobs.{y}.engaged"] = engaged
        out[f"jobs.{y}.vacancies"] = vacancies
        out[f"jobs.{y}.rate"] = 100 * vacancies / (engaged + vacancies)
    for series in ("engaged", "vacancies"):
        levels = {y: out[f"jobs.{y}.{series}"] for y in YEARS}
        out[f"jobs.{series}.change"] = change(levels[2018], levels[2025])
        out[f"jobs.{series}.2019.change"] = change(levels[2019], levels[2025])
        out[f"jobs.{series}.avg_2017_2018.change"] = change(mean([levels[2017], levels[2018]]), levels[2025])


def consumption(data, out):
    """Separate chained domestic consumption from current-price spending abroad."""
    for y in (2018, 2023, 2025):
        out[f"domestic.{y}.level"] = data("310-31012", y, "CON", GDP_COMPONENT="CXDM")
    for y in (2018, 2023):
        out[f"domestic.{y}.change"] = change(out[f"domestic.{y}.level"], out["domestic.2025.level"])
    for y in YEARS:
        abroad = data("310-31011", y, "CUR", GDP_COMPONENT="REA")
        private = data("310-31011", y, "CUR", GDP_COMPONENT="PCE")
        out[f"abroad.{y}.share"] = 100 * abroad / private
    reference = [out[f"abroad.{y}.share"] for y in range(2015, 2019)]
    out["abroad.min"], out["abroad.max"] = min(reference), max(reference)


def travel(data, out):
    """Bound Mainland shares of travel imports outside study, in current HK$ million."""
    half = Fraction(1, 2)
    for y in (2018, 2024):
        total = data("420-57001", y, "MS", EBOPS="4")
        nonstudy = data("420-57001", y, "MS", EBOPS="040101_MS")
        study = data("420-57001", y, "MS", EBOPS="040102_MS")
        mainland = data("420-57002", y, "MS", EBOPS="4", PARTNER="PCN")
        if abs(nonstudy + study - total) > 3 * half or mainland > total or nonstudy <= half:
            raise ValueError(f"Inconsistent travel components in {y}")
        out[f"travel.{y}.share"] = 100 * mainland / total
        # Assign all or none of the study amount to the Mainland, allowing
        # each printed component half a million of rounding uncertainty.
        out[f"travel.{y}.low"] = 100 * max(0, mainland - half - (study + half)) / (nonstudy + half)
        out[f"travel.{y}.high"] = min(100, 100 * (mainland + half) / (nonstudy - half))


def calculate(rows):
    """Return named, unrounded public results from the supplied observation rows."""
    data, out = Observations(rows), {}
    affordability(data, out)
    expenditure(data, out)
    earnings(data, out)
    employment(data, out)
    consumption(data, out)
    travel(data, out)
    if data.used != data.values.keys():
        raise ValueError("Unexpected observations in the household, worker or spending tables")
    return {key: float(value) for key, value in out.items()}
