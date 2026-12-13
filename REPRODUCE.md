# Reproduce the statistical results

Install uv 0.13.7 and CPython 3.13.2. Unpack the analysis archive into a fresh directory, or use the full repository root. Run the following from the directory containing pyproject.toml.

```sh
uv sync --locked
uv run --locked --offline python -m reproduce
```

Setup can provision Python if missing. With the pinned interpreter already present, both commands work offline. The lock contains the local project alone. Analysis, tests and vector drawing use the standard library. Do not edit the input files or expected.json to fix a failure. Check the interpreter and compare the affected file with a fresh copy.

The runner checks input SHA-256, dimensions, units, flags, series coverage, signs, duplicates, overlaps and reconciliation. It builds results in memory, runs the tests, checks every expected output digest, writes the named files under results and reads them back. A missing input, changed observation or failed check stops the command. Running again replaces the named outputs. Other files are left alone.

## Find a result

Open results/metrics.csv and search its first column. Numbers retain up to nine decimal places. Display rounding happens after calculation. Changes are percentages unless marked as percentage points (pp), index points or amounts.

| Prefix | Interpretation |
| --- | --- |
| trade | HK$ million nominal, published receipt volume index, count or rebased indices (2018 = 100). A lead is fast food minus total in index points. ratio_pct divides the 2019 gap by its own 2025 gap. |
| accounts | Current HK$ million, with margin and shares in percent. Annual margin changes in points. |
| bridge | HK$ million signed contributions, except cost_increase in cost direction, percentage growth and point changes. Suffix billion divides by 1,000 and yi divides by 100 for 億港元. |
| expense | Amount and denominator contributions to the operating expense share in points. |
| affordability | Household median monthly HK$, ratios indexed to 2018 and percentage changes. Increases in the price-to-income ratio indicate a heavier burden. |
| hes | 2019 and 2024 denote survey start years. Price is the mean dining CPI. Real monthly HK$ per household use 2019/20 prices. Weights in percent. The first year after fixed selects the profile. |
| wage | May–June hourly HK$ at a percentile, price-adjusted indices (2019 = 100), changes in purchasing power. |
| work | Employees in persons, occupation shares in percent, hourly or monthly median HK$ and median weekly hours. |
| jobs | Annual average persons engaged, vacancies and the vacancy rate in percent. |
| domestic, abroad, travel | Chained HK$ million and volume changes, current spending shares and endpoint allocation bounds in percent. |

The two-year base is denoted by 2017avg or avg_2017_2018. Each compares with 2025. Source families refer to the [survey guide](SOURCES.md). Chart filenames describe the subject. The two -zh files use the same inputs as their English counterparts. Local viewing fonts may differ.


## Match a result to a figure

Use results/figure-values.csv for 1,443 numerical entries in the 24 principal displays. Each exhibit code corresponds to the file stem in the figure download. For example, E24 identifies e24-values.csv. Count its first observation as row 1. The last three figure numbers differ from the file numbers. E23, E24 and E25 are printed as Figures 22, 23 and 24. The coverage note on the absence of matched three-way observations in E23 has no calculated row.

The file data/figure-rows.csv contains the matching keys and credits. It contributes no numerical estimates. src/figure_values.py computes the corresponding values from the two observation sets. For E03 leads and E23 wage growth the comparison uses the study’s six-decimal intermediate levels. Machine precision can leave a small residual in identities. Compare against the published decimals with rounding to half the final place.

## Additional measures

Names begin with the family listed in src/extension.py. Growth compares the final level with its reference as a percentage. Signed share decompositions use percentage points. Monetary levels use the source units unless the calculation converts them. mix uses nominal HK$ per establishment. spending uses HK$ per month at 2019/20 prices. staffing uses thousands of employees.

Selected inputs for the published comparisons. Geography of departures and travel purchases cannot identify substitution for Hong Kong restaurant purchases. Historical pay uses two parallel definitions in 2018. Interim 2026 results use matching periods only.

- quarterly · 625-68003
- mix · 625-68003 / 215-16010
- margin_mix · 625-76101
- companies · 625-76101 / 625-76102
- activity · 625-68003 / 215-16010 / 225-27001
- baskets · E501-1
- purchasing · E501-1 / 130-06606
- budgets · 140-09004 / 140-09005 / 140-09006
- spending · HES Tables 9–10, 7–8, 3.5–3.6 / E501-1
- history · AEHS reports 2015 and 2019 / 220-23025 / 220-23015 / E501-1
- peers · 220-23025
- conditions · 220-23015 / 220-23034 / 220-23025
- staffing · 220-23004
- payroll · ASEA 2018 and 2021 reports, Table 1 / 625-76101
- labour · 220-19024 / 210-06405 / 215-16003
- interim · 625-68003 / 625-68004 / 215-16003 / Q3 2026 Tables 1–4
- monitor · 130-06606 / E501-1 / 215-16003 / 210-06405 / 220-19024 / 310-31012
- imports · 410-51031
- rent · RVD Table 3.2
- departures · LCQ9, 17 June 2020 / 650-80006
- overseas · 310-31012
- travel_values · 420-57001 / 420-57002

## Scope of verification

The 1,824 selected cells, source cards, test suite and expected digests travel with the code. The analysis starts at the released cells. The upstream surveys and original files are identified for inspection. They are unnecessary at runtime. Hash agreement verifies a particular edition, without establishing the accuracy of the original surveys or the interpretation.

The website, translations, editorial layout and PDFs are reading copies. The run produces 11 analytical SVGs and two CSVs. The 24 principal publication figures, two summary displays, Appendix, tables, source notes, typography and translations are available for inspection. The command does not typeset them or rebuild every Appendix lookup.

[Attribution and rights](NOTICE.md) · Census and Statistics Department website. Original statistics © Government of the Hong Kong Special Administrative Region. Methods and calculations by the study.
