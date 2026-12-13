"""Additional tables for the historical analysis and the separate interim update.

Inputs retain the unit and reporting period of each source. A year-quarter is
stored as YYYYMM with its closing month, as in the statistical tables. Changes
are percentages, differences between two shares are percentage points.
"""

import csv
import json
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from statistics import mean

from . import demand, trading


INPUTS = ("data/extension.csv", "data/extension.json")
COUNT = 858
REFERENCES = {
    "quarterly": "625-68003",
    "mix": "625-68003 / 215-16010",
    "margin_mix": "625-76101",
    "companies": "625-76101 / 625-76102",
    "activity": "625-68003 / 215-16010 / 225-27001",
    "baskets": "E501-1",
    "purchasing": "E501-1 / 130-06606",
    "budgets": "140-09004 / 140-09005 / 140-09006",
    "spending": "HES Tables 9–10, 7–8, 3.5–3.6 / E501-1",
    "history": "AEHS reports 2015 and 2019 / 220-23025 / 220-23015 / E501-1",
    "peers": "220-23025",
    "conditions": "220-23015 / 220-23034 / 220-23025",
    "staffing": "220-23004",
    "payroll": "ASEA 2018 and 2021 reports, Table 1 / 625-76101",
    "labour": "220-19024 / 210-06405 / 215-16003",
    "interim": "625-68003 / 625-68004 / 215-16003 / Q3 2026 Tables 1–4",
    "monitor": "130-06606 / E501-1 / 215-16003 / 210-06405 / 220-19024 / 310-31012",
    "imports": "410-51031",
    "rent": "RVD Table 3.2",
    "departures": "LCQ9, 17 June 2020 / 650-80006",
    "overseas": "310-31012",
    "travel_values": "420-57001 / 420-57002",
}
GOV = "© Government of the Hong Kong Special Administrative Region"
CREDITS = {
    "interim": f"Census and Statistics Department website and Government release of 3 November 2026 · {GOV}",
    "rent": f"Rating and Valuation Department, DATA.GOV.HK · {GOV}",
    "departures": f"Security Bureau and Immigration Department, Census and Statistics Department website · {GOV}",
}
CREDITS = {key: f"{credit} · Weida Feng, matched series and calculations" for key, credit in CREDITS.items()}
CPI_UNIT = "Index (2019-10 to 2020-09 = 100)"
HKM = "HK$ million"
PAY = "50th percentile (HK$)"
RATE = "Year-on-year % change"
FOOD = demand.FOOD
RETAIL = "ind_AEHS_6"
OCC = "occ_new_9_5"
FORMATS = {name: item[0] for name, item in trading.FORMATS.items()} | {"total": ""}


def read_extra():
    """Validate the supplemental row count, credits and published statuses."""
    with Path(INPUTS[0]).open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    cards = json.loads(Path(INPUTS[1]).read_bytes())["sources"]
    if len(rows) != COUNT or {r["source_id"] for r in rows} != cards.keys():
        raise ValueError("Incomplete additional series or source notes")
    flags = {"": "unmarked", "r": "revised", "p": "provisional", "P": "provisional"}
    for row in rows:
        card = cards[row["source_id"]]
        if (not row["source_locator"] or row["credit"] != card["credit"]
                or flags.get(row["source_flag"]) != row["revision_status"]
                or row["source_frequency"] not in card["frequencies"]):
            raise ValueError(f"Inconsistent source details in {row['source_id']}")
    return rows


def coordinate(source, period, statistic, unit, codes):
    return source, str(period), statistic, unit, tuple(sorted(codes.items()))


class Cells:
    """Read exact fractions by table, source period, measure, unit and dimensions."""

    def __init__(self, rows):
        self.cells, self.used = {}, set()
        for row in rows:
            key = coordinate(row["source_id"], row["source_period"], row["statistic"],
                             row["unit"], json.loads(row["dimension_codes"]))
            if key in self.cells:
                raise ValueError(f"Duplicate observation {key}")
            self.cells[key] = Fraction(row["value"])

    def __call__(self, source, period, statistic, unit, **codes):
        key = coordinate(source, period, statistic, unit, codes)
        if key not in self.cells:
            raise ValueError(f"Missing observation {key}")
        self.used.add(key)
        return self.cells[key]

    def price(self, period, section, basket="composite"):
        return self("cpi-e501", period, "CPI", CPI_UNIT, basket=basket, section=section)


