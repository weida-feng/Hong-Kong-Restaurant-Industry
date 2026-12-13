"""Annual restaurant trading, establishment stocks and food services accounts.

All amounts are in current HK$ million. Volume is a published index, so it
cannot be summed across formats. The accounts cover a different survey.
"""

import json
from fractions import Fraction
from statistics import mean


YEARS = range(2015, 2026)
# Each restaurant group code is paired with the establishment subclasses it covers.
FORMATS = {
    "chinese": ("1", ("561101", "561109", "561110", "561111")),
    "non_chinese": ("2", ("561103", "561104", "561105", "561106", "561107", "561108", "561199")),
    "fast_food": ("3", ("561200", "561902")),
    "bars": ("4", ("563100",)),
    "miscellaneous": ("5", ("561901", "561903", "562000", "563200", "563300", "563900")),
}
FINANCIAL_GROUPS = {
    "chinese": "ind_ASW_561101_561109-561111",
    "fast_food": "ind_ASW_5612_561902",
    "other": "ind_ASW_1_56_others",
}
ACCOUNT_LINES = {
    "receipts": "TR", "compensation": "COMP", "goods": "COST_SOLD", "opex": "OE", "surplus": "GS",
}
COSTS = ("compensation", "goods", "opex")
BASES = {"2018": (2018,), "2017avg": (2017, 2018), "2019": (2019,)}
COMPARISONS = {f"{name}_2025": (years, 2025) for name, years in BASES.items()}
COMPARISONS.update({
    "2018_2019": ((2018,), 2019),
    "2022_2023": ((2022,), 2023),
    "2023_2025": ((2023,), 2025),
})


def _read(rows):
    """Identify annual observations by statistical coordinates, independent of row order."""
    cells = {}
    for row in rows:
        source = row["source_id"]
        if source not in {"625-68003", "215-16010", "625-76101"}:
            continue
        dimension = "REST_GRP" if source == "625-68003" else "IND"
        codes = json.loads(row["dimension_codes"])
        if set(codes) != {dimension}:
            raise ValueError(f"Unexpected dimensions for {source}")
        stat = row["statistic"]
        key = (source, int(row["source_period"]), stat, codes[dimension])
        unit = {"EST": "No.", "VOL_IDX_RR": "Index"}.get(stat, "HK$ million")
        if (key in cells or row["source_frequency"] != "Y" or row["unit"] != unit
                or row["source_flag"] or row["revision_status"] != "unmarked"):
            raise ValueError(f"Duplicate or ineligible annual cell {key}")
        value = Fraction(row["value"])
        if value <= 0 and stat != "GS":
            raise ValueError(f"Expected a positive observation at {key}")
        cells[key] = value
    return cells


def _put(output, prefix, metrics):
    for name, value in metrics.items():
        output[f"{prefix}.{name}"] = value


def _growth(current, reference):
    return 100 * (current / reference - 1)


def _trading(cells, output):
    levels = {}
    for year in YEARS:
        stock = {
            group: sum(cells["215-16010", year, "EST", "ind_" + code] for code in codes)
            for group, (_, codes) in FORMATS.items()
        }
        stock["total"] = sum(stock.values())
        for group, units in stock.items():
            code = "" if group == "total" else FORMATS[group][0]
            nominal = cells["625-68003", year, "VAL_RR", code]
            volume = cells["625-68003", year, "VOL_IDX_RR", code]
            levels[group, year] = dict(nominal=nominal, volume=volume, units=units, per_unit=volume / units)
        # Five rounded format amounts and one rounded total each allow half a million.
        nominal_sum = sum(levels[group, year]["nominal"] for group in FORMATS)
        if abs(nominal_sum - levels["total", year]["nominal"]) > 3:
            raise ValueError(f"Restaurant receipts do not reconcile in {year}")

    spans = {**COMPARISONS, "2023_2024": ((2023,), 2024), "2024_2025": ((2024,), 2025)}
    for group in ("total", *FORMATS):
        reference = levels[group, 2018]
        for year in YEARS:
            values = levels[group, year]
            prefix = f"trade.{group}.{year}"
            _put(output, prefix, {key: values[key] for key in ("nominal", "volume", "units")})
            _put(output, prefix, {f"{key}_index": 100 * value / reference[key]
                                  for key, value in values.items()})
        for span, (years, end) in spans.items():
            for key, value in levels[group, end].items():
                # Average annual per-unit ratios, without pooling two years of stocks.
                base = mean(levels[group, year][key] for year in years)
                output[f"trade.{group}.{span}.{key}_pct"] = _growth(value, base)

    # Both series start at 100 in 2018. The industry comparator includes fast food.
    for metric in ("volume", "per_unit"):
        gaps = {}
        for year in (2019, 2025):
            suffix = f"{year}.{metric}_index"
            gaps[year] = output[f"trade.fast_food.{suffix}"] - output[f"trade.total.{suffix}"]
        if not gaps[2025]:
            raise ValueError(f"Undefined ratio of {metric} gaps")
        _put(output, f"trade.lead.{metric}", {**gaps, "ratio_pct": 100 * gaps[2019] / gaps[2025]})


