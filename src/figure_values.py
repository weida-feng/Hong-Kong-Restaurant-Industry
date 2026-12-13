"""Convert the analytical series to the units and coordinates of the report figures."""
import csv
import io

from . import extension as e, demand, trading


def calculate(core, v):
    """Keep the published rounding sequence for the E03 leads and E23 pay changes."""
    data = e.Cells(core + e.read_extra())
    def price(y, section, basket='composite'):
        return float(data.price(y, section, basket))
    known = {}
    for y in range(2015, 2026):
        for q in range(1, 5):
            for tail, variable in (('', 'index'), ('-year-on-year', 'yoy')):
                if variable == 'yoy' and y == 2015:
                    continue
                known[f'E02-{y}-Q{q}{tail}'] = v[f'quarterly.{y}.q{q}.{variable}']
        for name, section in (('general', '0'), ('dining', '1.1')):
            known[f'E10-{y}-{name}_price_index'] = v[f'affordability.{name}.{y}.index']
            known[f'E10-{y}-{name}_cpi_published'] = price(y, section)
            known[f'E10-{name}-annual-rate'] = v[f'baskets.{name}.published_2025']
            known[f'E10-{name}-change'] = v[f'affordability.{name}.change']
        for display, key in [('dining_to_income', 'pooled'), ('relative_dining_price', 'relative_price'), ('real_income', 'real_income')]:
            known[f'E11-{y}-{display}_index'] = v[f'affordability.{key}.{y}.index']
        known[f'E11-{y}-median_monthly_household_income_hkd'] = v[f'affordability.pooled.{y}.income']
        for group in ('legacy', 'expanded'):
            if f'history.{group}.{y}.real' in v:
                known[f'E23-{group}_hourly-{y}'] = v[f'history.{group}.{y}.real']
                known[f'E23-{group}_hourly-{y}-nominal'] = v[f'history.{group}.{y}.hourly']
        known[f'E23-affordability-{y}'] = v[f'affordability.pooled.{y}.index']
        known[f'E23-margin-{y}'] = v[f'accounts.total.{y}.margin']
        known[f'E23-all-items-cpi-{y}'] = v[f'history.prices.{y}.general']
        known[f'E23-dining_cpi_published-{y}'] = price(y, '1.1')
        known[f'E23-median_monthly_household_income_hkd-{y}'] = v[f'affordability.pooled.{y}.income']
        for m in ('receipts', 'surplus'):
            known[f'E23-margin-{y}-{m}_hkd_million'] = v[f'accounts.total.{y}.{m}']
        for name, key in [('persons_engaged', 'engaged'), ('vacancies', 'vacancies')]:
            known[f'E23-{name}-{y}'] = v[f'labour.food.{y}.{key}_index']
            known[f'E23-{name}-{y}-level'] = v[f'labour.food.{y}.{key}']
    for b in (2020, 2021, 2023):
        for m in ('affordability', 'expanded_hourly', 'margin', 'persons_engaged', 'vacancies'):
            x, y = [known[f'E23-{m}-{i}'] for i in (b - 1, b)]
            known[f'E23-change-{b - 1}-{b}-{m}'] = y - x if m == 'margin' else (y / x - 1) * 100
    known.update({'N01-level': v['quarterly.2023.q1.index'], 'E10-2020-sensitivity': v['baskets.relative_since_2020'], 'E10-cumulative-gap': v['affordability.dining.change'] - v['affordability.general.change'], 'E10-relative-change': v['affordability.relative_price.change']})
    for c in 'ABC':
        known['E10-basket-' + c] = v[f'baskets.{c}.change']
        for y in (2018, 2025):
            known[f'E10-CPI-{c}-{y}-relative_dining_price_index_2018'] = 100 if y == 2018 else v[f'baskets.{c}.relative_index']
            for n, s in [('all_items', '0'), ('dining', '1.1')]:
                known[f'E10-CPI-{c}-{y}-{n}_cpi_published'] = price(y, s, c)
    for name, key in [('relative', 'relative_price'), ('income', 'real_income'), ('proxy', 'pooled')]:
        known[f'E11-{name}-change'] = v[f'affordability.{key}.change']
    for n, k in [('relative_price_contribution_log_points', 'prices'), ('real_income_contribution_log_points', 'income'), ('dining_to_income_log_points', 'total'), ('prices-share', 'price_share'), ('income-share', 'income_share')]:
        known['E11-N02-' + n] = v['purchasing.2018_2025.' + k]
    for a, b in [(2018, 2025), (2018, 2019), (2019, 2022), (2022, 2023), (2023, 2025)]:
        for name, key in [('within', 'within'), ('mix', 'mix'), ('type-sum', 'total'), ('published', 'published'), ('residual', 'residual')]:
            known['E05-' + ('' if (a, b) == (2018, 2025) else f'{a}-{b}-') + name] = v[f'mix.{a}_{b}.{key}']
    for s in ['direct', 'accumulated']:
        known[f'E05-{s}-share'] = v[f'mix.{s}_share']
    for y in range(2019, 2026):
        for peer in ('retail', 'cleaning', 'security', 'all_industries'):
            for n, k in [('', 'gap'), ('-peer_hourly_hkd', 'wage'), ('-food_hourly_hkd', 'food')]:
                known[f'E14-{y}-{peer}{n}'] = v[f'peers.{y}.{peer}.{k}']
    for a, b in ((2019, 2025), (2022, 2023)):
        for g in ('', 'tea_cafes', 'chinese', 'non_chinese', 'fast_food', 'other'):
            prefix = f'E17-{a}–{b}-' + (g + '-' if g else '')
            key = f'staffing.{a}_{b}.' + (g + '.' if g else '')
            fields = {'start_weight_pct': 'start_weight', 'end_weight_pct': 'end_weight', 'start_part_time_share_pct': 'start', 'end_part_time_share_pct': 'end'} if g else {'start_share_pct': 'start', 'end_share_pct': 'end', 'full_time': 'full_time', 'part_time': 'part_time', 'change_pp': 'change'}
            fields.update(within_format_pp='within', between_format_pp='between')
            for n, k in fields.items():
                known[prefix + n] = v[key + k]
            if not g:
                known[prefix + 'residual_pp'] = v[key + 'change'] - v[key + 'within'] - v[key + 'between']
    for y, label in ((2019, '2019-20'), (2024, '2024-25')):
        known['E20-' + label + '-count'] = v[f'spending.{y}.overall.count']
        known['E20-' + label + '-fixed'] = v[f'spending.{y}.fixed_change']
    known['E20-nominal'] = v['spending.aggregate.nominal_change']
    for mode in ('average', 'aggregate'):
        for n, k in [('start', 'first'), ('end', 'last'), ('change', 'change'), ('composition', 'composition'), ('within_size', 'within'), ('household_count', 'count')]:
            for suffix in ('', '_share'):
                key = f'spending.{mode}.{k}' + suffix
                if key in v:
                    known[f'E20-{mode}-{n}' + suffix.replace('_', '-')] = v[key]
        components = [v[f'spending.{mode}.{k}'] for k in ['within', 'composition'] + (['count'] if mode == 'aggregate' else [])]
        known[f'E20-{mode}-residual'] = v[f'spending.{mode}.change'] - sum(components)
    known['E20-display-difference'] = sum((round(c / 1000000.0, 2) for c in components)) - round(v['spending.aggregate.change'] / 1000000.0, 2)
    for n, k in [('ytd', 'ytd.growth'), ('year-on-year', 'q3.growth'), ('2018', 'ytd.vs_2018'), ('2017-2018', 'ytd.vs_2017avg'), ('2019', 'ytd.vs_2019'), ('seasonal', 'q3.seasonal')]:
        known['E24-' + n] = v['interim.total.' + k]
        if n == 'seasonal':
            continue
        x = v['interim.total.' + k.split('.')[0] + '.level']
        known['E24-' + n + '-current_value'] = x
        known['E24-' + n + '-reference_value'] = x / (1 + known['E24-' + n] / 100) if n[0] == '2' else v['interim.total.' + k.split('.')[0] + '.prior']
    for n, k in [('2025-q4', 'q4_2025'), ('2026-q1', 'q1'), ('2026-q2', 'q2'), ('2026-q3', 'q3'), ('2026-ytd', 'ytd'), ('N06-july-august', 'jul_aug'), ('N06-september', 'sep')]:
        if not n.startswith('N06'):
            known['E25-breadth-' + n] = v['interim.breadth.' + k]
        for g in e.FORMATS:
            if n.startswith('N06') and g != 'chinese':
                continue
            for a, b in [('', 'growth'), ('-current_value', 'level'), ('-reference_value', 'prior')]:
                known['E25-' + n + ('' if n.startswith('N06') else '-' + g) + a] = v[f'interim.{g}.{k}.{b}']
    for b in (2020, 2021, 2023):
        known[f'E23-change-{b - 1}-{b}-expanded_hourly'] = v[f'history.expanded.{b}.level_based_change']
    for g in e.FORMATS:
        known['E25-2025-q4-' + g + '-published-rate'] = v[f'interim.{g}.q4_2025.published']
    from statistics import mean
    for y in trading.YEARS:
        for label, z in [('nominal_receipts', 'nominal'), ('real_receipts', 'volume'), ('establishment_count', 'units'), ('real_receipts_per_establishment', 'per_unit')]:
            known[f'E01-{y}-{label}'] = v[f'trade.total.{y}.{z}_index']
        for g in e.FORMATS:
            level = v[f'trade.{g}.{y}.per_unit_index']
            known[f'E03-{y}-{g}'] = level
            known[f'E03-{y}-{g}-gap'] = round(level, 6) - round(v[f'trade.total.{y}.per_unit_index'], 6)
            for n, m in [('receipts', 'volume'), ('stock', 'units'), ('per-unit', 'per_unit')]:
                known[f'E04-{g}-{n}'] = v[f'trade.{g}.2023_2025.{m}_pct']
        known[f'E03-{y}-gap'] = known[f'E03-{y}-fast_food-gap']
        if y == 2025:
            known['E03-lead-share'] = 100 * known['E03-2019-fast_food-gap'] / known['E03-2025-fast_food-gap']
        for n, m in [('compensation', 'compensation'), ('goods_sold', 'goods'), ('operating_expenses', 'opex'), ('surplus', 'surplus'), ('surplus_identity_residual', 'residual'), ('receipts', 'receipts')]:
            amount = v[f'accounts.total.{y}.{m}']
            known[f'E06-{y}-{n}-amount'] = amount
            known[f'E06-{y}-{n}'] = 100 * amount / v[f'accounts.total.{y}.receipts']
        known[f'E06-{y}-unallocated'] = -known[f'E06-{y}-surplus_identity_residual']
        for m, key, stat, dims in [('persons_engaged', 'engaged', 'PE', {'SEX': ''}), ('vacancies', 'vacancies', 'VAC', {})]:
            known[f'E16-{y}-{m}'] = v[f'labour.food.{y}.{key}_index']
            known[f'E16-{y}-{m}-stock'] = v[f'jobs.{y}.{key}']
            known[f'E16-{m}-change'] = v[f'jobs.{key}.change']
            for q in range(1, 5):
                known[f'E16-{y}-Q{q}-{m}'] = float(data('215-16003', y * 100 + 3 * q, stat, 'No.', IND='ind_56', **dims))
        known[f'E21-budget-{y}'] = v[f'abroad.{y}.share']
        for n, g in (('abroad', 'REA'), ('pce', 'PCE')):
            known[f'E21-nominal_{n}-{y}'] = float(data('310-31011', y, 'CUR', e.HKM, GDP_COMPONENT=g))
    known['E06-margin-change'] = v['accounts.total.2025.margin'] - v['accounts.total.2018.margin']
    known['E16-vacancies-2019-change'] = known['E16-2019-vacancies'] - 100
    for a, b in ((2018, 2019), (2022, 2023)):
        for n, k in [('base_surplus', 'opening'), ('receipts_change', 'receipts'), ('compensation_contribution', 'compensation'), ('goods_sold_contribution', 'goods'), ('opex_contribution', 'opex'), ('identity_residual_change', 'residual'), ('end_surplus', 'closing'), ('surplus_change', 'surplus_change')]:
            known[f'E07-{a}-{b}-{n}_hkd_million'] = v[f'bridge.total.{a}_{b}.{k}']
    for name, years in trading.BASES.items():
        label = '2017-2018' if name == '2017avg' else name
        prefix = 'E08-' + label + '-'
        for n, k in [('cost_amount_effect_pp', 'amount_pp'), ('receipts_denominator_effect_pp', 'denominator_pp'), ('cost_share_change_pp', 'change_pp')]:
            known[prefix + n] = v[f'expense.{name}.{k}']
        for n, k in [('hkd_million', 'opex'), ('per_100', 'opex_share')]:
            known[prefix + 'base_cost_' + n] = mean((v[f'accounts.total.{y}.{k}'] for y in years))
            known[prefix + 'end_cost_' + n] = v[f'accounts.total.2025.{k}']
        known[prefix + 'cost_change_hkd_million'] = known[prefix + 'end_cost_hkd_million'] - known[prefix + 'base_cost_hkd_million']
    for g in ('chinese', 'fast_food'):
        for n, k in [('receipts_change', 'receipts'), ('cost_change', 'opex'), ('surplus_change', 'surplus'), ('opex_contribution', 'opex')]:
            known[f'E09-{g}-{n}_hkd_million'] = (v[f'accounts.{g}.2024.{k}'] - v[f'accounts.{g}.2018.{k}']) * (-1 if n == 'opex_contribution' else 1)
        for n, y in [('base', 2018), ('end', 2024)]:
            known[f'E09-{g}-{n}_surplus_margin_pct'] = v[f'accounts.{g}.{y}.margin']
    for n in ('pooled', '1', '2', '3', '4', '5', '6_and_over'):
        k = '6+' if n == '6_and_over' else n
        known['E12-' + n] = v[f'affordability.{k}.change']
        for y in (2018, 2025):
            known[f'E12-{n}-{y}-median'] = v[f'affordability.{k}.{y}.income']
    for y in demand.PAY_YEARS:
        for n, k in [('nominal_hourly_index_2019', 'nominal'), ('real_hourly_index_2019', 'real'), ('dining_purchasing_power_index_2019', 'dining')]:
            known[f'E13-{y}-{n}'] = v[f'wage.p50.{y}.{k}_index'] if k != 'nominal' else 100 * v[f'wage.p50.{y}.nominal'] / v['wage.p50.2019.nominal']
            known[f'E13-change-{n}'] = v[f'wage.p50.{k}_change']
        known[f'E13-{y}-nominal-hourly-wage'] = v[f'wage.p50.{y}.nominal']
        for n, s in [('all_items', '0'), ('dining', '1.1')]:
            known[f'E13-{y}-mean_{n}_cpi'] = mean((price(100 * y + m, s) for m in (5, 6)))
            for l, m in [('may', 5), ('june', 6)]:
                known[f'E13-{y}-{l}_{n}_cpi'] = price(100 * y + m, s)
    for cutoff in demand.PERCENTILES:
        for n, key in [('real_wage', 'real'), ('dining_purchasing_power', 'dining')]:
            known[f'E15-{cutoff}-{n}_change_pct'] = v[f'wage.p{cutoff}.{key}_change']
        for y in (2019, 2025):
            known[f'E15-{cutoff}-hourly_wage_{y}_hkd'] = v[f'wage.p{cutoff}.{y}.nominal']
            known[f'E15-{y}-dispersion'] = v[f'history.{y}.dispersion']
    for n, y in [('historical', 2018), ('reopening', 2023)]:
        known[f'E18-{n}-domestic'] = v[f'domestic.{y}.change']
        known[f'E18-{n}-trade'] = v[f'trade.total.{y}_2025.volume_pct']
        known[f'E18-{n}-domestic-reference_value'] = v[f'domestic.{y}.level']
        known[f'E18-{n}-domestic-end_value'] = v['domestic.2025.level']
    known['E18-trade-2019'] = v['trade.total.2018_2019.volume_pct']
    for y, label in [(2019, '2019-20'), (2024, '2024-25')]:
        prefix = 'E19-' + label + '-'
        for s in ('1', '2', '3', '4', '5+'):
            known[prefix + 'normalised_share-' + s] = v[f'hes.{s}.{y}.weight'] / 100
            known[prefix + 'real_per_household-' + s] = v[f'hes.{s}.{y}.real']
            for n, k in [('households', 'count'), ('nominal_per_household', 'household'), ('nominal_per_member', 'member'), ('real_per_member', 'real_member')]:
                known[prefix + n + '-' + s] = v[f'spending.{y}.{s}.{k}']
            if s != '5+':
                known[prefix + 'mean_size-' + s] = int(s)
            elif y == 2019:
                known[prefix + 'mean_size-' + s] = known[prefix + 'nominal_per_household-' + s] / known[prefix + 'nominal_per_member-' + s]
            elif 'spending.2024.5+.mean_size' in v:
                known[prefix + 'mean_size-' + s] = v['spending.2024.5+.mean_size']
        known[prefix + 'small_share'] = sum((v[f'hes.{s}.{y}.weight'] for s in ('1', '2')))
        for i in range(12):
            known[prefix + 'cpi-' + str(i + 1)] = price((y + (i + 9) // 12) * 100 + (i + 9) % 12 + 1, '1.1')
    for y in (2018, 2024):
        known['E21-mainland-' + str(y)] = v[f'travel.{y}.share']
        for n, k in [('all_travel', 'total'), ('mainland', 'mainland'), ('other_destinations', 'elsewhere')]:
            known[f'E21-imports-{y}-{n}_hkd_mn'] = v[f'travel_values.{y}.{k}']
            known[f'E21-mix-{n}_hkd_mn'] = v[f'travel_values.{k}.difference']
        for n, s in [('study', '040102_MS'), ('nonstudy', '040101_MS')]:
            known[f'E21-imports-{y}-{n}_hkd_mn'] = float(data('420-57001', y, 'MS', e.HKM, EBOPS=s))
    for key in ('min', 'max'):
        known['E21-range-' + key] = v['abroad.' + key]
    known['E21-early-overseas'] = v['overseas.2015_2018.change']
    known['E21-early-trade'] = 100 * (v['trade.total.2018.volume'] / v['trade.total.2015.volume'] - 1)
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(["exhibit", "row", "measure_id", "value", "source_and_changes"])
    with open("data/figure-rows.csv", encoding="utf-8", newline="") as guide:
        for r in csv.DictReader(guide):
            key = r["measure_id"]
            value = float(known[key])
            writer.writerow([r["exhibit"], r["row"], key, format(value, ".15g"),
                             r["source_and_changes"]])
    return table.getvalue().encode()