def pct(first, last):
    return 100 * (last / first - 1)


def put(out, prefix, **metrics):
    for name, value in metrics.items():
        out[f"{prefix}.{name}"] = value


def bridge(first, last):
    """Split a change in a weighted average using symmetric endpoint weights.

    Rows are pairs of weights and levels. The weights must sum to one in
    each period. This identity also applies to part-time and surplus shares.
    """
    if first.keys() != last.keys() or any(sum(w for w, x in rows.values()) != 1 for rows in (first, last)):
        raise ValueError("Incompatible partitions for the decomposition")
    effects = {}
    for g, (w0, x0) in first.items():
        w1, x1 = last[g]
        effects[g] = ((w1 + w0) * (x1 - x0) / 2, (x1 + x0) * (w1 - w0) / 2)
    within, mix = map(sum, zip(*effects.values()))
    start, end = (sum(w * x for w, x in rows.values()) for rows in (first, last))
    if within + mix != end - start:
        raise ValueError("Decomposition does not close")
    return start, end, within, mix, effects


def quarterly(data, out):
    levels = {(y, q): data("625-68003", y * 100 + 3 * q, "VOL_IDX_RR", "Index", REST_GRP="")
              for y in trading.YEARS for q in range(1, 5)}
    for (y, q), level in levels.items():
        key = f"quarterly.{y}.q{q}"
        put(out, key, volume=level, index=100 * level / levels[2018, q])
        if y > 2015:
            put(out, key, yoy=pct(levels[y - 1, q], level))


def composition(data, out):
    """Keep nominal receipts per reporting unit separate from financial margins."""
    partition, published = {}, {}
    for y in trading.YEARS:
        units = {g: sum(data("215-16010", y, "EST", "No.", IND="ind_" + code) for code in codes)
                 for g, (_, codes) in trading.FORMATS.items()}
        receipts = {g: data("625-68003", y, "VAL_RR", HKM, REST_GRP=c) * 1_000_000 for g, c in FORMATS.items()}
        total = sum(units.values())
        partition[y] = {g: (n / total, receipts[g] / n) for g, n in units.items()}
        published[y] = receipts["total"] / total
    stages = [(2018, 2019), (2019, 2022), (2022, 2023), (2023, 2025)]
    parts = {}
    for a, b in [*stages, (2018, 2025)]:
        start, end, within, mix, effects = bridge(partition[a], partition[b])
        key = f"mix.{a}_{b}"
        actual = published[b] - published[a]
        put(out, key, within=within, mix=mix, total=end-start, published=actual, residual=actual-(end-start))
        for name, (w, m) in effects.items():
            put(out, key + "." + name, within=w, mix=m)
        parts[a, b] = mix
    total = out["mix.2018_2025.total"]
    put(out, "mix", direct_share=100 * parts[2018, 2025] / total,
        accumulated_share=100 * sum(parts[stage] for stage in stages) / total)
    for y, groups in partition.items():
        fixed = sum(partition[2018][g][0] * value for g, (_, value) in groups.items())
        put(out, f"mix.{y}", fixed_2018=fixed, published=published[y])

    for y in range(2015, 2025):
        codes = trading.FINANCIAL_GROUPS | {"total": "ind_ASW_56"}
        sales = {g: data("625-76101", y, "TR", HKM, IND=code) for g, code in codes.items()}
        margins = {g: 100 * data("625-76101", y, "GS", HKM, IND=code) / sales[g] for g, code in codes.items()}
        denominator = sum(sales[g] for g in trading.FINANCIAL_GROUPS)
        partition[y] = {g: (sales[g] / denominator, margins[g]) for g in trading.FINANCIAL_GROUPS}
        published[y] = margins["total"]
    for a, b in [(2018, 2024), (2018, 2019), (2019, 2022), (2022, 2023), (2023, 2024)]:
        start, end, within, mix, effects = bridge(partition[a], partition[b])
        key = f"margin_mix.{a}_{b}"
        fixed = sum(partition[2018][g][0] * (partition[b][g][1] - partition[a][g][1]) for g in effects)
        put(out, key, within=within, mix=mix, fixed_2018=fixed, total=end-start,
            residual=published[b]-published[a]-(end-start))
        for name, (w, m) in effects.items():
            put(out, key + "." + name, within=w, mix=m)


