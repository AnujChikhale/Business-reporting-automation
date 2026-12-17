# Business Reporting Automation

A Python application that reads monthly Excel workbooks for multiple clients and creates:
- Monthly business reports
- Annual business reports (financial year April–March)
- A processing log and validation report
- Optional ZIP package and email delivery

It focuses on order volume, invoiced sales/revenue, turnover, payments, expenses and customer analytics. It does **not** classify orders as completed/cancelled/pending.

## 1. Setup

```bash
py -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env` if you want email delivery. Email is disabled by default.

## 2. Input directory layout

Place one set of monthly Excel files in each client's month folder:

```text
input/
  ABC_Industries/
    2026-04/
      orders.xlsx
      invoices.xlsx
      payments.xlsx
      expenses.xlsx
      customers.xlsx       # optional
    2026-05/
      orders.xlsx
      invoices.xlsx
      payments.xlsx
      expenses.xlsx
  XYZ_Traders/
    2026-04/
      ...
```

Each month folder must be named `YYYY-MM`. Files are optional if that client has no records of that type for the month, but use the templates to ensure consistent columns.

The program reads the first worksheet in each workbook. It never edits the source files.

## 3. Excel columns

### orders.xlsx
Required: `order_id`, `order_date`, `customer_id`, `order_amount`

`order_amount` is the order value as recorded by the business. It is used for order volume and average order value, not as recognized revenue.

### invoices.xlsx
Required: `invoice_id`, `invoice_date`, `order_id`, `customer_id`, `taxable_amount`, `gst_amount`, `total_amount`

Optional: `invoice_type` with values `SALE` or `CREDIT_NOTE`. Credit notes are subtracted from sales/turnover and invoice totals. If omitted, all rows are treated as `SALE`.

Revenue/turnover is calculated from invoices, not order values. `taxable_amount` should exclude GST. This is a management summary, not a statutory GST return or accounting opinion.

### payments.xlsx
Required: `payment_id`, `payment_date`, `payment_type`, `amount`

Optional: `invoice_id`. `payment_type` must be `RECEIVED` or `PAID`. `amount` must be positive. Payments without invoice IDs are included in total collections/payments but cannot be allocated to a specific invoice for outstanding calculations.

### expenses.xlsx
Required: `expense_id`, `expense_date`, `category`, `amount`

### customers.xlsx (optional)
Required: `customer_id`, `customer_name`

Dates should be Excel dates or parseable date strings such as `2026-04-12`. Amounts should be numeric and non-negative. Do not use formatted strings like `₹1,000` in amount cells.

## 4. Run

Process all client folders:

```bash
python main.py
```

Process one client:

```bash
python main.py --client ABC_Industries
```

Process all clients and send the ZIP packages by email (requires recipient_email in `client.json` and SMTP settings):

```bash
python main.py --send-email
```

A client configuration file can be placed at `input/ABC_Industries/client.json`:

```json
{
  "client_name": "ABC Industries",
  "recipient_email": "accounts@example.com",
  "currency": "INR"
}
```

Email is only attempted when `--send-email` is provided and `EMAIL_ENABLED=true`. Review the generated reports before enabling automated delivery.

## 5. Output

```text
output/
  ABC_Industries/
    monthly/
      2026-04/
        Monthly_Report_2026-04.xlsx
    annual/
      FY_2026-27/
        Annual_Report_FY_2026-27.xlsx
    delivery/
      ABC_Industries_Reports.zip
```

The annual report aggregates the monthly folders available for the financial year. A financial year is April through March. If you want calendar-year reporting, change `financial_year_label()` in `src/reporting.py`.

## 6. Metric definitions and cautions

- Total orders: distinct non-empty order IDs, counted by order date.
- Average order value: sum of order amounts / distinct orders.
- Revenue/turnover: net invoiced taxable value (sales less credit notes), grouped by invoice date. GST is excluded.
- Invoice value: net invoice total including GST.
- Money received/paid: payment rows grouped by payment date and payment type.
- Outstanding receivables: net invoice totals less payments allocated by invoice ID. This is only as complete as the supplied invoice/payment data.
- Expenses: sum of supplied expense rows grouped by expense date.
- Customer rankings: based on net invoiced taxable value.

Orders, invoices and payments are different events and can fall in different months. The reports intentionally group each metric by its own transaction date. Do not add order values to invoice revenue: that would double-count business activity.

The program does not infer accounting profit. A profit calculation needs complete cost of goods sold, inventory adjustments, depreciation, payroll, accruals and other accounting inputs. Have an accountant validate tax/accounting treatment before using reports for statutory purposes.

## 7. Data quality

Check `output/<client>/validation_issues.xlsx` and `logs/processing.log`. The program reports missing files, invalid rows, duplicate IDs and date/amount issues. Rows with validation errors are excluded from calculations. Review all warnings before sending a report.

## 8. Recommended next improvements

- Map each client's custom Excel column names to the standard template.
- Add purchase invoices and supplier-wise payable reconciliation.
- Add a reviewed/approved status before sending reports.
- Add database-backed historical imports if source files are repeatedly replaced or re-uploaded.
