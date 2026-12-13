"""Generate self-contained vector figures from the calculated series, with no network or font dependency."""

from html import escape

INK = "#1F2933"
BLUE = "#23557C"
RUST = "#9B4938"
SLATE = "#506578"
RULE = "#D7DFE5"
PAPER = "#FFFFFF"
YEARS = range(2015, 2026)
Numbers = dict[str, float | int]


def number(value: float, places: int = 2, signed: bool = False) -> str:
    """Round only for display, using a true minus."""
    sign = "+" if signed else ""
    return format(value, f"{sign},.{places}f").replace("-", "−")


class Figure:
    """Drawing primitives in one fixed view box, shared by print and web."""

    def __init__(self, key: str, title: str, description: str, units: str):
        self.zh = key.endswith("-zh")
        font = "Source Han Sans HK, PingFang HK" if self.zh else "Source Sans 3"
        marker = f"chart-{key}"
        self.elements = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="700" height="312" viewBox="0 0 700 312"'
            f' role="img" aria-labelledby="{marker}-title {marker}-desc"'
            f' lang="{"zh-HK" if self.zh else "en"}" font-family="{font}, Arial, sans-serif">',
            f'<title id="{marker}-title">{escape(title)}</title>',
            f'<desc id="{marker}-desc">{escape(description)}</desc>',
        ]
        self.text(8, 18, units, size=15, bold=True)

    def text(self, x, y, label, *, anchor="start", size=15, fill=INK, bold=False):
        weight = (500 if self.zh else 600) if bold else 400
        self.elements.append(
            f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" fill="{fill}"'
            f' font-size="{size}" font-weight="{weight}">{escape(str(label))}</text>'
        )

    def line(self, x1, y1, x2, y2, *, color=RULE, width=1, dashed=False):
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.elements.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}"'
            f' stroke="{color}" stroke-width="{width}"{dash}/>'
        )

    def box(self, x, y, width, height, color):
        self.elements.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{width:.2f}" height="{height:.2f}" fill="{color}"/>'
        )

    def dot(self, x, y, color, radius=4):
        self.elements.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" fill="{color}"/>'
        )

    def finish(self, sources: str, method: str) -> str:
        self.line(8, 276, 692, 276)
        self.text(8, 291, f"Census and Statistics Department website · {sources}", size=12, fill=SLATE)
        credit = "Original statistics © Government of the Hong Kong Special Administrative Region"
        self.text(8, 306, f"{credit} · {method}", size=11.5, fill=SLATE)
        return "\n".join([*self.elements, "</svg>", ""])


def annual_series(values: Numbers, key: str) -> str:
    """Annual level paths, with a common 2018 reference only for trading."""
    zh = key == "trade-zh"
    margin = key == "costs"
    if margin:
        series = [("Gross surplus margin", BLUE, [values[f"accounts.total.{y}.margin"] for y in YEARS])]
        title = "Food services gross surplus as a share of total receipts"
        units, lower, upper, step = "Food services gross surplus margin (%)  ·  2015–2025", 0, 8, 2
        desc = " ".join(f"{y} {number(v)}%." for y, v in zip(YEARS, series[0][2]))
        desc += " First release for 2025."
    else:
        names = ("填報單位數目", "食肆實質收益") if zh else ("Reporting units", "Real receipts")
        series = [
            (names[0], RUST, [values[f"trade.total.{y}.units_index"] for y in YEARS]),
            (names[1], BLUE, [values[f"trade.total.{y}.volume_index"] for y in YEARS]),
        ]
        title = "食肆實質收益及填報單位數目" if zh else "Real restaurant receipts and reporting units"
        units = "全年指數（2018年＝100） ·  縱軸由60起" if zh else "Annual index, 2018 = 100  ·  Scale starts at 60"
        lower, upper, step = 60, 110, 10
        desc = " ".join(f"{y} {series[0][2][i]:.1f} / {series[1][2][i]:.1f}." for i, y in enumerate(YEARS))
        desc = f"{names[0]} / {names[1]} — {desc}"
    fig = Figure(key, title, desc, units)
    right = 520 if margin else 545

    def vertical(value):
        return 233 - (value - lower) * 192 / (upper - lower)

    for tick in range(lower, upper + 1, step):
        y = vertical(tick)
        fig.text(36, y + 5, tick, size=14, anchor="end", fill=SLATE)
        fig.line(45, y, right, y, color=SLATE if tick == 100 else RULE, dashed=tick == 100)
    xs = [45 + (y - 2015) * (right - 45) / 10 for y in YEARS]
    for x, year in zip(xs, YEARS):
        fig.text(x, 256, year, size=13, anchor="middle", fill=SLATE)
    for order, (name, color, data) in enumerate(series):
        points = list(zip(xs, map(vertical, data)))
        for (x, y), (nx, ny) in zip(points, points[1:]):
            fig.line(x, y, nx, ny, color=color, width=3)
        for i, (x, y) in enumerate(points):
            if order:
                fig.box(x - 3.5, y - 3.5, 7, 7, color)
            else:
                fig.dot(x, y, color)
            if margin and YEARS[i] in {2018, 2020, 2021, 2023}:
                offset = 22 if YEARS[i] in {2021, 2023} else -12
                fig.text(x, y + offset, f"{data[i]:.2f}%", anchor="middle", fill=color, bold=True)
        end = f"{data[-1]:.2f}%" if margin else f"{data[-1]:.1f}"
        fig.text(right + 13, points[-1][1] - 3, name, fill=color, bold=True, size=14)
        fig.text(right + 13, points[-1][1] + 21, end, fill=color, bold=True, size=21)
    if margin:
        fig.text(right + 13, points[-1][1] + 42, "2025 first release", fill=SLATE, size=13)
        return fig.finish("625-76101", "Study ratio of surplus to receipts")
    return fig.finish("625-68003, 215-16010", "研究按2018年基期換算" if zh else "Study matched units and rebased indices")