def companies(data, out):
    """Read company counts and persons engaged in the same ASEA population."""
    codes = {"food": "ind_ASW_56", "chinese": trading.FINANCIAL_GROUPS["chinese"],
             "fast_food": trading.FINANCIAL_GROUPS["fast_food"]}
    bands = {"all": "", "under10": "<10", "10_49": "10-49", "50_99": "50-99",
             "100_199": "100-199", "200_499": "200-499", "500plus": "500_and_over"}
    for group, industry in codes.items():
        for band, code in bands.items():
            key = f"companies.{group}.{band}"
            for y in (2018, 2024):
                counts = {}
                for name, stat in (("count", "HC"), ("persons", "PE_ASEA")):
                    counts[name] = data("625-76102", y, stat, "Number", IND=industry, PE_GRP=code)
                    if not code and counts[name] != data("625-76101", y, stat, "Number", IND=industry):
                        raise ValueError(f"Company controls disagree in {y}")
                put(out, f"{key}.{y}", **counts, average=counts["persons"] / counts["count"])
            for metric in ("count", "persons", "average"):
                a, b = (out[f"{key}.{y}.{metric}"] for y in (2018, 2024))
                put(out, f"{key}.{metric}", change=pct(a, b), difference=b-a)


def household_prices(data, out):
    for basket in ("A", "B", "C", "composite"):
        relative = {}
        for y in (2018, 2025):
            dining, general = (data.price(y, section, basket) for section in ("1.1", "0"))
            put(out, f"baskets.{basket}.{y}", dining=dining, general=general)
            relative[y] = dining / general
        put(out, f"baskets.{basket}", relative_index=100 * relative[2025] / relative[2018],
            change=pct(relative[2018], relative[2025]))
    for name, section in (("dining", "1.1"), ("general", "0")):
        rate = data("cpi-e501", 2025, "CPI", RATE, basket="composite", section=section)
        put(out, "baskets." + name, published_2025=rate)
    price = {y: data.price(y, "1.1") / data.price(y, "0") for y in trading.YEARS}
    income = {y: data("130-06606", y, "MED_DH_INC", "HK$", HHSIZE="") / data.price(y, "0") for y in trading.YEARS}
    out["baskets.relative_since_2020"] = pct(price[2020], price[2025])
    # The log of a ratio is the difference of the logs. Calculate the terms
    # before rounding to avoid losing the identity in displayed percentages.
    def log_points(ratio):
        with localcontext() as context:
            context.prec = 36
            return (Decimal(ratio.numerator) / Decimal(ratio.denominator)).ln() * 100
    for a, b in ((2015, 2018), (2018, 2019), (2019, 2022), (2022, 2023), (2023, 2025), (2018, 2025)):
        p, i = log_points(price[b] / price[a]), log_points(income[a] / income[b])
        put(out, f"purchasing.{a}_{b}", prices=p, income=i, total=p+i, price_share=100*p/(p+i), income_share=100*i/(p+i))


def budgets(data, out):
    """HES amounts in monthly HK$ and shares of the published budget."""
    housing = {"all": "", "public": "1", "subsidised": "2", "private": "3_temp"}
    for y, table in ((2014, "140-09004"), (2019, "140-09005"), (2024, "140-09006")):
        for group, code in housing.items():
            if y == 2014 and code:
                continue
            total = data(table, y, "AVG_HOUSE_EXPD", "HK$", GROUP="", LQTYPE=code)
            for item, section in (("dining", f"{y}_1"), ("housing", "S2")):
                dims = dict(GROUP=section, LQTYPE=code)
                amount = data(table, y, "AVG_HOUSE_EXPD", "HK$", **dims)
                share = data(table, y, "AVG_HOUSE_EXPD", "%", **dims)
                put(out, f"budgets.{y}.{group}.{item}", amount=amount, share=share, total=total)
    # This older classification stays outside the two-round expenditure bridge.
    put(out, "budgets.2014.all", households=data("HES-2014", "2014/15", "households", "households", size="overall"))


