from datetime import datetime
from .file_store import FileStore
from .config_store import get_config, save_config

_store = FileStore("quotes")


def _next_quote_number() -> str:
    config = get_config()
    counter = config.get("quote_counter", 0) + 1
    config["quote_counter"] = counter
    save_config(config)
    prefix = config.get("quote_prefix", "COT")
    year = datetime.now().year
    return f"{prefix}-{year}-{counter:04d}"


def all_quotes() -> list[dict]:
    return sorted(_store.all(), key=lambda q: q.get("created_at", ""), reverse=True)


def get_quote(quote_id: str) -> dict | None:
    return _store.get(quote_id)


def save_quote(quote: dict) -> dict:
    if not quote.get("id"):
        number = _next_quote_number()
        quote["id"] = number
        quote["number"] = number
        quote.setdefault("status", "borrador")
        quote.setdefault("created_at", datetime.now().isoformat())
    quote["updated_at"] = datetime.now().isoformat()
    return _store.save(quote)


def delete_quote(quote_id: str) -> bool:
    return _store.delete(quote_id)


def convert_to_invoice(quote_id: str) -> dict | None:
    quote = _store.get(quote_id)
    if not quote:
        return None
    quote["status"] = "facturado"
    quote["updated_at"] = datetime.now().isoformat()
    _store.save(quote)
    return quote