def bridge(values: Numbers, key: str) -> str:
    """Signed components of the change in food services gross surplus."""
    zh = key == "bridge-zh"
    divisor, places = (100, 2) if zh else (1000, 3)
    fields = ["opening", "receipts", "compensation", "goods", "opex", "residual", "closing"]
    amounts = [values[f"bridge.total.2022_2023.{field}"] / divisor for field in fields]
    labels = (
        [("2022年", "盈餘總額"), ("總收益", "增加"), ("僱員薪酬", "增加"), ("貨品成本", "增加"),
         ("營運開支", "增加"), ("四捨五入", "調整"), ("2023年", "盈餘總額")]
        if zh else
        [("2022 gross", "surplus"), ("Higher", "receipts"), ("Employee", "compensation"), ("Cost of", "goods sold"),
         ("Operating", "expenses"), ("Source", "rounding"), ("2023 gross", "surplus")]
    )
    title = "盈餘總額變動" if zh else "The change in food services gross surplus"
    units = "按當時價格計算，億港元  ·  2022至2023年" if zh else "Current HK$ billion  ·  2022 to 2023"
    labels_num = [number(x, places, 0 < i < 6) for i, x in enumerate(amounts)]
    desc = units + " · " + " · ".join(f"{a} {b} {val}" for (a, b), val in zip(labels, labels_num))
    fig = Figure(key, title, desc, units)
    fig.line(8, 209, 692, 209, color=SLATE)
    balance = 0
    for i, (amount, value, label) in enumerate(zip(amounts, labels_num, labels)):
        total = i in {0, 6}
        start = 0 if total else balance
        balance = start + amount
        x = 56 + i * 98
        top = 209 - max(start, balance) * divisor * .00535
        height = abs(amount) * divisor * .00535
        if height < 1:
            fig.line(x - 35, top, x + 35, top, color=RUST if amount < 0 else BLUE)
        else:
            fig.box(x - 35, top, 70, height, INK if total else BLUE if amount > 0 else RUST)
        if i < 6:
            level = 209 - balance * divisor * .00535
            fig.line(x + 35, level, x + 63, level, color=SLATE, dashed=True)
        inside = not total and amount < 0 and height > 24
        fig.text(x, top + height / 2 + 5 if inside else top - 9, value, anchor="middle",
                 size=15, fill=PAPER if inside else INK, bold=True)
        for row, line in enumerate(label):
            fig.text(x, 228 + row * 17, line, anchor="middle", size=14 if zh else 13)
    note = "2022年總收益包括疫情援助款項。" if zh else "The 2022 receipts base includes pandemic support."
    fig.text(8, 267, note, size=13, fill=SLATE)
    return fig.finish("625-76101", "研究按盈餘變動分項計算" if zh else "Study reconciliation of signed changes")