def spending(data, out):
    """Use the same two survey windows and size pooling as the household module."""
    for size in ("1", "2", "3", "4", "5", "6+", "overall"):
        count = data("HES-2014", "2014/15", "households", "households", size=size)
        household = data("HES-2014", "2014/15", "dining_household", "HK$ per household per month", size=size)
        member = data("HES-2014", "2014/15", "dining_member", "HK$ per member per month", size=size)
        put(out, f"spending.2014.{size}", count=count, household=household, member=member)
    profiles, n, nominal = {}, {}, {}
    for y, wave, sizes in ((2019, "2019/20", ("1", "2", "3", "4", "5", "6+")),
                           (2024, "2024/25", ("1", "2", "3", "4", "5+"))):
        counts = {s: data("HES", wave, "households", "households", size=s) for s in sizes}
        amounts = {s: data("HES", wave, "dining_household", "HK$ per household per month", size=s) for s in sizes}
        n[y] = data("HES", wave, "households", "households", size="overall")
        months = [y*100 + m for m in (10, 11, 12)] + [(y+1)*100 + m for m in range(1, 10)]
        prices = mean(data.price(m, "1.1") for m in months)
        members = {s: data(f"HES-{y}", wave, "dining_member", "HK$ per member per month", size=s)
                   for s in (*sizes, "overall")}
        put(out, f"spending.{y}.overall", count=n[y], member=members["overall"])
        if y == 2019:
            reference = prices
            # Impute mean size for 6+ from the all-expenditure ratio.
            # Pool spending over members separately from the household weights.
            size6 = (data("HES-2019", wave, "all_household", "HK$ per household per month", size="6+")
                     / data("HES-2019", wave, "all_member", "HK$ per member per month", size="6+"))
            persons = 5 * counts["5"] + size6 * counts["6+"]
            members["5+"] = sum(counts[s] * amounts[s] for s in ("5", "6+")) / persons
            for size in ("5", "6+"):
                put(out, f"spending.2019.{size}", member=members[size], household=amounts[size], count=counts[size])
            amounts["5+"] = sum(counts[s] * amounts[s] for s in ("5", "6+")) / (counts["5"] + counts["6+"])
            counts["5+"] = counts.pop("5") + counts.pop("6+")
            mean_size = persons / counts["5+"]
        else:
            mean_size = (data("HES-2024", wave, "all_household", "HK$ per household per month", size="5+")
                         / data("HES-2024", wave, "all_member", "HK$ per member per month", size="5+"))
        out[f"spending.{y}.5+.mean_size"] = mean_size
        profiles[y] = {s: (c / sum(counts.values()), amounts[s] * reference / prices) for s, c in counts.items()}
        nominal[y] = sum(w * amounts[s] for s, (w, _) in profiles[y].items()) * n[y]
        for s in counts:
            put(out, f"spending.{y}.{s}", count=counts[s], household=amounts[s], member=members[s],
                real_member=members[s] * reference / prices)
    first, last, within, mix, effects = bridge(profiles[2019], profiles[2024])
    for s, (w, m) in effects.items():
        put(out, "spending.size." + s, within=w, composition=m)
    put(out, "spending.average", first=first, last=last, change=last-first, within=within, composition=mix,
        within_share=100*within/(last-first), composition_share=100*mix/(last-first))
    for y, profile in profiles.items():
        out[f"spending.{y}.fixed_change"] = sum(
            w * (profiles[2024][g][1] - profiles[2019][g][1]) for g, (w, _) in profile.items())
    out["spending.aggregate.nominal_change"] = nominal[2024] - nominal[2019]
    change = last*n[2024] - first*n[2019]
    count = (n[2024] - n[2019]) * (first + last) / 2
    components = dict(count=count, within=within*mean(n.values()), composition=mix*mean(n.values()))
    if sum(components.values()) != change:
        raise ValueError("Aggregate expenditure bridge does not close")
    put(out, "spending.aggregate", first=first*n[2019], last=last*n[2024], change=change, **components)
    for component, value in components.items():
        out[f"spending.aggregate.{component}_share"] = 100 * value / change


