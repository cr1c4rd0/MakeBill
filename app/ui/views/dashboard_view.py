import customtkinter as ctk
from datetime import datetime
from app.ui.views.base_view import BaseView
from app.ui.components.widgets import stat_card, make_card
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS
from app.storage import quotes_store, invoices_store, inventory_store
from app.services.accounting_service import annual_summary


class DashboardView(BaseView):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._built = False

    def on_show(self):
        if not self._built:
            self._build()
            self._built = True
        else:
            self._refresh()

    def _build(self):
        self.page_header("Dashboard", f"Bienvenido a MakeBill  —  {datetime.now().strftime('%d/%m/%Y')}")

        # Stats row
        self._stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._stats_frame.pack(fill="x", padx=theme._s(24), pady=(theme._s(10), 0))
        self._stat_cards = {}
        specs = [
            ("quotes_total",   "Cotizaciones",          "0", COLORS["primary"]),
            ("invoices_total", "Facturas emitidas",      "0", COLORS["accent"]),
            ("invoices_paid",  "Facturas pagadas",       "0", COLORS["success"]),
            ("low_stock",      "Items bajo stock mín.",  "0", COLORS["warning"]),
        ]
        for i, (key, title, val, color) in enumerate(specs):
            card = stat_card(self._stats_frame, title, val, color=color)
            card.grid(row=0, column=i, padx=(0, 12), sticky="ew")
            self._stats_frame.columnconfigure(i, weight=1)
            self._stat_cards[key] = card

        # Middle row
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(fill="both", expand=True, padx=theme._s(24), pady=theme._s(12))
        mid.columnconfigure(0, weight=3)
        mid.columnconfigure(1, weight=2)

        # Recent quotes
        left_card = make_card(mid)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(left_card, text="Últimas Cotizaciones", font=FONTS["subheading"], text_color=COLORS["text"]).pack(
            anchor="w", padx=16, pady=(14, 6)
        )
        self._quotes_list = ctk.CTkFrame(left_card, fg_color="transparent")
        self._quotes_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Accounting summary
        right_card = make_card(mid)
        right_card.grid(row=0, column=1, sticky="nsew")
        ctk.CTkLabel(
            right_card, text=f"Resumen {datetime.now().year}", font=FONTS["subheading"], text_color=COLORS["text"]
        ).pack(anchor="w", padx=16, pady=(14, 6))
        self._accounting_frame = ctk.CTkFrame(right_card, fg_color="transparent")
        self._accounting_frame.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        self._refresh()

    def _refresh(self):
        quotes = quotes_store.all_quotes()
        invoices = invoices_store.all_invoices()
        items = inventory_store.all_items()
        year = datetime.now().year
        acc = annual_summary(year)

        paid_count = sum(1 for inv in invoices if inv.get("status") == "pagada")
        low_stock = sum(
            1 for it in items if float(it.get("stock", 0)) <= float(it.get("min_stock", 0)) and it.get("min_stock", 0)
        )

        # Update stat cards (re-build inner labels)
        self._update_stat(self._stat_cards["quotes_total"], "Cotizaciones", str(len(quotes)))
        self._update_stat(self._stat_cards["invoices_total"], "Facturas emitidas", str(len(invoices)))
        self._update_stat(self._stat_cards["invoices_paid"], "Facturas pagadas", str(paid_count))
        self._update_stat(self._stat_cards["low_stock"], "Items bajo stock mín.", str(low_stock))

        # Recent quotes
        for w in self._quotes_list.winfo_children():
            w.destroy()
        for q in quotes[:8]:
            row = ctk.CTkFrame(self._quotes_list, fg_color=COLORS["table_row"], corner_radius=6)
            row.pack(fill="x", pady=2)
            status_color = {
                "borrador": COLORS["text_muted"],
                "enviada": COLORS["accent"],
                "aprobada": COLORS["success"],
                "rechazada": COLORS["danger"],
                "facturado": COLORS["primary"],
            }.get(q.get("status", ""), COLORS["text_muted"])
            ctk.CTkLabel(row, text=q.get("number", q.get("id", "")), font=FONTS["small"], text_color=COLORS["text"], width=140, anchor="w").pack(side="left", padx=8, pady=6)
            ctk.CTkLabel(row, text=q.get("client_name", "—"), font=FONTS["small"], text_color=COLORS["text_muted"], width=160, anchor="w").pack(side="left")
            total_str = f"$ {float(q.get('total', 0)):,.0f}".replace(",", ".")
            ctk.CTkLabel(row, text=total_str, font=FONTS["small"], text_color=COLORS["text"], width=100, anchor="e").pack(side="left")
            ctk.CTkLabel(row, text=q.get("status", "").upper(), font=FONTS["small"], text_color=status_color, width=80, anchor="e").pack(side="right", padx=8)

        # Accounting summary
        for w in self._accounting_frame.winfo_children():
            w.destroy()
        rows = [
            ("Ingresos totales:", f"$ {acc['total_income']:,.0f}", COLORS["success"]),
            ("Egresos totales:", f"$ {acc['total_expense']:,.0f}", COLORS["danger"]),
            ("Utilidad neta:", f"$ {acc['net']:,.0f}", COLORS["accent"]),
            ("IVA recaudado:", f"$ {acc['iva_collected']:,.0f}", COLORS["text_muted"]),
            ("IVA pagado:", f"$ {acc['iva_paid']:,.0f}", COLORS["text_muted"]),
            ("Saldo IVA:", f"$ {acc['iva_balance']:,.0f}", COLORS["warning"]),
        ]
        for label, value, color in rows:
            r = ctk.CTkFrame(self._accounting_frame, fg_color="transparent")
            r.pack(fill="x", pady=4)
            ctk.CTkLabel(r, text=label, font=FONTS["body"], text_color=COLORS["text_muted"]).pack(side="left")
            ctk.CTkLabel(r, text=value.replace(",", "."), font=FONTS["subheading"], text_color=color).pack(side="right")

    def _update_stat(self, card: ctk.CTkFrame, title: str, value: str):
        for w in card.winfo_children():
            if isinstance(w, ctk.CTkFrame) and w.cget("fg_color") == "transparent":
                for child in w.winfo_children():
                    if child.cget("font") == str(FONTS["heading"]):
                        child.configure(text=value)
                        return
