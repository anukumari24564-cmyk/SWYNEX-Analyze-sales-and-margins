"""SWYNEX Task 1: clean transaction records. Run: python clean.py"""
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent
NUMBERS = ["quantity", "unit_price", "unit_cost", "returned"]


def clean(raw):
    """Return (cleaned table, quality log). All input columns are text."""
    df = raw.copy()
    log = []

    def note(row, issue, original, action):
        # row + 2 = line number in the CSV file (line 1 is the header)
        log.append({"source_line": row + 2, "order_id": df.at[row, "order_id"],
                    "issue": issue, "original_value": original, "action": action})

    # 1. Fix extra spaces and capital letters in text
    for col in ["order_id", "date", "region", "category"]:
        fixed = df[col].str.strip()
        if col in ("region", "category"):
            fixed = fixed.str.capitalize()
        for row in df.index[df[col].notna() & (df[col] != fixed)]:
            note(row, f"untidy {col}", repr(df.at[row, col]), f"changed to '{fixed[row]}'")
        df[col] = fixed

    # 2. Remove exact duplicate rows (keep the first one)
    repeated = df.duplicated()
    for row in df.index[repeated]:
        note(row, "duplicate row", df.at[row, "order_id"], "removed")
    df = df[~repeated].copy()

    # Same ID but different details: flag it, do not guess which is right
    df["duplicate_id_conflict"] = df["order_id"].duplicated(keep=False)
    for row in df.index[df["duplicate_id_conflict"]]:
        note(row, "conflicting order_id", df.at[row, "order_id"], "kept and flagged")

    # 3. Invalid or missing dates: leave blank and flag
    dates = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    df["invalid_date"] = dates.isna()
    for row in df.index[df["invalid_date"]]:
        note(row, "invalid date", df.at[row, "date"], "set to blank and flagged")
    df["date"] = dates.dt.strftime("%Y-%m-%d")

    # 4. Missing prices: flag, never invent a value
    df["missing_price"] = df["unit_price"].fillna("").str.strip() == ""
    for row in df.index[df["missing_price"]]:
        note(row, "missing unit_price", "", "left blank and flagged")

    # 5. Impossible numbers
    num = df[NUMBERS].apply(pd.to_numeric, errors="coerce")
    bad = (~(num["quantity"] > 0) | (num["quantity"] % 1 != 0)
           | (num["unit_price"] <= 0) | (~df["missing_price"] & num["unit_price"].isna())
           | ~(num["unit_cost"] >= 0) | ~num["returned"].isin([0, 1]))
    df["constraint_violation"] = bad
    for row in df.index[bad]:
        note(row, "constraint violation", str(df.loc[row, NUMBERS].to_dict()), "kept and flagged")
    df[NUMBERS] = num

    columns = ["source_line", "order_id", "issue", "original_value", "action"]
    return df, pd.DataFrame(log, columns=columns)


def sample(**changes):
    """A synthetic (made-up) one-row input used for testing."""
    row = dict(order_id="TEST-1", date="2026-01-10", region="North", category="Office",
               quantity="2", unit_price="100", unit_cost="60", returned="0")
    row.update(changes)
    return pd.DataFrame([row])


def validate():
    results = []

    def check(test_id, case, expected, observed, evidence):
        results.append({"test_id": test_id, "test_case": case, "expected": expected,
                        "observed": observed,
                        "pass_fail": "PASS" if expected == observed else "FAIL",
                        "evidence": evidence})

    out, log = clean(sample())
    check("T01", "Normal input", "rows=1, issues=0", f"rows={len(out)}, issues={len(log)}",
          "Synthetic valid row passed to clean()")

    out, _ = clean(sample(unit_price=None))
    check("T02", "Missing or empty input", "rows=1, flagged=True, price blank=True",
          f"rows={len(out)}, flagged={out['missing_price'].iloc[0]}, "
          f"price blank={out['unit_price'].isna().iloc[0]}",
          "Synthetic row with no unit_price")

    out, _ = clean(sample(quantity="-3"))
    check("T03", "Constraint violation", "rows=1, flagged=True",
          f"rows={len(out)}, flagged={out['constraint_violation'].iloc[0]}",
          "Synthetic row with quantity=-3")
    return pd.DataFrame(results)


if __name__ == "__main__":
    raw = pd.read_csv(HERE / "retail-sales-raw.csv", dtype=str)
    cleaned, log = clean(raw)
    tests = validate()
    cleaned.to_csv(HERE / "retail-sales-clean.csv", index=False)
    log.to_csv(HERE / "quality-log.csv", index=False)
    tests.to_csv(HERE / "validation-results.csv", index=False)

    print("Rows before:", len(raw))
    print("Rows after:", len(cleaned))
    print(log["issue"].value_counts().to_string())
    print("Constraint violations:", cleaned["constraint_violation"].sum())
    print(tests[["test_id", "test_case", "pass_fail"]].to_string(index=False))