def pay_history(data, out):
    """Use May–June prices. Preserve the two distinct observations for 2018."""
    prices = {}
    for y in trading.YEARS:
        prices[y] = {name: mean(data.price(100*y + m, code) for m in (5, 6))
                     for name, code in (("real", "0"), ("dining", "1.1"))}
        put(out, f"history.prices.{y}", general=prices[y]["real"], dining=prices[y]["dining"])
    for group, years in (("legacy", range(2015, 2019)), ("expanded", range(2018, 2026))):
        key = "history." + group
        for y in years:
            if y == 2015:
                hourly = data("AEHS-2015", y, "HW", PAY, industry="restaurants")
            elif group == "expanded" and y == 2018:
                hourly = data("AEHS-2019", y, "HW", PAY, industry="food_services")
            else:
                hourly = data("220-23025", y, "HW", PAY, IND=FOOD, OCC="")
            if group == "expanded" and y == 2018:
                monthly = data("AEHS-2019", y, "MW", PAY, industry="food_services")
            else:
                monthly = data("220-23015", y, "MW", PAY, IND=FOOD, EMP_NATURE="")
            put(out, f"{key}.{y}", hourly=hourly, monthly=monthly,
                real_monthly=monthly * prices[2015]["real"] / prices[y]["real"])
            for name, deflator in prices[y].items():
                out[f"{key}.{y}.{name}"] = hourly * prices[2015][name] / deflator
        intervals = [(2015, 2018)] if group == "legacy" else [
            (2018, 2019), (2018, 2025), (2019, 2025), (2019, 2022), (2022, 2023), (2023, 2025), (2024, 2025)]
        for a, b in intervals:
            for name in ("hourly", "real", "dining", "real_monthly"):
                out[f"{key}.{a}_{b}.{name}"] = pct(out[f"{key}.{a}.{name}"], out[f"{key}.{b}.{name}"])


    # The joint comparison uses published six-decimal real wage levels.
    # The core wage series keeps the ratios at full precision instead.
    for y in (2020, 2021, 2023):
        a, b = (round(out[f"history.expanded.{t}.real"], 6) for t in (y-1, y))
        out[f"history.expanded.{y}.level_based_change"] = pct(a, b)
    for y in (2019, 2025):
        p10, p90 = (data("220-23025", y, "HW", f"{p}th percentile (HK$)", IND=FOOD, OCC="") for p in (10, 90))
        out[f"history.{y}.dispersion"] = p90 / p10


def compensation(data, out):
    """Decompose the matched ASEA annual compensation bill in HK$ million."""
    employees, bill, per_employee = {}, {}, {}
    for y in (2018, 2021):
        source = f"ASEA-{y}"
        employees[y] = data(source, y, "employees", "Number", IND="ind_ASW_56")
        bill[y] = data(source, y, "COMP", HKM, IND="ind_ASW_56")
        engaged = data(source, y, "PE_ASEA", "Number", IND="ind_ASW_56")
        if (engaged != data("625-76101", y, "PE_ASEA", "Number", IND="ind_ASW_56")
                or abs(bill[y] - data("625-76101", y, "COMP", HKM, IND="ind_ASW_56")) > Fraction(1, 2)
                or employees[y] > engaged):
            raise ValueError(f"ASEA employee comparison failed for {y}")
        per_employee[y] = bill[y] / employees[y]
        put(out, f"payroll.{y}", employees=employees[y], bill=bill[y], persons_engaged=engaged,
            per_employee=per_employee[y]*1_000_000)
    headcount = mean(per_employee.values()) * (employees[2021] - employees[2018])
    average = mean(employees.values()) * (per_employee[2021] - per_employee[2018])
    if headcount + average != bill[2021] - bill[2018]:
        raise ValueError("Compensation contributions do not reconcile")
    put(out, "payroll", headcount=headcount, average=average, change=headcount+average,
        headcount_pct=pct(employees[2018], employees[2021]), average_pct=pct(per_employee[2018], per_employee[2021]))


def pay_comparisons(data, out):
    peer_codes = {"retail": RETAIL, "cleaning": "ind_AEHS_14.3", "security": "ind_AEHS_14.2", "all_industries": ""}
    for y in demand.PAY_YEARS:
        food = data("220-23025", y, "HW", PAY, IND=FOOD, OCC=OCC)
        for name, industry in peer_codes.items():
            peer = data("220-23025", y, "HW", PAY, IND=industry, OCC=OCC)
            put(out, f"peers.{y}.{name}", food=food, wage=peer, gap=pct(peer, food), difference=food-peer)
    for group, industry in (demand.INDUSTRIES | {"retail": RETAIL}).items():
        for y in (2019, 2025):
            if group == "other":
                continue
            key = f"conditions.{group}.{y}"
            pay = data("220-23025", y, "HW", PAY, IND=industry, OCC="")
            selected = data("220-23025", y, "HW", PAY, IND=industry, OCC=OCC)
            put(out, key, hourly=pay, occupation=selected, retail_gap=pct(out[f"peers.{y}.retail.wage"], selected))
            for name, nature in (("all", ""), ("full_time", "1")):
                args = dict(IND=industry, EMP_NATURE=nature)
                monthly = data("220-23015", y, "MW", PAY, **args)
                hours = data("220-23034", y, "WWH", "50th percentile (Hours)", **args)
                put(out, f"{key}.{name}", monthly=monthly, hours=hours)


