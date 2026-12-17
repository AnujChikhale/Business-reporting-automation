import json
import logging
from pathlib import Path

import pandas as pd


def read_workbook(path: Path, required_columns, date_columns=None, amount_columns=None):
    """Read first worksheet; return (dataframe, issue records)."""
    issues = []
    if not path.exists():
        logging.warning("Missing optional input workbook: %s", path)
        return pd.DataFrame(columns=required_columns), [
            {"file": str(path), "row": "", "issue": "Workbook not found; treated as empty"}
        ]

    try:
        df = pd.read_excel(path, sheet_name=0, engine="openpyxl")
    except Exception as exc:
        return pd.DataFrame(columns=required_columns), [
            {"file": str(path), "row": "", "issue": f"Could not read workbook: {exc}"}
        ]

    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in required_columns if c not in df.columns]
    if missing:
        return pd.DataFrame(columns=required_columns), [
            {"file": str(path), "row": "", "issue": f"Missing required columns: {', '.join(missing)}"}
        ]

    df = df.copy()
    df["_source_file"] = str(path)
    df["_source_row"] = range(2, len(df) + 2)

    for col in (date_columns or []):
        df[col] = pd.to_datetime(df[col], errors="coerce")

    for col in (amount_columns or []):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df, issues


def load_client_config(client_dir: Path):
    config_path = client_dir / "client.json"
    defaults = {
        "client_name": client_dir.name.replace("_", " "),
        "recipient_email": "",
        "currency": "INR",
    }
    if config_path.exists():
        try:
            with config_path.open("r", encoding="utf-8") as f:
                supplied = json.load(f)
            defaults.update(supplied)
        except Exception as exc:
            logging.warning("Invalid client.json for %s: %s", client_dir.name, exc)
    return defaults


def write_excel_sheets(path: Path, sheets: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet_name, frame in sheets.items():
            safe_name = sheet_name[:31]
            frame.to_excel(writer, sheet_name=safe_name, index=False)
            ws = writer.sheets[safe_name]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for column_cells in ws.columns:
                values = [len(str(c.value)) if c.value is not None else 0 for c in column_cells[:200]]
                width = min(max(max(values, default=10) + 2, 12), 35)
                ws.column_dimensions[column_cells[0].column_letter].width = width