def change_bars(values: Numbers, key: str) -> str:
    """Use the same signed, zero-based geometry for both sets of changes."""
    if key == "formats":
        labels = [
            ("fast_food", "Fast food shops"),
            ("non_chinese", "Non-Chinese restaurants"),
            ("miscellaneous", "Miscellaneous eating\nand drinking places"),
            ("chinese", "Chinese restaurants"),
            ("bars", "Bars"),
        ]
        rows = [(name, values[f"trade.{group}.2023_2025.volume_pct"]) for group, name in labels]
        units = "Real restaurant receipts  ·  Change from 2023 to 2025 (%)"
        sources, method = "625-68003", "Study changes in receipt volume indices"
        zero, scale, spacing = 534, 19, 42
    else:
        groups = ["pooled", "1", "2", "3", "4", "5", "6+"]
        labels = ["All households", "1 person", "2 people", "3 people", "4 people", "5 people", "6+ people"]
        rows = [(label, values[f"affordability.{s}.change"]) for label, s in zip(labels, groups)]
        units = "Dining prices relative to median household income  ·  Change from 2018 to 2025 (%)"
        sources, method = "130-06606, E501-1", "Study changes in price-to-income ratios"
        zero, scale, spacing = 353, 22.5, 30
    desc = " ".join(f"{name} {number(v, signed=True)}%." for name, v in rows)
    fig = Figure(key, units, desc.replace("\n", " "), units)
    fig.text(zero, 41, "0", anchor="middle", size=13, fill=SLATE)
    fig.line(zero, 47, zero, 259, color=SLATE)
    for i, (label, value) in enumerate(rows):
        y = 48 + (i + .5) * spacing
        color = BLUE if value > 0 else RUST
        end = zero + value * scale
        lines = label.split("\n")
        bold = key == "affordability" and i == 0
        if bold:
            fig.line(8, y + spacing / 2, 692, y + spacing / 2)
        for j, line in enumerate(lines):
            fig.text(8, y + 5 + j * 16 - (len(lines) - 1) * 8, line, bold=bold)
        fig.box(min(zero, end), y - 8, abs(end - zero), 16, color)
        fig.text(end + (8 if value > 0 else -8), y + 5, number(value, signed=True) + "%",
                 anchor="start" if value > 0 else "end", fill=color, bold=True)
    return fig.finish(sources, method)


def paired_values(values: Numbers, key: str) -> str:
    """Pairs of points share a scale. Two aligned columns repeat the exact display values."""
    if key == "margins":
        groups = [("chinese", "Chinese restaurants"), ("fast_food", "Fast food shops"),
                  ("other", "Other food services")]
        rows = [(name, values[f"accounts.{g}.2018.margin"], values[f"accounts.{g}.2024.margin"])
                for g, name in groups]
        units = "Food services gross surplus margin by financial group (%)"
        headers = "Group", "2018", "2024"
        ticks = range(0, 13, 3)
        sources, method = "625-76101", "Study ratios of gross surplus to receipts"
    elif key == "spending":
        rows = [(s + (" person" if s == "1" else " people"),
                 values[f"hes.{s}.2019.real"], values[f"hes.{s}.2024.real"])
                for s in ["1", "2", "3", "4", "5+"]]
        units = "Monthly dining expenditure per household  ·  HK$ at 2019/20 prices"
        headers = "Household size", "2019/20", "2024/25"
        ticks = range(0, 8001, 2000)
        sources = "HES 2019/20 Table 7 and 2024/25 Table 3.5, E501-1"
        method = "Study pooling and price adjustment"
    else:
        rows = [(f"P{p}", values[f"wage.p{p}.real_change"], values[f"wage.p{p}.dining_change"])
                for p in [5, 10, 15, 20, 25, 50, 75, 90]]
        units = "Hourly wage purchasing power  ·  May–June 2019 to May–June 2025, change (%)"
        headers = "Percentile", "All items", "Dining"
        ticks = range(-8, 13, 4)
        sources, method = "220-23025, E501-1", "Study wage changes at constant prices"

    def display(value):
        if key == "spending":
            return number(value, 0)
        return number(value, signed=key == "pay") + "%"

    def horizontal(value):
        left = 120 if key == "pay" else 190
        return left + (456 - left) * (value - ticks[0]) / (ticks[-1] - ticks[0])

    desc = f"{headers[1]} / {headers[2]}. "
    desc += " ".join(f"{name} {display(a)} / {display(b)}." for name, a, b in rows)
    fig = Figure(key, units, desc, units)
    fig.text(8, 47, headers[0], size=14, fill=SLATE, bold=True)
    fig.dot(509, 42, BLUE, 5)
    fig.text(579, 47, headers[1], size=14, anchor="end", fill=BLUE, bold=True)
    fig.box(611, 37, 10, 10, RUST)
    fig.text(688, 47, headers[2], size=14, anchor="end", fill=RUST, bold=True)
    for tick in ticks:
        x = horizontal(tick)
        fig.text(x, 47, number(tick, 0), size=13, anchor="middle", fill=SLATE)
        fig.line(x, 56, x, 262, color=SLATE if tick == 0 else RULE)
    for i, (label, first, second) in enumerate(rows):
        y = 57 + (i + .5) * 204 / len(rows)
        x0, x1 = horizontal(first), horizontal(second)
        fig.line(x0, y, x1, y, color=SLATE, width=2)
        fig.dot(x0, y, BLUE, 5)
        fig.box(x1 - 5, y - 5, 10, 10, RUST)
        fig.text(8, y + 5, label)
        fig.text(579, y + 5, display(first), anchor="end", fill=BLUE, bold=True)
        fig.text(688, y + 5, display(second), anchor="end", fill=RUST, bold=True)
    return fig.finish(sources, method)


