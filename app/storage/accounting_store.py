from datetime import datetime
from .file_store import read_json, write_json, DATA_DIR

ACCOUNTING_DIR = DATA_DIR / "accounting"


def _path(year: int):
    ACCOUNTING_DIR.mkdir(parents=True, exist_ok=True)
    return ACCOUNTING_DIR / f"{year}.json"


def get_year(year: int) -> dict:
    data = read_json(_path(year))
    if not data:
        return {"year": year, "entries": []}
    return data


def add_entry(entry: dict) -> dict:
    year = int(entry.get("date", datetime.now().strftime("%Y-%m-%d"))[:4])
    data = get_year(year)
    entry.setdefault("id", len(data["entries"]) + 1)
    entry.setdefault("created_at", datetime.now().isoformat())
    data["entries"].append(entry)
    write_json(_path(year), data)
    return entry


def all_entries(year: int) -> list[dict]:
    return get_year(year).get("entries", [])


def summary(year: int) -> dict:
    entries = all_entries(year)
    income = sum(e.get("amount", 0) for e in entries if e.get("type") == "ingreso")
    expense = sum(e.get("amount", 0) for e in entries if e.get("type") == "egreso")
    iva_collected = sum(e.get("iva_amount", 0) for e in entries if e.get("type") == "ingreso")
    iva_paid = sum(e.get("iva_amount", 0) for e in entries if e.get("type") == "egreso")
    return {
        "year": year,
        "total_income": income,
        "total_expense": expense,
        "net": income - expense,
        "iva_collected": iva_collected,
        "iva_paid": iva_paid,
        "iva_balance": iva_collected - iva_paid,
        "entry_count": len(entries),
    }
