"""SWYNEX Task 2: net sales and gross profit by month and category.
Run: python analyze.py   (needs retail-sales-clean.csv from Task 1)"""
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent


def kpis(valid):
    """KPI table per group. `valid` already holds only valid rows (any returned flag)."""
    d = valid.copy()
    d["is_kept"] = d["returned"] == 0           # non-returned rows count for sales
    d["sales"] = d["quantity"] * d["unit_price"] * d["is_kept"]
    d["cost"] = d["quantity"] * d["unit_cost"] * d["is_kept"]
    return d


def summarise(d, keys):
    g = d.groupby(keys).agg(net_sales=("sales", "sum"), cost=("cost", "sum"),
                            valid_transactions=("order_id", "count"),
                            returned_transactions=("returned", "sum")).reset_index()
    g["gross_profit"] = g["net_sales"] - g["cost"]
    g["margin_pct"] = (g["gross_profit"] / g["net_sales"]).where(g["net_sales"] > 0)
    g["return_rate"] = g["returned_transactions"] / g["valid_transactions"]
    return g.drop(columns="cost")


def load_valid(path):
    df = pd.read_csv(path)
    ok = ~(df["invalid_date"] | df["missing_price"] | df["constraint_violation"]
           | df["duplicate_id_conflict"])
    return df, df[ok].copy()


if __name__ == "__main__":
    allrows, valid = load_valid(HERE / "retail-sales-clean.csv")
    valid["month"] = valid["date"].str[:7]
    d = kpis(valid)

    template = summarise(d, ["month", "region", "category"])
    by_cat = summarise(d, ["month", "category"])
    by_month = summarise(d, ["month"])
    by_category = summarise(d, ["category"])
    total = summarise(d.assign(all="ALL"), ["all"])

    excluded = allrows[~allrows["order_id"].isin(valid["order_id"])]
    recon = pd.DataFrame([
        ("Rows in cleaned file (Task 1)", len(allrows)),
        ("Excluded: invalid date", int(allrows["invalid_date"].sum())),
        ("Excluded: missing price", int(allrows["missing_price"].sum())),
        ("Excluded: both (counted once)", int((allrows["invalid_date"] & allrows["missing_price"]).sum())),
        ("Valid rows used", len(valid)),
        ("Returned valid rows (no net sales)", int(valid["returned"].sum())),
        ("Non-returned valid rows", int((valid["returned"] == 0).sum())),
        ("Net sales (total)", round(total["net_sales"].iloc[0], 2)),
        ("Gross profit (total)", round(total["gross_profit"].iloc[0], 2)),
        ("Sum of template net sales", round(template["net_sales"].sum(), 2)),
        ("Template matches total?", abs(template["net_sales"].sum() - total["net_sales"].iloc[0]) < 0.01),
    ], columns=["item", "value"])

    # validation (synthetic rows)
    def t(rows):
        r = pd.DataFrame(rows, columns=["order_id", "date", "region", "category", "quantity",
                                        "unit_price", "unit_cost", "returned"])
        r["month"] = r["date"].str[:7]
        return summarise(kpis(r), ["month", "category"])
    res = []
    a = t([("T1", "2026-01-05", "North", "Office", 2, 100, 60, 0),
           ("T2", "2026-01-06", "North", "Office", 1, 50, 20, 1)])
    exp, obs = "net_sales=200, gross_profit=80, margin=0.4, return_rate=0.5", \
        f"net_sales={a.net_sales[0]:g}, gross_profit={a.gross_profit[0]:g}, margin={a.margin_pct[0]:g}, return_rate={a.return_rate[0]:g}"
    res.append(("T01", "Normal input", exp, obs, "Synthetic: one sold row, one returned row"))
    b = t([("T3", "2026-02-01", "East", "Home", 3, 80, 50, 1)])
    exp, obs = "net_sales=0, margin=N/A, return_rate=1", \
        f"net_sales={b.net_sales[0]:g}, margin={'N/A' if pd.isna(b.margin_pct[0]) else b.margin_pct[0]}, return_rate={b.return_rate[0]:g}"
    res.append(("T02", "Missing or empty input", exp, obs, "Synthetic: all rows returned, so net sales is zero"))
    bad = pd.DataFrame([dict(order_id="T4", date="2026-01-01", region="West", category="Home", quantity=1,
                             unit_price=None, unit_cost=5, returned=0, invalid_date=False,
                             missing_price=True, constraint_violation=False, duplicate_id_conflict=False)])
    bad.to_csv(HERE / "_tmp.csv", index=False)
    _, v = load_valid(HERE / "_tmp.csv"); (HERE / "_tmp.csv").unlink()
    res.append(("T03", "Constraint violation", "valid rows=0",
                f"valid rows={len(v)}", "Synthetic row with no unit_price must be excluded"))
    # real data reconciliation as extra checks
    manual = (valid.loc[valid.returned == 0, "quantity"] * valid.loc[valid.returned == 0, "unit_price"]).sum()
    res.append(("T04", "Total reconciles to raw data", f"net_sales={manual:g}",
                f"net_sales={template['net_sales'].sum():g}", "Independent sum vs sum of month/region/category rows"))
    tests = pd.DataFrame(res, columns=["test_id", "test_case", "expected", "observed", "evidence"])
    tests["pass_fail"] = ["PASS" if e == o else "FAIL" for e, o in zip(tests.expected, tests.observed)]
    tests = tests[["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]]

    r2 = lambda df: df.round({"net_sales": 2, "gross_profit": 2, "margin_pct": 4, "return_rate": 4})
    cols = ["month", "region", "category", "net_sales", "gross_profit", "margin_pct", "return_rate"]
    with pd.ExcelWriter(HERE / "analysis-workbook.xlsx") as xw:
        r2(template)[cols].to_excel(xw, sheet_name="Template", index=False)
        r2(by_cat).to_excel(xw, sheet_name="By month and category", index=False)
        r2(by_month).to_excel(xw, sheet_name="By month", index=False)
        r2(by_category).to_excel(xw, sheet_name="By category", index=False)
        recon.to_excel(xw, sheet_name="Reconciliation", index=False)
        tests.to_excel(xw, sheet_name="Validation", index=False)
        excluded[["order_id", "date", "unit_price", "invalid_date", "missing_price"]].to_excel(xw, sheet_name="Excluded rows", index=False)
    tests.to_csv(HERE / "validation-results.csv", index=False)
    print(recon.to_string(index=False)); print(tests[["test_id", "pass_fail"]].to_string(index=False))
    print(r2(by_month).to_string(index=False)); print(r2(by_category).to_string(index=False))
    print(r2(by_cat).to_string(index=False))
