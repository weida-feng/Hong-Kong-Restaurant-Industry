# Statistical sources and transformations

The statistical snapshot uses 7 and 9 December 2026 records in Hong Kong. The core observations end in 2025 or earlier. Additional observations include matched 2026 periods. Read the status, source flag, period and unit together. A provisional rate can differ from a rate computed from rounded published levels. Source cards give the recorded release where available, the snapshot date and SHA-256 of the upstream response, selected E501-1 member or HES report. Online tables can change.

Read observations.csv as UTF-8. Identify each value by source_id, source_period, source_frequency, statistic, unit and the full dimension_codes JSON object. Y means a year, M a month (including quarter ends) and S a survey round. HES card names include the survey round. A blank dimension denotes an aggregate where applicable.

Use source_locator with the pinned source version. dataSet offsets start at zero. Spreadsheet coordinates and PDF pages start at one. Numeric values retain source units and published precision, without grouping separators. An empty source flag means unmarked. It does not guarantee finality. The r flag marks four current-price rows in 2024–25 and one 2025 volume row in the wider consumption tables.

Credit the Census and Statistics Department website. Original statistics © Government of the Hong Kong Special Administrative Region. Weida Feng selected and normalized the data and calculated all comparisons. Preserve the credits and identify changes when copying.

## Table guide

