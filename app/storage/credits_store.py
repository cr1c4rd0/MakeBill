from datetime import datetime
from .file_store import ListStore
from .clients_store import get_client, save_client

_store = ListStore("credit_transactions.json")


# ── Transactions ──────────────────────────────────────────────────────────────

def all_transactions() -> list[dict]:
    return _store.all()


def transactions_for_client(client_id: str) -> list[dict]:
    return [t for t in _store.all() if str(t.get("client_id")) == str(client_id)]


def add_transaction(client_id: str, tx_type: str, amount: float,
                    description: str = "", invoice_id: str = None) -> dict:
    """
    tx_type: 'cargo'  → increases balance (client owes more)
             'pago'   → decreases balance (client pays debt)
             'ajuste' → manual adjustment (positive or negative)
    """
    tx = {
        "id": _store.next_id(),
        "client_id": str(client_id),
        "type": tx_type,
        "amount": amount,
        "description": description,
        "invoice_id": invoice_id,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "created_at": datetime.now().isoformat(),
    }
    _store.save(tx)
    return tx


# ── Balance helpers ───────────────────────────────────────────────────────────

def client_balance(client_id: str) -> float:
    """Returns the outstanding debt (positive = client owes us)."""
    txs = transactions_for_client(client_id)
    balance = 0.0
    for t in txs:
        if t["type"] == "cargo":
            balance += float(t["amount"])
        elif t["type"] == "pago":
            balance -= float(t["amount"])
        elif t["type"] == "ajuste":
            balance += float(t["amount"])  # can be negative for credits
    return balance


def client_credit_summary(client_id: str) -> dict:
    client = get_client(str(client_id)) or {}
    limit = float(client.get("credit_limit", 0))
    balance = client_balance(client_id)
    available = max(0.0, limit - balance)
    return {
        "client_id": client_id,
        "client_name": client.get("name", ""),
        "credit_limit": limit,
        "balance": balance,
        "available": available,
        "status": _credit_status(limit, balance),
    }


def _credit_status(limit: float, balance: float) -> str:
    if limit == 0:
        return "sin_credito"
    if balance <= 0:
        return "al_dia"
    usage = balance / limit
    if usage >= 1.0:
        return "bloqueado"
    if usage >= 0.8:
        return "en_riesgo"
    return "activo"


def all_clients_credit_summary() -> list[dict]:
    from .clients_store import all_clients
    return [client_credit_summary(c["id"]) for c in all_clients() if float(c.get("credit_limit", 0)) > 0]


# ── Credit limit management ───────────────────────────────────────────────────

def set_credit_limit(client_id: str, limit: float) -> dict:
    client = get_client(str(client_id))
    if not client:
        raise ValueError(f"Client {client_id} not found")
    client["credit_limit"] = max(0.0, limit)
    return save_client(client)


# ── Invoice integration ───────────────────────────────────────────────────────

def charge_invoice_to_credit(invoice: dict) -> dict | None:
    """
    Charge an invoice total to the client's credit account.
    Returns the transaction or None if not enough credit.
    """
    client_id = str(invoice.get("client_id", ""))
    summary = client_credit_summary(client_id)
    total = float(invoice.get("total", 0))

    if summary["credit_limit"] == 0:
        return None  # Client has no credit line

    if total > summary["available"]:
        return None  # Insufficient credit

    description = f"Cargo factura {invoice.get('number', invoice.get('id', ''))}"
    return add_transaction(client_id, "cargo", total, description, invoice_id=str(invoice.get("id")))
