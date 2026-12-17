import pandas as pd

ID_COLUMNS = {
    "orders": "order_id",
    "invoices": "invoice_id",
    "payments": "payment_id",
    "expenses": "expense_id",
    "customers": "customer_id",
}
DATE_COLUMNS = {
    "orders": "order_date",
    "invoices": "invoice_date",
    "payments": "payment_date",
    "expenses": "expense_date",
}
AMOUNT_COLUMNS = {
    "orders": ["order_amount"],
    "invoices": ["taxable_amount", "gst_amount", "total_amount"],
    "payments": ["amount"],
    "expenses": ["amount"],
}


def validate_month_data(month_name, data):
    clean = {}
    issues = []

    for kind, df in data.items():
        if df.empty:
            clean[kind] = df.copy()
            continue

        work = df.copy()
        id_col = ID_COLUMNS.get(kind)

        if id_col:
            missing = work[id_col].isna() | (work[id_col].astype(str).str.strip() == "")
            for _, row in work[missing].iterrows():
                issues.append(issue(row, kind, f"Missing {id_col}; row excluded"))
            work = work[~missing].copy()

            dup = work[id_col].astype(str).duplicated(keep="first")
            for _, row in work[dup].iterrows():
                issues.append(issue(row, kind, f"Duplicate {id_col} within workbook; duplicate row excluded"))
            work = work[~dup].copy()

        date_col = DATE_COLUMNS.get(kind)
        if date_col:
            bad_date = work[date_col].isna()
            for _, row in work[bad_date].iterrows():
                issues.append(issue(row, kind, f"Invalid or missing {date_col}; row excluded"))
            work = work[~bad_date].copy()

            # Each workbook belongs to its YYYY-MM folder. Prevent transactions
            # from silently appearing in the wrong monthly report.
            wrong_month = work[date_col].dt.strftime("%Y-%m") != month_name
            for _, row in work[wrong_month].iterrows():
                issues.append(issue(row, kind, f"{date_col} does not match folder {month_name}; row excluded"))
            work = work[~wrong_month].copy()

        for col in AMOUNT_COLUMNS.get(kind, []):
            bad = work[col].isna() | (work[col] < 0)
            for _, row in work[bad].iterrows():
                issues.append(issue(row, kind, f"Invalid or negative {col}; row excluded"))
            work = work[~bad].copy()

        if kind == "payments" and not work.empty:
            work["payment_type"] = work["payment_type"].astype(str).str.strip().str.upper()
            bad_type = ~work["payment_type"].isin(["RECEIVED", "PAID"])
            for _, row in work[bad_type].iterrows():
                issues.append(issue(row, kind, "payment_type must be RECEIVED or PAID; row excluded"))
            work = work[~bad_type].copy()

        if kind == "invoices" and not work.empty:
            if "invoice_type" not in work.columns:
                work["invoice_type"] = "SALE"
            work["invoice_type"] = work["invoice_type"].fillna("SALE").astype(str).str.strip().str.upper()
            bad_type = ~work["invoice_type"].isin(["SALE", "CREDIT_NOTE"])
            for _, row in work[bad_type].iterrows():
                issues.append(issue(row, kind, "invoice_type must be SALE or CREDIT_NOTE; row excluded"))
            work = work[~bad_type].copy()

        clean[kind] = work

    return clean, issues


def issue(row, kind, message):
    return {
        "month": "",
        "file_type": kind,
        "source_file": row.get("_source_file", ""),
        "source_row": row.get("_source_row", ""),
        "issue": message,
    }