def staffing(data, out):
    """Decompose the part-time percentage using counts in thousands."""
    profiles, sensitivity, sector = {}, {}, {}
    for y in demand.PAY_YEARS:
        groups = {}
        for g, industry in demand.INDUSTRIES.items():
            total, full, part = (data("220-23004", y, "EE", "Number ('000)", IND=industry, EMP_NATURE=code)
                                 for code in ("", "1", "2"))
            if abs(full+part-total) > Fraction(3, 20):
                raise ValueError(f"Employment counts disagree in {y}, {g}")
            put(out, f"staffing.{g}.{y}", full=full, part=part, printed=total, printed_share=100*part/total)
            if g == "food":
                sector[y] = full, part
            else:
                groups[g] = total, full + part, 100 * part / (full + part)
        n = sum(row[1] for row in groups.values())
        printed = sum(row[0] for row in groups.values())
        profiles[y] = {g: (ft_pt / n, share) for g, (_, ft_pt, share) in groups.items()}
        sensitivity[y] = {g: (count / printed, share) for g, (count, _, share) in groups.items()}
    for a, b in ((2019, 2025), (2019, 2020), (2019, 2022), (2022, 2023), (2023, 2025), (2024, 2025)):
        key = f"staffing.{a}_{b}"
        put(out, key, full_time=sector[b][0]-sector[a][0], part_time=sector[b][1]-sector[a][1])
        for partition, suffix in ((profiles, ""), (sensitivity, ".printed")):
            start, end, within, mix, effects = bridge(partition[a], partition[b])
            put(out, key+suffix, start=start, end=end, within=within, between=mix, change=end-start)
            if not suffix:
                for name, (w, m) in effects.items():
                    put(out, f"{key}.{name}", within=w, between=m, start=partition[a][name][1],
                        end=partition[b][name][1], start_weight=100*partition[a][name][0],
                        end_weight=100*partition[b][name][0])


def labour(data, out):
    for y in trading.YEARS:
        periods = [y*100 + k for k in (3, 6, 9, 12)]
        for name, ind, previous in (("food", "ind_56", "4.2.2"), ("retail", "ind_47", "4.1")):
            if name == "retail" and y not in (2019, 2025):
                continue
            engaged = mean(data("215-16003", p, "PE", "No.", IND=ind, SEX="") for p in periods)
            vacancies = mean(data("215-16003", p, "VAC", "No.", IND=ind) for p in periods)
            unemployment = data("210-06405", y, "UR", "(%)", PIND=previous)
            put(out, f"labour.{name}.{y}", engaged=engaged, vacancies=vacancies,
                rate=100*vacancies/(vacancies+engaged), unemployment=unemployment)
        out[f"labour.food.{y}.payroll"] = mean(
            data("220-19024", p, "RIPCP", "Index", IND="ind_WAGE_payroll_56") for p in periods)
    for y in trading.YEARS:
        for field in ("engaged", "vacancies"):
            level = out[f"labour.food.{y}.{field}"]
            out[f"labour.food.{y}.{field}_index"] = 100 * level / out[f"labour.food.2018.{field}"]
    for name, years in (("2015", [2015]), *trading.BASES.items()):
        for series in ("engaged", "vacancies", "rate", "payroll"):
            a = mean(out[f"labour.food.{y}.{series}"] for y in years)
            b = out[f"labour.food.2025.{series}"]
            out[f"labour.food.vs_{name}.{series}"] = b-a if series == "rate" else pct(a, b)


def activity(data, out):
    """Restaurant trading per person and official value added per hour differ in scope."""
    for y in (2022, 2023):
        pe = sum(data("215-16010", y, "PE", "No.", IND="ind_" + code)
                 for _, codes in trading.FORMATS.values() for code in codes)
        volume = data("625-68003", y, "VOL_IDX_RR", "Index", REST_GRP="")
        lpi = data("225-27001", y, "LPI", "Index", ECON_ACT="5")
        put(out, f"activity.{y}", persons=pe, per_person=volume/pe, productivity=lpi)
    for metric in ("per_person", "productivity"):
        out[f"activity.{metric}.change"] = pct(out[f"activity.2022.{metric}"], out[f"activity.2023.{metric}"])
    for y in (2023, 2025):
        out[f"rent.{y}"] = mean(data("rvd-3.2m", y*100+m, "rent_index", "Index (1999 = 100)")
                                for m in range(1, 13))
        out[f"imports.{y}"] = data("410-51031", y, "UVI_IM", "Index", EUC="1")
    for series in ("rent", "imports"):
        out[f"{series}.change"] = pct(out[f"{series}.2023"], out[f"{series}.2025"])


