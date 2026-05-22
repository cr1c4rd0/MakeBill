from app.storage import credits_store, invoices_store
from app.services.accounting_service import register_invoice_income


def charge_invoice_to_credit(invoice: dict) -> tuple[bool, str]:
    """
    Attempt to charge an invoice to the client's credit line.
    Returns (success, message).
    """
    tx = credits_store.charge_invoice_to_credit(invoice)
    if tx is None:
        summary = credits_store.client_credit_summary(str(invoice.get("client_id", "")))
        if summary["credit_limit"] == 0:
            return False, "Este cliente no tiene línea de crédito asignada."
        avail = f"$ {summary['available']:,.0f}".replace(",", ".")
        total = f"$ {float(invoice.get('total', 0)):,.0f}".replace(",", ".")
        return False, f"Crédito insuficiente. Disponible: {avail}  |  Factura: {total}"

    # Mark invoice as "paid with credit"
    inv = invoices_store.get_invoice(str(invoice.get("id")))
    if inv:
        inv["status"] = "credito"
        inv["payment_method"] = "Crédito"
        invoices_store.save_invoice(inv)

    return True, f"Factura cargada al crédito del cliente. Transacción #{tx['id']}."


def register_credit_payment(client_id: str, amount: float, notes: str = "") -> tuple[bool, str]:
    """Register a payment that reduces the client's credit balance."""
    summary = credits_store.client_credit_summary(str(client_id))
    if summary["balance"] <= 0:
        return False, "Este cliente no tiene saldo pendiente de crédito."
    if amount <= 0:
        return False, "El monto debe ser mayor a cero."

    description = notes or "Abono a cartera"
    credits_store.add_transaction(str(client_id), "pago", amount, description)
    return True, f"Pago de $ {amount:,.0f} registrado correctamente.".replace(",", ".")


def manual_adjustment(client_id: str, amount: float, notes: str) -> dict:
    """Positive amount increases debt, negative decreases it."""
    description = notes or "Ajuste manual"
    return credits_store.add_transaction(str(client_id), "ajuste", amount, description)
