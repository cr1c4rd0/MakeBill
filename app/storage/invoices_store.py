from datetime import datetime
from .file_store import FileStore
from .config_store import get_config, save_config

_store = FileStore("invoices")


def _next_invoice_number() -> str:
    config = get_config()
    counter = config.get("invoice_counter", 0) + 1
    config["invoice_counter"] = counter
    save_config(config)
    prefix = config.get("dian_prefix", "FV")
    year = datetime.now().year
    return f"{prefix}-{year}-{counter:04d}"


def all_invoices() -> list[dict]:
    return sorted(_store.all(), key=lambda i: i.get("created_at", ""), reverse=True)


def get_invoice(invoice_id: str) -> dict | None:
    return _store.get(invoice_id)


def save_invoice(invoice: dict) -> dict:
    if not invoice.get("id"):
        number = _next_invoice_number()
        invoice["id"] = number
        invoice["number"] = number
        invoice.setdefault("status", "pendiente")
        invoice.setdefault("created_at", datetime.now().isoformat())
    invoice["updated_at"] = datetime.now().isoformat()
    return _store.save(invoice)


def delete_invoice(invoice_id: str) -> bool:
    return _store.delete(invoice_id)


def mark_paid(invoice_id: str, paid_date: str = None) -> dict | None:
    invoice = _store.get(invoice_id)
    if not invoice:
        return None
    invoice["status"] = "pagada"
    invoice["paid_date"] = paid_date or datetime.now().strftime("%Y-%m-%d")
    invoice["updated_at"] = datetime.now().isoformat()
    return _store.save(invoice)


def mark_cancelled(invoice_id: str) -> dict | None:
    invoice = _store.get(invoice_id)
    if not invoice:
        return None
    invoice["status"] = "anulada"
    invoice["updated_at"] = datetime.now().isoformat()
    return _store.save(invoice)
