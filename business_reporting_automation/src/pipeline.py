import logging
from pathlib import Path
import pandas as pd

from src.loader import load_all_months
from src.validation import validate_month_data
from src.reporting import write_monthly_report, write_annual_reports
from src.packaging import create_client_zip
from src.io_utils import load_client_config, write_excel_sheets


def process_client(client_dir: Path, output_root: Path):
    client_name = client_dir.name
    client_config = load_client_config(client_dir)
    client_output = output_root / client_name
    client_output.mkdir(parents=True, exist_ok=True)

    raw_months, load_issues = load_all_months(client_dir)
    if not raw_months:
        raise ValueError(f"No YYYY-MM month folders found for client {client_name}")

    clean_months = {}
    all_issues = list(load_issues)

    seen_ids = {
        "orders": set(), "invoices": set(), "payments": set(),
        "expenses": set(), "customers": set()
    }
    id_columns = {
        "orders": "order_id", "invoices": "invoice_id",
        "payments": "payment_id", "expenses": "expense_id",
        "customers": "customer_id"
    }

    for month, raw_data in raw_months.items():
        clean_data, issues = validate_month_data(month, raw_data)

        # Avoid counting the same business record twice if it was copied into
        # more than one monthly workbook. First occurrence is retained.
        for kind, id_col in id_columns.items():
            frame = clean_data.get(kind)
            if frame is None or frame.empty:
                continue
            duplicate_mask = frame[id_col].astype(str).isin(seen_ids[kind])
            for _, row in frame[duplicate_mask].iterrows():
                issues.append({
                    "month": month,
                    "file_type": kind,
                    "source_file": row.get("_source_file", ""),
                    "source_row": row.get("_source_row", ""),
                    "issue": f"Duplicate {id_col} already seen in an earlier month; row excluded"
                })
            clean_data[kind] = frame[~duplicate_mask].copy()
            seen_ids[kind].update(clean_data[kind][id_col].astype(str).tolist())

        for item in issues:
            item["month"] = month
        clean_months[month] = clean_data
        all_issues.extend(issues)

        report_path = write_monthly_report(
            client_config["client_name"], month, clean_data, client_output
        )
        logging.info("Created monthly report: %s", report_path)

    annual_paths = write_annual_reports(
        client_config["client_name"], clean_months, client_output
    )
    for path in annual_paths:
        logging.info("Created annual report: %s", path)

    issues_df = pd.DataFrame(all_issues, columns=[
        "month", "file_type", "source_file", "source_row", "issue"
    ])
    write_excel_sheets(client_output / "validation_issues.xlsx", {
        "Issues": issues_df
    })

    zip_path = create_client_zip(client_output)
    return zip_path, client_config