- [625-68003](https://www.censtatd.gov.hk/en/web_table.html?id=625-68003) · Restaurant receipts. Annual totals and five formats, 2015–25. Current HK$ million and volume index. Rebase each series individually.

- [215-16010](https://www.censtatd.gov.hk/en/web_table.html?id=215-16010) · Annual average establishment stocks, 2015–25. Sum the 20 rounded subclasses in the trading crosswalk. Combined returns can include several outlets.

- [625-76101](https://www.censtatd.gov.hk/en/web_table.html?id=625-76101) · Food services accounts. Five current HK$ million lines, 2015–25 overall and 2015–24 by financial group. All five 2025 lines are first-release estimates. Total receipts include other income and support where recorded.

- [130-06606](https://www.censtatd.gov.hk/en/web_table.html?id=130-06606) · Annual median monthly domestic household cash income in HK$, 2015–25. Empty household size denotes the pooled median. Six sizes end at six or more.

- [cpi-e501](https://www.censtatd.gov.hk/en/data/stat_report/product/D5600001/att/D5600001B2026MM10B.zip) · E501-1, Composite CPI. All items (0) and meals out and takeaway food (1.1). Annual 2015–25, May and June 2019–25, plus dining months spanning both expenditure surveys. Linked categories, with takeaway coverage broadened at the 2019/20 rebasing.

- [510-60001](https://www.censtatd.gov.hk/en/web_table.html?id=510-60001) · All-items Composite CPI cross-check on annual and wage windows. Never average the two sources together.

- [HES 2019/20](https://www.censtatd.gov.hk/en/data/stat_report/product/B1060003/att/B10600082020XXXXB0100.pdf#page=131) · Household Expenditure Survey, Table 7, PDF page 131. Six size bands and overall. Monthly dining per household in HK$ and estimated households. Merge 5 and 6+ by count. October 2019 to September 2020 overlaps pandemic disruption.

- [HES 2024/25](https://www.censtatd.gov.hk/wbr/B1060003/B10600032025XXXX/att/en/B10600032025XXXX.pdf#page=14) · Household Expenditure Survey, Table 3.5, PDF page 14. Five bands and overall, October 2024 to September 2025. Same two measures. Both surveys cover land-based domestic households outside Comprehensive Social Security Assistance and exclude overseas spending. Actual outlays reflect applicable concessions.

- [220-23025](https://www.censtatd.gov.hk/en/web_table.html?id=220-23025) · Annual Earnings and Hours Survey. Food services hourly HK$ at eight percentiles each May–June, 2019–25. Endpoint medians for five activities and two broad occupations, plus occupation counts in thousands. Excludes employees with zero hours during the reference period.

- [220-23004](https://www.censtatd.gov.hk/en/web_table.html?id=220-23004) · Employees in thousands, May–June 2019 and 2025. Total and five activities. Convert to persons and retain printed totals despite rounding.

- [220-23015](https://www.censtatd.gov.hk/en/web_table.html?id=220-23015) · Full-time median monthly HK$, food services and retail, May–June 2025.

- [220-23034](https://www.censtatd.gov.hk/en/web_table.html?id=220-23034) · Full-time median weekly working hours, food services and retail, May–June 2025. Separate medians cannot identify the same worker.

- [215-16003](https://www.censtatd.gov.hk/en/web_table.html?id=215-16003) · Division 56 persons engaged and vacancies, four quarter ends each year in 2015–25. Average stocks before calculating the vacancy rate.

- [310-31012](https://www.censtatd.gov.hk/en/web_table.html?id=310-31012) · Consumption expenditure in the domestic market, chained volume measure in HK$ million, 2018, 2023 and 2025. Compare percentage changes.

- [310-31011](https://www.censtatd.gov.hk/en/web_table.html?id=310-31011) · Current HK$ million, resident expenditure abroad divided by private consumption expenditure, 2015–25.

- [420-57001](https://www.censtatd.gov.hk/en/web_table.html?id=420-57001) · Travel-service imports, all partners, 2018 and 2024, HK$ million. EBOPS 4 covers travel, 040101_MS travellers and 040102_MS students.

- [420-57002](https://www.censtatd.gov.hk/en/web_table.html?id=420-57002) · Mainland China (PCN), travel-service imports, same two years and units. Divide by all travel. Bound non-study allocation using both tables. No meal-specific split.

[Source cards](data/sources.json) · [Data](data/observations.csv) · [Rights](NOTICE.md) · [Output dictionary](REPRODUCE.md)

## Additional inputs

[858 observations](data/extension.csv) · [Definitions, periods, credits and upstream fingerprints](data/extension.json)

Y annual series or survey year. S HES survey round. Q closing month of the calendar quarter. M calendar month. M3M rolling three-month window ending in that month. YTD January through September.

- [130-06606](https://www.censtatd.gov.hk/api/get.php?id=130-06606&lang=en&full_series=1) · General Household Survey pooled median monthly household income, July–September.

- [140-09004](https://www.censtatd.gov.hk/api/get.php?id=140-09004&lang=en&full_series=1) · 2014/15 HES. Meals bought away from home use the older classification.

- [140-09005](https://www.censtatd.gov.hk/api/get.php?id=140-09005&lang=en&full_series=1) · 2019/20 HES. Monthly housing and dining by housing group, October to September. The survey overlaps the onset of the pandemic.

- [140-09006](https://www.censtatd.gov.hk/api/get.php?id=140-09006&lang=en&full_series=1) · 2024/25 HES. Housing budgets include imputed rent where applicable. Expenditure outside Hong Kong is excluded.

- [210-06405](https://www.censtatd.gov.hk/api/get.php?id=210-06405&lang=en&full_series=1) · General Household Survey unemployment by previous industry. M3M means the three-month period ending in the stated month.

- [215-16003](https://www.censtatd.gov.hk/api/get.php?id=215-16003&lang=en&full_series=1) · QSEV quarter-end stocks in food services and retail. EST counts establishments, PE persons engaged, VAC vacancies.

- [215-16010](https://www.censtatd.gov.hk/api/get.php?id=215-16010&lang=en&full_series=1) · Annual persons engaged across the same 20 restaurant subclasses as the core establishment counts.

- [220-19024](https://www.censtatd.gov.hk/api/get.php?id=220-19024&lang=en&full_series=1) · Real payroll per person engaged in food services. The index includes changes in hours and workforce mix.

- [220-23004](https://www.censtatd.gov.hk/api/get.php?id=220-23004&lang=en&full_series=1) · May–June employees in thousands by employment nature. The part-time bridge normalizes five groups using full-time plus part-time counts.

- [220-23015](https://www.censtatd.gov.hk/api/get.php?id=220-23015&lang=en&full_series=1) · May–June median monthly wage. The industry code covers restaurants through 2018 and broader food services from 2019.

- [220-23025](https://www.censtatd.gov.hk/api/get.php?id=220-23025&lang=en&full_series=1) · May–June median hourly wages. OCC occ_new_9_5 combines elementary occupations, services and sales workers. Pre-2019 food industry figures cover restaurants only.

- [220-23034](https://www.censtatd.gov.hk/api/get.php?id=220-23034&lang=en&full_series=1) · May–June median weekly working hours. Full-time and all employees are separate samples.

- [225-27001](https://www.censtatd.gov.hk/api/get.php?id=225-27001&lang=en&full_series=1) · Accommodation and food services real value added per person-hour worked. Broader than the restaurant trading comparison.

- [310-31012](https://www.censtatd.gov.hk/api/get.php?id=310-31012&lang=en&full_series=1) · Chain volume in 2024 prices. CXDM is domestic-market consumption and REA is residents’ expenditure abroad.

- [410-51031](https://www.censtatd.gov.hk/api/get.php?id=410-51031&lang=en&full_series=1) · Food import unit values, EUC 1. Price and import mix can both change this proxy.

- [625-68003](https://www.censtatd.gov.hk/api/get.php?id=625-68003&lang=en&full_series=1) · Original quarterly receipts by restaurant type. Use year-on-year rates when reported for 2026 and the printed levels for 2025 Q4.

- [625-68004](https://www.censtatd.gov.hk/api/get.php?id=625-68004&lang=en&full_series=1) · Original monthly volumes. July–August compares the mean of matched months. September uses published growth.

- [625-76101](https://www.censtatd.gov.hk/api/get.php?id=625-76101&lang=en&full_series=1) · Annual companies and persons engaged. Check all-size controls against Table 625-76102.

- [625-76102](https://www.censtatd.gov.hk/api/get.php?id=625-76102&lang=en&full_series=1) · ASEA companies and persons engaged by company size in 2018 and 2024. A company can operate several outlets.

- [650-80006](https://www.censtatd.gov.hk/api/get.php?id=650-80006&lang=en&full_series=1) · Hong Kong resident departures by control point. Airport and mixed-destination bridge remain separate from the Mainland-only land and rail subtotal.

- [AEHS-2015](https://www.censtatd.gov.hk/en/data/stat_report/product/B1050014/att/B10500142015AN15B0100.pdf) · Restaurants only, all employees. May–June median hourly pay.

- [AEHS-2019](https://www.censtatd.gov.hk/en/data/stat_report/product/B1050014/att/B10500142019AN19B0100.pdf) · Recompiled May–June 2018 median hourly and monthly pay on the expanded food services definition.

- [ASEA-2018](https://www.censtatd.gov.hk/en/data/stat_report/product/B1080014/att/B10800142018AN18B0100.pdf#page=22) · Matched ASEA compensation, employees and persons engaged. Use the published one-decimal HK$ million amounts for this shorter bridge only. No extrapolation to 2025.

- [ASEA-2021](https://www.censtatd.gov.hk/en/data/stat_report/product/B1080014/att/B10800142021AN21B0100.pdf#page=22) · Matched ASEA compensation, employees and persons engaged. Use the published one-decimal HK$ million amounts for this shorter bridge only. No extrapolation to 2025.

- [HES-2014](https://www.censtatd.gov.hk/en/data/stat_report/product/B1060003/att/B10600082015XXXXB0100.pdf) · October 2014 to September 2015. Land-based domestic households outside CSSA. Excludes households away during the reference period.

- [HES-2019](https://www.censtatd.gov.hk/en/data/stat_report/product/B1060003/att/B10600082020XXXXB0100.pdf) · October to September. Dining per member in covered households. Mean size for the open-ended band is estimated from the all-expenditure ratio.

- [HES-2024](https://www.censtatd.gov.hk/wbr/B1060003/B10600032025XXXX/att/en/B10600032025XXXX.pdf) · October to September. Dining per member in covered households. Mean size for the open-ended band is estimated from the all-expenditure ratio.

- [LCQ9](https://www.info.gov.hk/gia/general/202006/17/P2020061700287p.htm) · 2018 resident departures, selected total and control points in reply (1). Counts crossings, including repeat crossings. Drivers and refused landings are excluded.

- [QSR-2026](https://gia.info.gov.hk/general/202611/03/P2026110300397_557531_1_1793689890502.pdf) · Tables 1–3 supply nine-month amounts, indices and published rates, all provisional. Table 4 supplies the separate industry-wide seasonally adjusted Q3 change from Q2, also provisional.

- [cpi-e501](https://www.censtatd.gov.hk/en/data/stat_report/product/D5600001/att/D5600001B2026MM10B.zip) · Linked CPI levels. E501-1 is Composite. E501-2, 3 and 4 are A, B and C. Use the printed 2025 annual inflation rates alongside changes calculated from rounded levels.

- [rvd-3.2m](https://www.rvd.gov.hk/datagovhk/3.2M.csv) · Unweighted annual mean of monthly private retail market rent indices. This does not measure actual restaurant leases.
