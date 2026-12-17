import pandas as pd


def concat_months(months, key):
    frames = [v[key] for v in months.values() if key in v and not v[key].empty]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _sum(series):
    return round(float(series.fillna(0).sum()), 2)


def summarize(data, period_label):
    orders = data.get("orders", pd.DataFrame()).copy()
    invoices = data.get("invoices", pd.DataFrame()).copy()
    payments = data.get("payments", pd.DataFrame()).copy()
    expenses = data.get("expenses", pd.DataFrame()).copy()
    customers = data.get("customers", pd.DataFrame()).copy()

    order_count = int(orders["order_id"].nunique()) if not orders.empty else 0
    order_value = _sum(orders["order_amount"]) if not orders.empty else 0.0
    average_order_value = round(order_value / order_count, 2) if order_count else 0.0

    if not invoices.empty:
        invoices["sign"] = invoices["invoice_type"].map({"SALE": 1, "CREDIT_NOTE": -1})
        invoices["net_taxable"] = invoices["taxable_amount"] * invoices["sign"]
        invoices["net_gst"] = invoices["gst_amount"] * invoices["sign"]
        invoices["net_total"] = invoices["total_amount"] * invoices["sign"]
        turnover = _sum(invoices["net_taxable"])
        gst_amount = _sum(invoices["net_gst"])
        invoice_value = _sum(invoices["net_total"])
        invoice_count = int(invoices["invoice_id"].nunique())
    else:
        turnover = gst_amount = invoice_value = 0.0
        invoice_count = 0

    if not payments.empty:
        received = _sum(payments.loc[payments.payment_type == "RECEIVED", "amount"])
        paid = _sum(payments.loc[payments.payment_type == "PAID", "amount"])
    else:
        received = paid = 0.0

    expense_total = _sum(expenses["amount"]) if not expenses.empty else 0.0

    summary = pd.DataFrame([{
        "period": period_label,
        "total_orders": order_count,
        "order_value": order_value,
        "average_order_value": average_order_value,
        "invoice_count": invoice_count,
        "net_sales_turnover_excluding_gst": turnover,
        "net_gst_amount": gst_amount,
        "net_invoice_value_including_gst": invoice_value,
        "money_received": received,
        "money_paid": paid,
        "recorded_expenses": expense_total,
    }])

    # Invoice-level outstanding is available only for receipts linked to invoice IDs.
    outstanding = pd.DataFrame()
    if not invoices.empty:
        inv = invoices.copy()
        if "invoice_id" in inv.columns:
            inv["signed_invoice_total"] = inv["net_total"]
            inv_bal = inv.groupby(["invoice_id", "customer_id"], dropna=False)["signed_invoice_total"].sum().reset_index()
            if not payments.empty and "invoice_id" in payments.columns:
                rec = payments[
                    (payments.payment_type == "RECEIVED") &
                    payments.invoice_id.notna()
                ].groupby("invoice_id")["amount"].sum()
                inv_bal["payments_allocated"] = inv_bal["invoice_id"].map(rec).fillna(0)
            else:
                inv_bal["payments_allocated"] = 0.0
            inv_bal["outstanding_amount"] = (
                inv_bal["signed_invoice_total"] - inv_bal["payments_allocated"]
            ).round(2)
            outstanding = inv_bal

    customer_report = pd.DataFrame()
    if not invoices.empty:
        customer_report = invoices.groupby("customer_id", dropna=False).agg(
            invoice_count=("invoice_id", "nunique"),
            net_sales_turnover=("net_taxable", "sum"),
            net_invoice_value=("net_total", "sum"),
        ).reset_index()
        if not customers.empty:
            customer_report = customer_report.merge(
                customers[["customer_id", "customer_name"]].drop_duplicates("customer_id"),
                on="customer_id", how="left"
            )
        customer_report = customer_report.sort_values("net_sales_turnover", ascending=False)

    expense_report = pd.DataFrame()
    if not expenses.empty:
        expense_report = expenses.groupby("category", dropna=False)["amount"].sum().reset_index()
        expense_report = expense_report.rename(columns={"amount": "total_expenses"})
        expense_report = expense_report.sort_values("total_expenses", ascending=False)

    return {
        "summary": summary,
        "customer_report": customer_report,
        "expense_report": expense_report,
        "outstanding_report": outstanding,
    }


def period_monthly_report(month_name, data):
    return summarize(data, month_name)


def financial_year_for_month(month_name):
    period = pd.Period(month_name, freq="M")
    start_year = period.year if period.month >= 4 else period.year - 1
    return f"FY_{start_year}-{str(start_year + 1)[-2:]}"


def build_monthly_trend(months_data):
    rows = []
    for month, data in sorted(months_data.items()):
        rows.append(summarize(data, month)["summary"].iloc[0].to_dict())
    return pd.DataFrame(rows)


def annual_report_data(months_data, fy_label):
    # Combine transaction tables from all month folders assigned to this financial year.
    combined = {}
    for key in ["orders", "invoices", "payments", "expenses", "customers"]:
        frames = [d[key] for d in months_data.values() if key in d and not d[key].empty]
        combined[key] = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        if key == "customers" and not combined[key].empty:
            combined[key] = combined[key].drop_duplicates("customer_id", keep="last")

    result = summarize(combined, fy_label)
    result["monthly_trend"] = build_monthly_trend(months_data)
    return result
