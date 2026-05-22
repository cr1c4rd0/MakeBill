import customtkinter as ctk
import subprocess
from app.ui.views.base_view import BaseView
from app.ui.components.widgets import SimpleTable, primary_button, danger_button, success_button
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS
from app.storage import invoices_store, clients_store
from app.storage.config_store import get_config
from app.services.pdf_service import generate_invoice_pdf
from app.services.accounting_service import register_invoice_income
from app.services.credit_service import charge_invoice_to_credit

INVOICE_COLUMNS = [
    ("Número", 130),
    ("Cliente", 180),
    ("Fecha", 90),
    ("Total", 110),
    ("Vencimiento", 100),
    ("Estado", 90),
]

STATUS_COLOR = {
    "pendiente": COLORS["warning"],
    "pagada": COLORS["success"],
    "credito": COLORS["accent"],
    "anulada": COLORS["danger"],
}


class InvoicesView(BaseView):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._invoices = []
        self._selected_id = None
        self._build()

    def _build(self):
        header = self.page_header("Facturación", "Facturas de venta emitidas")
        primary_button(header, "Generar PDF", command=self._generate_pdf, icon="📄", width=130).pack(side="right", padx=(8, 0))
        success_button(header, "Marcar Pagada", command=self._mark_paid, width=130).pack(side="right", padx=(0, 8))
        ctk.CTkButton(
            header, text="💳 Cobrar a crédito", command=self._charge_to_credit,
            width=140, height=34, fg_color=COLORS["accent"], hover_color="#0284C7",
            text_color=COLORS["text_dark"], font=FONTS["subheading"], corner_radius=7,
        ).pack(side="right", padx=(0, 8))

        self._table = SimpleTable(self, INVOICE_COLUMNS, height=theme._s(340))
        self._table.pack(fill="both", expand=True, padx=theme._s(24), pady=theme._s(8))

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=theme._s(24), pady=(0, theme._s(12)))
        danger_button(actions, "Anular", command=self._cancel_invoice, width=100).pack(side="left")

    def on_show(self):
        self._load()

    def _load(self):
        self._invoices = invoices_store.all_invoices()
        rows = []
        for inv in self._invoices:
            total_str = f"$ {float(inv.get('total', 0)):,.0f}".replace(",", ".")
            rows.append([
                inv.get("number", inv.get("id", "")),
                inv.get("client_name", "—"),
                inv.get("created_at", "")[:10],
                total_str,
                inv.get("due_date", ""),
                inv.get("status", "pendiente").upper(),
            ])
        self._table.set_rows(rows, on_select=lambda i: setattr(self, "_selected_id", str(self._invoices[i]["id"])))

    def _get_selected(self):
        if not self._selected_id:
            self.show_message("Sin selección", "Selecciona una factura.", "info")
            return None
        return invoices_store.get_invoice(self._selected_id)

    def _generate_pdf(self):
        inv = self._get_selected()
        if not inv:
            return
        client = clients_store.get_client(str(inv.get("client_id", ""))) or {}
        client["name"] = inv.get("client_name", client.get("name", "Cliente"))
        config = get_config()
        path = generate_invoice_pdf(inv, client, config)
        self.show_message("PDF generado", f"Guardado en:\n{path}", "success")
        try:
            subprocess.Popen([str(path)], shell=True)
        except Exception:
            pass

    def _mark_paid(self):
        inv = self._get_selected()
        if not inv:
            return
        if inv.get("status") == "pagada":
            self.show_message("Ya pagada", "Esta factura ya está marcada como pagada.", "info")
            return
        if inv.get("status") == "anulada":
            self.show_message("Anulada", "No se puede marcar como pagada una factura anulada.", "error")
            return
        if self.confirm_dialog("Marcar como pagada", f"¿Marcar factura {inv.get('number', '')} como pagada?"):
            updated = invoices_store.mark_paid(inv["id"])
            register_invoice_income(updated)
            self.show_message("Pagada", "Factura marcada como pagada y registrada en contabilidad.", "success")
            self._load()

    def _charge_to_credit(self):
        inv = self._get_selected()
        if not inv:
            return
        if inv.get("status") in ("pagada", "credito", "anulada"):
            self.show_message("No disponible", f"La factura ya tiene estado '{inv.get('status')}'.", "info")
            return
        if not inv.get("client_id"):
            self.show_message("Sin cliente", "La factura no tiene un cliente asociado.", "error")
            return
        if not self.confirm_dialog("Cobrar a crédito", f"¿Cargar la factura {inv.get('number', '')} al crédito del cliente?\nEsto registrará la deuda en su cartera."):
            return
        ok, msg = charge_invoice_to_credit(inv)
        self.show_message("Crédito aplicado" if ok else "Error", msg, "success" if ok else "error")
        if ok:
            self._load()
            if self.main_window:
                self.main_window.refresh_view("credits")

    def _cancel_invoice(self):
        inv = self._get_selected()
        if not inv:
            return
        if inv.get("status") == "anulada":
            self.show_message("Ya anulada", "Esta factura ya está anulada.", "info")
            return
        if inv.get("status") == "pagada":
            self.show_message("Pagada", "No se puede anular una factura ya pagada.", "error")
            return
        if self.confirm_dialog("Anular factura", f"¿Anular la factura {inv.get('number', '')}? Esta acción no se puede deshacer."):
            invoices_store.mark_cancelled(inv["id"])
            self._load()
