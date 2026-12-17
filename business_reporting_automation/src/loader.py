from pathlib import Path
import pandas as pd

from src.io_utils import read_workbook

SPECS = {
    "orders": {
        "required": ["order_id", "order_date", "customer_id", "order_amount"],
        "dates": ["order_date"], "amounts": ["order_amount"],
    },
    "invoices": {
        "required": ["invoice_id", "invoice_date", "order_id", "customer_id",
                     "taxable_amount", "gst_amount", "total_amount"],
        "dates": ["invoice_date"], "amounts": ["taxable_amount", "gst_amount", "total_amount"],
    },
    "payments": {
        "required": ["payment_id", "payment_date", "payment_type", "amount"],
        "dates": ["payment_date"], "amounts": ["amount"],
    },
    "expenses": {
        "required": ["expense_id", "expense_date", "category", "amount"],
        "dates": ["expense_date"], "amounts": ["amount"],
    },
    "customers": {
        "required": ["customer_id", "customer_name"],
        "dates": [], "amounts": [],
    },
}


def load_month_folder(month_dir: Path):
    data, issues = {}, []
    for name, spec in SPECS.items():
        df, file_issues = read_workbook(
            month_dir / f"{name}.xlsx",
            spec["required"],
            date_columns=spec["dates"],
            amount_columns=spec["amounts"],
        )
        data[name] = df
        issues.extend(file_issues)
    return data, issues


def load_all_months(client_dir: Path):
    months = {}
    issues = []
    for month_dir in sorted(p for p in client_dir.iterdir() if p.is_dir()):
        try:
            pd.Period(month_dir.name, freq="M")
        except Exception:
            continue
        month_data, month_issues = load_month_folder(month_dir)
        months[month_dir.name] = month_data
        issues.extend(month_issues)
    return months, issues
