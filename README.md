# SWYNEX Task 2: Analyze sales and margins

Simulated retail profitability project. All data is fictional practice data.

## Workflow
`retail-sales-raw.csv` -> `clean.py` (Task 1) -> `retail-sales-clean.csv` -> `analyze.py` -> `analysis-workbook.xlsx`, `validation-results.csv`

## How to run
Requires Python 3.

    pip install pandas openpyxl
    python clean.py
    python analyze.py

## KPI definitions used (from the KPI Definitions sheet)
- Net sales = sum(quantity x unit_price) for valid, non-returned rows
- Gross profit = net sales - sum(quantity x unit_cost) for the same rows
- Gross margin % = gross profit / net sales (N/A if net sales is 0)
- Return rate = returned valid transactions / all valid transactions

## Valid rows
The 500 cleaned rows from Task 1, minus rows flagged with an invalid date or a missing price (17 rows; 1 row has both problems and is counted once). 483 valid rows remain.

## Reconciliation
| Item | Value |
|---|---|
| Cleaned rows | 500 |
| Excluded (invalid date or missing price) | 17 |
| Valid rows used | 483 |
| Returned valid rows (no net sales) | 39 |
| Non-returned valid rows | 444 |
| Net sales | 699,180.00 |
| Gross profit | 244,662.88 |
| Gross margin | 35.0% |

The month/region/category rows add up exactly to the total net sales.

## Findings
- Net sales were highest in March (150,400) and lowest in January (122,380).
- Margin was highest in February (37.1%) and lowest in March (33.1%).
- Home had the highest sales (190,450) and margin (36.0%). Office had the lowest margin (33.9%).
- Home in March (29.2%) and Electronics in April (30.6%) had the weakest margins, and Home in February the strongest (41.4%).
- Return rate was highest in February (11.7%) and lowest in May (4.0%).
- Electronics had the highest return rate by category (10.1%), Office the lowest (6.0%).

## Assumptions
- Rows with an invalid date cannot be placed in a month, and rows with a missing price cannot give sales, so both are excluded and listed on the "Excluded rows" sheet.
- Returned rows count in the return rate but add nothing to net sales or gross profit.
- Month comes from the date (YYYY-MM).

## Validation
Four cases in `validation-results.csv` and the Validation sheet: normal input, all-returned (zero sales gives N/A margin), a row with a missing price, and a reconciliation of the total. Tests 1 to 3 use synthetic rows.

## Limitations
- 17 of 500 rows are excluded, so the totals understate real sales.
- Only about 5 months of data, so no seasonal conclusions.
- Monthly groups are small (about 17 to 29 transactions), so single-month differences may be noise.
