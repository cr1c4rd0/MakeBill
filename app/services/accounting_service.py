from datetime import datetime
from app.storage import accounting_store, invoices_store
from app.storage.config_store import get_config


def register_invoice_income(invoice: dict):
    """Create an accounting entry when an invoice is paid."""
    config = get_config()
    iva_rate = config.get("iva_rate", 0.19)
    subtotal = float(invoice.get("subtotal", 0))
    iva = float(invoice.get("iva", 0))
    total = float(invoice.get("total", 0))
    date = invoice.get("paid_date") or invoice.get("created_at", "")[:10]

    entry = {
        "type": "ingreso",
        "category": "Venta de servicios",
        "description": f"Factura {invoice.get('number', invoice.get('id', ''))}",
        "date": date,
        "amount": total,
        "tax_base": subtotal,
        "iva_amount": iva,
        "invoice_id": invoice.get("id"),
    }
    return accounting_store.add_entry(entry)


def register_expense(date: str, category: str, description: str, amount: float, iva_amount: float = 0.0):
    entry = {
        "type": "egreso",
        "category": category,
        "description": description,
        "date": date,
        "amount": amount,
        "tax_base": amount - iva_amount,
        "iva_amount": iva_amount,
    }
    return accounting_store.add_entry(entry)


def annual_summary(year: int) -> dict:
    return accounting_store.summary(year)


def monthly_breakdown(year: int) -> list[dict]:
    entries = accounting_store.all_entries(year)
    months = {}
    for e in entries:
        month = e.get("date", "")[:7]
        if month not in months:
            months[month] = {"month": month, "income": 0.0, "expense": 0.0, "iva_collected": 0.0, "iva_paid": 0.0}
        if e.get("type") == "ingreso":
            months[month]["income"] += float(e.get("amount", 0))
            months[month]["iva_collected"] += float(e.get("iva_amount", 0))
        else:
            months[month]["expense"] += float(e.get("amount", 0))
            months[month]["iva_paid"] += float(e.get("iva_amount", 0))
    return sorted(months.values(), key=lambda x: x["month"])


def available_years() -> list[int]:
    from pathlib import Path
    from app.storage.file_store import DATA_DIR
    accounting_dir = DATA_DIR / "accounting"
    if not accounting_dir.exists():
        return [datetime.now().year]
    years = [int(f.stem) for f in accounting_dir.glob("*.json") if f.stem.isdigit()]
    if not years:
        years = [datetime.now().year]
    return sorted(years, reverse=True)
