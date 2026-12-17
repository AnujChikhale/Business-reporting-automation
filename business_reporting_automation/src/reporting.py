from pathlib import Path
import pandas as pd

from src.io_utils import write_excel_sheets
from src.analytics import period_monthly_report, financial_year_for_month, annual_report_data


def write_monthly_report(client_name, month, data, destination):
    result = period_monthly_report(month, data)
    path = destination / "monthly" / month / f"Monthly_Report_{month}.xlsx"
    sheets = {
        "Business_Summary": result["summary"],
        "Customer_Analytics": result["customer_report"],
        "Expense_Breakdown": result["expense_report"],
        "Outstanding": result["outstanding_report"],
    }
    write_excel_sheets(path, sheets)
    return path


def write_annual_reports(client_name, months_data, destination):
    by_fy = {}
    for month, data in months_data.items():
        by_fy.setdefault(financial_year_for_month(month), {})[month] = data

    outputs = []
    for fy, fy_months in sorted(by_fy.items()):
        result = annual_report_data(fy_months, fy)
        path = destination / "annual" / fy / f"Annual_Report_{fy}.xlsx"
        sheets = {
            "Annual_Summary": result["summary"],
            "Monthly_Trend": result["monthly_trend"],
            "Customer_Analytics": result["customer_report"],
            "Expense_Breakdown": result["expense_report"],
            "Outstanding": result["outstanding_report"],
        }
        write_excel_sheets(path, sheets)
        outputs.append(path)
    return outputs