def overseas(data, out):
    """Use only designated land and rail points for the Mainland subtotal."""
    common = ("LWCP", "LMCSLCP", "ERLWKCP", "LMCCP", "MKTCP", "SBCP")
    for y, table, additional in ((2018, "LCQ9", ("HUNG_HOM", "STKCP")), (2025, "650-80006", ("HYWBCP", "STKCP"))):
        def count(code):
            return data(table, y, "HKPASS_DEP", "Number", CONTROL_P=code)
        mainland = sum(count(code) for code in common + additional)
        put(out, f"departures.{y}", all_points=count(""), mainland_land_rail=mainland,
            airport=count("AIRPORT"), mixed_bridge=count("HKZMBCP"))
    for y in (2018, 2024):
        total = data("420-57001", y, "MS", HKM, EBOPS="4")
        mainland = data("420-57002", y, "MS", HKM, EBOPS="4", PARTNER="PCN")
        put(out, f"travel_values.{y}", mainland=mainland, elsewhere=total-mainland, total=total)
    for region in ("mainland", "elsewhere", "total"):
        a, b = (out[f"travel_values.{y}.{region}"] for y in (2018, 2024))
        put(out, "travel_values." + region, difference=b-a, change=pct(a, b))
    for y in (2015, 2018, 2019, 2023, 2024, 2025):
        out[f"overseas.{y}.level"] = data("310-31012", y, "CON", HKM, GDP_COMPONENT="REA")
    out["overseas.2015_2018.change"] = pct(out["overseas.2015.level"], out["overseas.2018.level"])
    for y in (2018, 2019, 2023, 2024):
        out[f"overseas.{y}.change"] = pct(out[f"overseas.{y}.level"], out["overseas.2025.level"])


def interim(data, out):
    """Compare original QSR levels with like windows, retaining reported rates."""
    windows = {"q4_2025": 202512, "q1": 202603, "q2": 202606, "q3": 202609}
    breadth = dict.fromkeys((*windows, "ytd"), 0)
    for group, code in FORMATS.items():
        def quarter(period, unit="Index"):
            return data("625-68003", period, "VOL_IDX_RR", unit, REST_GRP=code)

        def press(stat, unit):
            return data("QSR-2026", "2026Q1-Q3", stat, unit, REST_GRP=code)

        key = "interim." + group
        for window, period in windows.items():
            current, prior = quarter(period), quarter(period-100)
            # Q4 is calculated from the earlier printed levels. For Q1–Q3
            # the November release supplies its own year-on-year rates.
            rate = pct(prior, current) if period == 202512 else quarter(period, RATE)
            put(out, f"{key}.{window}", level=current, prior=prior, growth=rate)
            if group != "total" and rate > 0:
                breadth[window] += 1
        out[f"{key}.q4_2025.published"] = quarter(202512, RATE)
        ytd = press("VOL_IDX_RR", "Index")
        rate = press("VOL_IDX_RR", RATE)
        means = {y: mean(quarter(100*y + k) for k in (3, 6, 9)) for y in (2017, 2018, 2019, 2025, 2026)}
        if abs(means[2026] - ytd) > Fraction(1, 10):
            raise ValueError(f"Quarterly and nine-month volume disagree for {group}")
        put(out, key + ".ytd", level=ytd, prior=means[2025], growth=rate,
            vs_2018=pct(means[2018], ytd), vs_2019=pct(means[2019], ytd),
            vs_2017avg=pct(mean((means[2017], means[2018])), ytd))
        nominal = press("VAL_RR", HKM)
        nominal_yoy = press("VAL_IDX_RR", RATE)
        prior = sum(data("625-68003", p, "VAL_RR", HKM, REST_GRP=code) for p in (202503, 202506, 202509))
        put(out, key + ".ytd", nominal=nominal, nominal_growth=nominal_yoy, prior_nominal=prior)
        if group != "total" and rate > 0:
            breadth["ytd"] += 1
        if group in ("chinese", "total", "non_chinese", "fast_food"):
            def month(period, unit="Index"):
                return data("625-68004", period, "VOL_IDX_RR", unit, REST_GRP=code)
            before, after = (mean(month(100*y+m) for m in (7, 8)) for y in (2025, 2026))
            put(out, key + ".jul_aug", prior=before, level=after, growth=pct(before, after))
            put(out, key + ".sep", prior=month(202509), level=month(202609), growth=month(202609, RATE))
    put(out, "interim.breadth", **breadth)
    out["interim.total.q3.seasonal"] = data("QSR-2026", "2026Q3", "VOL_IDX_RR", "Seasonally adjusted % change",
                                               REST_GRP="")
    # The coverage weight excludes the published industry aggregate.
    values = {g: out[f"interim.{g}.ytd.prior_nominal"] for g in trading.FORMATS}
    growing = sum(v for g, v in values.items() if out[f"interim.{g}.ytd.growth"] > 0)
    out["interim.breadth.nominal_share"] = 100 * growing / sum(values.values())

    for y in (2017, 2018, 2019, 2025, 2026):
        periods = (y*100+3, y*100+6)
        stock = mean(data("215-16003", p, "EST", "No.", IND="ind_56") for p in periods)
        volume = mean(data("625-68003", p, "VOL_IDX_RR", "Index", REST_GRP="") for p in periods)
        put(out, f"interim.h1.{y}", stock=stock, volume=volume, per_unit=100*volume/stock)
    for metric in ("stock", "volume", "per_unit"):
        for name, years in (trading.BASES | {"2025": (2025,)}).items():
            base = mean(out[f"interim.h1.{y}.{metric}"] for y in years)
            out[f"interim.h1.{metric}.vs_{name}"] = pct(base, out[f"interim.h1.2026.{metric}"])