def travel(values: Numbers) -> str:
    """Distinguish the observed share from the range under alternative study allocations."""
    units = "Mainland share of Hong Kong’s travel service imports (%)"
    rows = [(year, values[f"travel.{year}.share"], values[f"travel.{year}.low"],
             values[f"travel.{year}.high"]) for year in (2018, 2024)]
    desc = " ".join(f"{y} all travel {share:.2f}%, excluding study {lo:.2f}% to {hi:.2f}%."
                    for y, share, lo, hi in rows)
    fig = Figure("travel", units, desc, units)

    def horizontal(value):
        return 210 + value * 8.3

    for tick in range(0, 51, 10):
        x = horizontal(tick)
        fig.text(x, 46, tick, anchor="middle", size=13, fill=SLATE)
        fig.line(x, 53, x, 230)
    fig.line(8, 141, 692, 141)
    for i, (year, share, low, high) in enumerate(rows):
        y = 77 + i * 91
        x, lo, hi = map(horizontal, (share, low, high))
        fig.text(8, y + 23, year, bold=True, size=18)
        fig.text(67, y + 5, "All travel")
        fig.dot(x, y, BLUE, 6)
        fig.text(x + 12, y + 5, number(share) + "%", fill=BLUE, bold=True)
        fig.text(67, y + 41, "Excluding study")
        fig.line(lo, y + 36, hi, y + 36, color=RUST, width=4)
        for endpoint in (lo, hi):
            fig.line(endpoint, y + 29, endpoint, y + 43, color=RUST, width=2)
        fig.text(lo - 8, y + 41, number(low) + "%", anchor="end", fill=RUST, bold=True)
        fig.text(hi + 8, y + 41, number(high) + "%", fill=RUST, bold=True)
    fig.text(8, 259, "Ranges allow for all or none of the study spending going to the Mainland.",
             size=14, fill=SLATE)
    return fig.finish("420-57001, 420-57002", "Study shares and allocation bounds")


def render(values: Numbers) -> dict[str, str]:
    """Render each chart from the same unrounded observations used for the published results."""
    return {
        "trade": annual_series(values, "trade"),
        "bridge": bridge(values, "bridge"),
        "trade-zh": annual_series(values, "trade-zh"),
        "bridge-zh": bridge(values, "bridge-zh"),
        "formats": change_bars(values, "formats"),
        "margins": paired_values(values, "margins"),
        "affordability": change_bars(values, "affordability"),
        "spending": paired_values(values, "spending"),
        "pay": paired_values(values, "pay"),
        "travel": travel(values),
        "costs": annual_series(values, "costs"),
    }
