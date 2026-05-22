import customtkinter as ctk
import subprocess
import sys
from app.ui.views.base_view import BaseView
from app.ui.components.widgets import SimpleTable, primary_button, danger_button, success_button, make_card
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS
from app.storage import quotes_store, clients_store, invoices_store
from app.storage.config_store import get_config
from app.services.pdf_service import generate_quote_pdf
from app.services.accounting_service import register_invoice_income
from app.ui.views.clients_dialog import open_clients_manager

QUOTE_COLUMNS = [
    ("Número", 130),
    ("Cliente", 180),
    ("Fecha", 90),
    ("Total", 110),
    ("Estado", 100),
]

STATUS_COLORS = {
    "borrador": COLORS["text_muted"],
    "enviada": COLORS["accent"],
    "aprobada": COLORS["success"],
    "rechazada": COLORS["danger"],
    "facturado": COLORS["primary"],
}


class QuotesView(BaseView):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._quotes = []
        self._selected_id = None
        self._build()

    def _build(self):
        header = self.page_header("Cotizador", "Crea y gestiona cotizaciones")
        primary_button(header, "Nueva cotización", command=self._new, icon="➕").pack(side="right")
        primary_button(header, "Clientes", command=lambda: open_clients_manager(self), icon="👥", width=110).pack(side="right", padx=(0, 8))

        self._table = SimpleTable(self, QUOTE_COLUMNS, height=theme._s(330))
        self._table.pack(fill="both", expand=True, padx=theme._s(24), pady=theme._s(8))

        # Action bar
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=theme._s(24), pady=(0, theme._s(12)))
        primary_button(actions, "Ver/Editar", command=self._edit, icon="✏️", width=110).pack(side="left", padx=(0, 8))
        primary_button(actions, "Generar PDF", command=self._generate_pdf, icon="📄", width=120).pack(side="left", padx=(0, 8))
        success_button(actions, "→ Facturar", command=self._convert_to_invoice, width=120).pack(side="left", padx=(0, 8))
        danger_button(actions, "Eliminar", command=self._delete, width=100).pack(side="left")

    def on_show(self):
        self._load()

    def _load(self):
        self._quotes = quotes_store.all_quotes()
        rows = []
        for q in self._quotes:
            total_str = f"$ {float(q.get('total', 0)):,.0f}".replace(",", ".")
            rows.append([
                q.get("number", q.get("id", "")),
                q.get("client_name", "—"),
                q.get("created_at", "")[:10],
                total_str,
                q.get("status", "borrador").upper(),
            ])
        self._table.set_rows(rows, on_select=lambda i: setattr(self, "_selected_id", str(self._quotes[i]["id"])))

    def _get_selected(self):
        if not self._selected_id:
            self.show_message("Sin selección", "Selecciona una cotización.", "info")
            return None
        return quotes_store.get_quote(self._selected_id)

    def _new(self):
        self._open_form(None)

    def _edit(self):
        q = self._get_selected()
        if q:
            self._open_form(q)

    def _delete(self):
        q = self._get_selected()
        if not q:
            return
        if q.get("status") == "facturado":
            self.show_message("No permitido", "No se puede eliminar una cotización ya facturada.", "error")
            return
        if self.confirm_dialog("Eliminar cotización", f"¿Eliminar '{q.get('number', q.get('id', ''))}'?"):
            quotes_store.delete_quote(self._selected_id)
            self._selected_id = None
            self._load()

    def _generate_pdf(self):
        q = self._get_selected()
        if not q:
            return
        client = clients_store.get_client(str(q.get("client_id", ""))) or {}
        client["name"] = q.get("client_name", client.get("name", "Cliente"))
        config = get_config()
        path = generate_quote_pdf(q, client, config)
        self.show_message("PDF generado", f"Guardado en:\n{path}", "success")
        try:
            subprocess.Popen([str(path)], shell=True)
        except Exception:
            pass

    def _convert_to_invoice(self):
        q = self._get_selected()
        if not q:
            return
        if q.get("status") == "facturado":
            self.show_message("Ya facturado", "Esta cotización ya fue convertida en factura.", "info")
            return
        if q.get("status") == "rechazada":
            self.show_message("Rechazada", "No se puede facturar una cotización rechazada.", "error")
            return
        if not self.confirm_dialog("Convertir a Factura", "¿Convertir esta cotización en factura?"):
            return

        config = get_config()
        from datetime import datetime
        invoice = {
            "quote_id": q.get("id"),
            "client_id": q.get("client_id"),
            "client_name": q.get("client_name", ""),
            "client_nit": q.get("client_nit", ""),
            "items": q.get("items", []),
            "subtotal": q.get("subtotal", 0),
            "iva": q.get("iva", 0),
            "total": q.get("total", 0),
            "notes": q.get("notes", ""),
            "payment_method": config.get("payment_terms", "Contado"),
            "dian_resolution": config.get("dian_resolution", ""),
            "due_date": datetime.now().strftime("%Y-%m-%d"),
        }
        saved_invoice = invoices_store.save_invoice(invoice)
        quotes_store.convert_to_invoice(q["id"])
        self.show_message("Factura creada", f"Factura {saved_invoice['number']} creada exitosamente.", "success")
        if self.main_window:
            self.main_window.show_view("invoices")
        self._load()

    def _open_form(self, quote: dict | None):
        is_new = quote is None
        dialog = ctk.CTkToplevel(self)
        dialog.title("Nueva cotización" if is_new else f"Cotización {quote.get('number', quote.get('id', ''))}")
        dialog.geometry(f"{theme._s(780)}x{theme._s(640)}")
        dialog.configure(fg_color=COLORS["bg"])
        dialog.grab_set()
        dialog.lift()

        # Header
        top = ctk.CTkFrame(dialog, fg_color=COLORS["sidebar"], corner_radius=0)
        top.pack(fill="x")
        ctk.CTkLabel(top, text="Cotización", font=FONTS["heading"], text_color=COLORS["text"]).pack(side="left", padx=16, pady=12)

        body = ctk.CTkScrollableFrame(dialog, fg_color=COLORS["bg"])
        body.pack(fill="both", expand=True, padx=16, pady=8)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        # Client selector
        ctk.CTkLabel(body, text="Cliente *", font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=0, column=0, sticky="w", pady=(8, 0))
        clients = clients_store.all_clients()
        client_names = [f"{c.get('name', '')} - NIT: {c.get('nit_cc', '')}" for c in clients]
        client_map = {f"{c.get('name', '')} - NIT: {c.get('nit_cc', '')}": c for c in clients}

        client_var = ctk.StringVar()
        client_combo = ctk.CTkComboBox(body, values=client_names, width=theme._s(340), variable=client_var,
                                        fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        client_combo.grid(row=1, column=0, sticky="w", pady=(0, 4))
        if quote and quote.get("client_name"):
            matching = next((n for n in client_names if quote["client_name"] in n), "")
            if matching:
                client_combo.set(matching)

        # Notes and validity
        ctk.CTkLabel(body, text="Validez (días)", font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=0, column=1, sticky="w", padx=(16, 0), pady=(8, 0))
        e_validity = ctk.CTkEntry(body, width=theme._s(100), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        e_validity.grid(row=1, column=1, sticky="w", padx=(16, 0))
        e_validity.insert(0, str(quote.get("validity_days", 30)) if quote else "30")

        # Status
        ctk.CTkLabel(body, text="Estado", font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=2, column=0, sticky="w", pady=(8, 0))
        e_status = ctk.CTkComboBox(body, values=["borrador", "enviada", "aprobada", "rechazada"], width=theme._s(160),
                                    fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        e_status.grid(row=3, column=0, sticky="w")
        e_status.set(quote.get("status", "borrador") if quote else "borrador")

        # Items section
        ctk.CTkLabel(body, text="─── Ítems ───", font=FONTS["subheading"], text_color=COLORS["accent"]).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(14, 4)
        )

        items_frame = ctk.CTkFrame(body, fg_color=COLORS["card"], corner_radius=8)
        items_frame.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        item_rows: list[dict] = []

        def _add_item_row(item=None):
            row_frame = ctk.CTkFrame(items_frame, fg_color=COLORS["table_row_alt"], corner_radius=6)
            row_frame.pack(fill="x", padx=6, pady=3)

            def ef(label, w, default=""):
                ctk.CTkLabel(row_frame, text=label, font=("Segoe UI", 8), text_color=COLORS["text_muted"], width=w).pack(side="left", padx=(4, 0))
                e = ctk.CTkEntry(row_frame, width=w, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=28, font=FONTS["small"])
                e.pack(side="left", padx=(0, 2))
                if default:
                    e.insert(0, str(default))
                return e

            d = item or {}
            e_desc = ef("Descripción", 200, d.get("description", ""))
            e_qty = ef("Cant.", 50, d.get("quantity", "1"))
            e_unit = ef("Und.", 50, d.get("unit", "und"))
            e_price = ef("Precio", 80, d.get("unit_price", "0"))
            e_iva = ef("IVA%", 40, str(int(float(d.get("iva_rate", 0.19)) * 100)))

            data = {"desc": e_desc, "qty": e_qty, "unit": e_unit, "price": e_price, "iva": e_iva, "frame": row_frame}
            item_rows.append(data)

            def _remove():
                item_rows.remove(data)
                row_frame.destroy()

            ctk.CTkButton(row_frame, text="✕", width=28, height=28, fg_color=COLORS["danger"], command=_remove,
                          corner_radius=4, font=FONTS["small"]).pack(side="right", padx=4)

        existing_items = quote.get("items", []) if quote else []
        if existing_items:
            for it in existing_items:
                _add_item_row(it)
        else:
            _add_item_row()

        primary_button(body, "Agregar ítem", command=_add_item_row, icon="➕", width=130).grid(
            row=6, column=0, sticky="w", pady=(0, 8)
        )

        # Notes
        ctk.CTkLabel(body, text="Observaciones", font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=7, column=0, sticky="w", pady=(4, 0))
        e_notes = ctk.CTkTextbox(body, height=theme._s(60), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        e_notes.grid(row=8, column=0, columnspan=2, sticky="ew")
        if quote and quote.get("notes"):
            e_notes.insert("1.0", quote["notes"])

        def _save():
            selected_name = client_combo.get()
            client_obj = client_map.get(selected_name)
            if not client_obj and not (quote and quote.get("client_name")):
                self.show_message("Error", "Selecciona un cliente.", "error")
                return

            items = []
            subtotal = 0.0
            iva_total = 0.0
            for r in item_rows:
                desc = r["desc"].get().strip()
                if not desc:
                    continue
                try:
                    qty = float(r["qty"].get() or 1)
                    price = float(r["price"].get() or 0)
                    iva_pct = float(r["iva"].get() or 19) / 100
                except ValueError:
                    continue
                sub = qty * price
                subtotal += sub
                iva_total += sub * iva_pct
                items.append({
                    "description": desc,
                    "quantity": qty,
                    "unit": r["unit"].get() or "und",
                    "unit_price": price,
                    "iva_rate": iva_pct,
                })

            if not items:
                self.show_message("Error", "Agrega al menos un ítem.", "error")
                return

            try:
                validity = int(e_validity.get() or 30)
            except ValueError:
                validity = 30

            record = dict(quote) if quote else {}
            record.update({
                "client_id": client_obj.get("id") if client_obj else record.get("client_id"),
                "client_name": client_obj.get("name") if client_obj else record.get("client_name"),
                "client_nit": client_obj.get("nit_cc") if client_obj else record.get("client_nit"),
                "status": e_status.get(),
                "items": items,
                "subtotal": subtotal,
                "iva": iva_total,
                "total": subtotal + iva_total,
                "validity_days": validity,
                "notes": e_notes.get("1.0", "end").strip(),
            })
            quotes_store.save_quote(record)
            dialog.destroy()
            self._load()

        bottom = ctk.CTkFrame(dialog, fg_color=COLORS["sidebar"], corner_radius=0)
        bottom.pack(fill="x", side="bottom")
        ctk.CTkButton(bottom, text="Guardar cotización", command=_save, fg_color=COLORS["primary"], width=180, height=36, corner_radius=7).pack(side="right", padx=16, pady=10)
        ctk.CTkButton(bottom, text="Cancelar", command=dialog.destroy, fg_color=COLORS["card_border"], width=100, height=36, corner_radius=7).pack(side="right", padx=(0, 8), pady=10)
