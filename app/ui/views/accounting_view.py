import customtkinter as ctk
from datetime import datetime
from app.ui.views.base_view import BaseView
from app.ui.components.widgets import make_card, primary_button, SimpleTable
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS
from app.services.accounting_service import annual_summary, monthly_breakdown, available_years, register_expense
from app.storage import accounting_store

EXPENSE_CATEGORIES = [
    "Materiales", "Equipos y maquinaria", "Arrendamiento", "Servicios públicos",
    "Nómina", "Marketing", "Mantenimiento", "Software", "Impuestos", "Otro",
]

ENTRY_COLUMNS = [
    ("Fecha", 90),
    ("Tipo", 70),
    ("Categoría", 130),
    ("Descripción", 200),
    ("Base gravable", 110),
    ("IVA", 90),
    ("Total", 100),
]


class AccountingView(BaseView):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._year = datetime.now().year
        self._build()

    def _build(self):
        # Header with year selector
        header = self.page_header("Contabilidad", "Registro anual según normas DIAN - Colombia")
        year_frame = ctk.CTkFrame(header, fg_color="transparent")
        year_frame.pack(side="right")
        ctk.CTkLabel(year_frame, text="Año:", font=FONTS["body"], text_color=COLORS["text_muted"]).pack(side="left", padx=(0, 6))
        self._year_combo = ctk.CTkComboBox(
            year_frame,
            values=[str(y) for y in range(datetime.now().year, 2019, -1)],
            width=90,
            command=self._on_year_change,
            fg_color=COLORS["input_bg"],
            border_color=COLORS["card_border"],
            text_color=COLORS["text"],
        )
        self._year_combo.set(str(self._year))
        self._year_combo.pack(side="left")

        # Summary cards row
        self._summary_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._summary_frame.pack(fill="x", padx=theme._s(24), pady=(theme._s(8), 0))
        self._summary_labels = {}
        summary_specs = [
            ("total_income",   "Ingresos",          COLORS["success"]),
            ("total_expense",  "Egresos",            COLORS["danger"]),
            ("net",            "Utilidad neta",      COLORS["accent"]),
            ("iva_balance",    "Saldo IVA a pagar",  COLORS["warning"]),
        ]
        for i, (key, title, color) in enumerate(summary_specs):
            card = make_card(self._summary_frame)
            card.grid(row=0, column=i, padx=(0, 10), sticky="ew")
            self._summary_frame.columnconfigure(i, weight=1)
            accent_bar = ctk.CTkFrame(card, fg_color=color, width=4, corner_radius=0)
            accent_bar.pack(side="left", fill="y", padx=(0, 10))
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(side="left", fill="both", expand=True, pady=12)
            ctk.CTkLabel(inner, text=title, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
            lbl = ctk.CTkLabel(inner, text="$ 0", font=FONTS["heading"], text_color=COLORS["text"])
            lbl.pack(anchor="w")
            self._summary_labels[key] = lbl

        # Monthly breakdown
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(fill="x", padx=theme._s(24), pady=(theme._s(10), theme._s(4)))
        mid.columnconfigure(0, weight=1)
        mid.columnconfigure(1, weight=1)

        monthly_card = make_card(mid)
        monthly_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(monthly_card, text="Resumen Mensual", font=FONTS["subheading"], text_color=COLORS["text"]).pack(anchor="w", padx=12, pady=(10, 4))
        self._monthly_frame = ctk.CTkScrollableFrame(monthly_card, fg_color="transparent", height=theme._s(160))
        self._monthly_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Expense registration
        expense_card = make_card(mid)
        expense_card.grid(row=0, column=1, sticky="nsew")
        ctk.CTkLabel(expense_card, text="Registrar Egreso", font=FONTS["subheading"], text_color=COLORS["text"]).pack(anchor="w", padx=12, pady=(10, 4))
        ef = ctk.CTkFrame(expense_card, fg_color="transparent")
        ef.pack(fill="x", padx=12, pady=(0, 8))

        def lbl(text):
            return ctk.CTkLabel(ef, text=text, font=FONTS["small"], text_color=COLORS["text_muted"])

        lbl("Fecha (YYYY-MM-DD)").pack(anchor="w", pady=(4, 0))
        self._e_date = ctk.CTkEntry(ef, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(28))
        self._e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self._e_date.pack(fill="x")

        lbl("Categoría").pack(anchor="w", pady=(4, 0))
        self._e_cat = ctk.CTkComboBox(ef, values=EXPENSE_CATEGORIES, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(28))
        self._e_cat.set(EXPENSE_CATEGORIES[0])
        self._e_cat.pack(fill="x")

        lbl("Descripción").pack(anchor="w", pady=(4, 0))
        self._e_desc = ctk.CTkEntry(ef, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(28))
        self._e_desc.pack(fill="x")

        lbl("Monto total ($)").pack(anchor="w", pady=(4, 0))
        self._e_amount = ctk.CTkEntry(ef, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(28))
        self._e_amount.pack(fill="x")

        lbl("IVA incluido ($)").pack(anchor="w", pady=(4, 0))
        self._e_iva = ctk.CTkEntry(ef, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(28))
        self._e_iva.insert(0, "0")
        self._e_iva.pack(fill="x")

        primary_button(ef, "Registrar egreso", command=self._register_expense, icon="💾", width=180).pack(anchor="w", pady=(8, 0))

        # All entries table
        ctk.CTkLabel(self, text="Todos los movimientos", font=FONTS["subheading"], text_color=COLORS["text"]).pack(anchor="w", padx=theme._s(24), pady=(theme._s(8), theme._s(2)))
        self._entries_table = SimpleTable(self, ENTRY_COLUMNS, height=theme._s(180))
        self._entries_table.pack(fill="both", expand=True, padx=theme._s(24), pady=(0, theme._s(12)))

    def on_show(self):
        self._refresh()

    def _on_year_change(self, val):
        try:
            self._year = int(val)
        except ValueError:
            pass
        self._refresh()

    def _refresh(self):
        summary = annual_summary(self._year)
        for key, lbl in self._summary_labels.items():
            val = summary.get(key, 0)
            lbl.configure(text=f"$ {val:,.0f}".replace(",", "."))

        # Monthly breakdown
        for w in self._monthly_frame.winfo_children():
            w.destroy()
        monthly = monthly_breakdown(self._year)
        month_names = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
        for m in monthly:
            month_str = m["month"]
            try:
                month_num = int(month_str[-2:]) - 1
                month_label = month_names[month_num]
            except (ValueError, IndexError):
                month_label = month_str
            row = ctk.CTkFrame(self._monthly_frame, fg_color=COLORS["table_row"], corner_radius=4)
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=f"{month_label} {month_str[:4]}", font=FONTS["small"], text_color=COLORS["text_muted"], width=70).pack(side="left", padx=6, pady=4)
            inc_str = f"$ {m['income']:,.0f}".replace(",", ".")
            exp_str = f"$ {m['expense']:,.0f}".replace(",", ".")
            ctk.CTkLabel(row, text=f"↑ {inc_str}", font=FONTS["small"], text_color=COLORS["success"], width=110).pack(side="left", padx=4)
            ctk.CTkLabel(row, text=f"↓ {exp_str}", font=FONTS["small"], text_color=COLORS["danger"], width=110).pack(side="left", padx=4)

        # Entries table
        entries = accounting_store.all_entries(self._year)
        rows = []
        for e in sorted(entries, key=lambda x: x.get("date", ""), reverse=True):
            type_icon = "↑ Ingreso" if e.get("type") == "ingreso" else "↓ Egreso"
            rows.append([
                e.get("date", "")[:10],
                type_icon,
                e.get("category", ""),
                e.get("description", ""),
                f"$ {float(e.get('tax_base', 0)):,.0f}".replace(",", "."),
                f"$ {float(e.get('iva_amount', 0)):,.0f}".replace(",", "."),
                f"$ {float(e.get('amount', 0)):,.0f}".replace(",", "."),
            ])
        self._entries_table.set_rows(rows)

    def _register_expense(self):
        date = self._e_date.get().strip()
        desc = self._e_desc.get().strip()
        cat = self._e_cat.get()
        try:
            amount = float(self._e_amount.get() or 0)
            iva = float(self._e_iva.get() or 0)
        except ValueError:
            self.show_message("Error", "Monto o IVA no válido.", "error")
            return
        if not date or not desc or amount <= 0:
            self.show_message("Error", "Fecha, descripción y monto son obligatorios.", "error")
            return
        register_expense(date, cat, desc, amount, iva)
        self.show_message("Registrado", "Egreso registrado correctamente.", "success")
        self._e_desc.delete(0, "end")
        self._e_amount.delete(0, "end")
        self._e_iva.delete(0, "end")
        self._e_iva.insert(0, "0")
        self._refresh()