def _account(cells, year, code):
    amounts = {line: cells["625-76101", year, stat, code] for line, stat in ACCOUNT_LINES.items()}
    receipts = amounts["receipts"]
    amounts["costs"] = sum(amounts[key] for key in COSTS)
    # Keep the published surplus. The five rounded lines can differ by up to HK$2.5m.
    amounts["residual"] = amounts["surplus"] - receipts + amounts["costs"]
    if abs(amounts["residual"]) > Fraction(5, 2):
        raise ValueError(f"Gross surplus does not reconcile for {code} in {year}")
    amounts["margin"] = 100 * amounts["surplus"] / receipts
    for key in COSTS:
        amounts[f"{key}_share"] = 100 * amounts[key] / receipts
    return amounts


def _bridge(bases, end):
    """An increase in a cost category makes a negative contribution to surplus."""
    start = {key: mean(row[key] for row in bases) for key in end}
    effects = {"receipts": end["receipts"] - start["receipts"],
               "residual": end["residual"] - start["residual"]}
    effects.update({key: start[key] - end[key] for key in COSTS})
    change = end["surplus"] - start["surplus"]
    if sum(effects.values()) != change:
        raise ValueError("Contributions do not reconcile to the change in gross surplus")
    return dict(effects, opening=start["surplus"], closing=end["surplus"], surplus_change=change,
                cost_increase=end["costs"] - start["costs"], margin_change_pp=end["margin"] - start["margin"],
                receipts_pct=_growth(end["receipts"], start["receipts"]),
                costs_pct=_growth(end["costs"], start["costs"]))


def _expense_share(bases, end):
    """Average both orders of changing operating expenses and total receipts."""
    expense, receipts = end["opex"], end["receipts"]
    amount = mean(50 * (expense - row["opex"]) * (1 / receipts + 1 / row["receipts"])
                  for row in bases)
    denominator = mean(50 * (expense + row["opex"]) * (1 / receipts - 1 / row["receipts"])
                       for row in bases)
    change = end["opex_share"] - mean(row["opex_share"] for row in bases)
    if amount + denominator != change:
        raise ValueError("Operating expense share does not reconcile")
    return dict(amount_pp=amount, denominator_pp=denominator, change_pp=change)


def _accounts(cells, output):
    levels = {}
    for year in YEARS:
        levels["total", year] = _account(cells, year, "ind_ASW_56")
        if year == 2025:  # Only the aggregate is available for this year.
            continue
        for group, code in FINANCIAL_GROUPS.items():
            levels[group, year] = _account(cells, year, code)
        for line in ACCOUNT_LINES:
            amount = sum(levels[group, year][line] for group in FINANCIAL_GROUPS)
            if abs(amount - levels["total", year][line]) > 2:
                raise ValueError(f"Financial groups do not reconcile for {line} in {year}")

    for (group, year), account in levels.items():
        _put(output, f"accounts.{group}.{year}", account)
    for span, (years, end) in COMPARISONS.items():
        bases = [levels["total", year] for year in years]
        _put(output, f"bridge.total.{span}", _bridge(bases, levels["total", end]))
    for name, years in BASES.items():
        bases = [levels["total", year] for year in years]
        _put(output, f"expense.{name}", _expense_share(bases, levels["total", 2025]))
    for group in FINANCIAL_GROUPS:
        _put(output, f"bridge.{group}.2018_2024", _bridge([levels[group, 2018]], levels[group, 2024]))


def calculate(rows) -> dict[str, float | int]:
    """Use exact ratios through the final comparison, then convert for display."""
    cells = _read(rows)
    output = {}
    try:
        _trading(cells, output)
        _accounts(cells, output)
    except KeyError as error:
        raise ValueError(f"Missing annual cell {error.args[0]}") from error
    if len(cells) != 352 + 205:
        raise ValueError("Unexpected trading or account observations")
    return {key: int(value) if value.denominator == 1 else float(value)
            for key, value in output.items()}