def monitoring(data, out):
    """Preserve separate reference windows for each interim indicator."""
    for y in (2025, 2026):
        price, general = (mean(data.price(y*100+m, section) for m in (7, 8, 9)) for section in ("1.1", "0"))
        income = data("130-06606", y*100 + 9, "MED_DH_INC", "HK$", HHSIZE="")
        put(out, f"monitor.q3.{y}", dining=price, general=general, income=income, real_income=income/general,
            affordability=price/income)
        engaged = data("215-16003", y*100+6, "PE", "No.", IND="ind_56", SEX="")
        vacancies = data("215-16003", y*100+6, "VAC", "No.", IND="ind_56")
        put(out, f"monitor.june.{y}", engaged=engaged, vacancies=vacancies, rate=100*vacancies/(engaged+vacancies))
        unemployment = data("210-06405", y*100+10, "UR", "(%)", PIND="4.2.2")
        count = data("210-06405", y*100+10, "UE", "No. ('000)", PIND="4.2.2")
        put(out, f"monitor.aug_oct.{y}", unemployment=unemployment, thousands=count)
    for period, fields in (("q3", ("dining", "general", "income", "real_income", "affordability")),
                           ("june", ("engaged", "vacancies", "rate")), ("aug_oct", ("unemployment", "thousands"))):
        for name in fields:
            a, b = (out[f"monitor.{period}.{y}.{name}"] for y in (2025, 2026))
            out[f"monitor.{period}.{name}"] = b-a if name in ("unemployment", "rate") else pct(a, b)
    out["monitor.q2.payroll"] = data("220-19024", 202606, "RIPCP", RATE, IND="ind_WAGE_payroll_56")
    for name, component in (("domestic", "CXDM"), ("abroad", "REA")):
        out[f"monitor.q3.{name}"] = data("310-31012", 202609, "CON", RATE, GDP_COMPONENT=component)


def metrics(data):
    out = {}
    for section in (quarterly, composition, companies, household_prices, budgets, spending,
                    pay_history, compensation, pay_comparisons, staffing, labour, activity, overseas, interim, monitoring):
        section(data, out)
    return {name: float(value) for name, value in out.items()}


def evaluate(core, extra):
    """Keep the core sample fixed and reject unused supplemental inputs."""
    if len(core) != 966 or len(extra) != COUNT:
        raise ValueError("Unexpected input count")
    data = Cells(core + extra)
    result = metrics(data)
    if set(data.cells) - data.used - set(Cells(core).cells):
        raise ValueError("Supplement contains unused rows")
    return result


def calculate(rows):
    return evaluate(rows, read_extra())
