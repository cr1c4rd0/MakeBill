import customtkinter as ctk
from app.ui.views.base_view import BaseView
from app.ui.components.widgets import SimpleTable, primary_button, success_button, make_card
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS
from app.storage import clients_store
from app.storage.credits_store import (
    all_clients_credit_summary, client_credit_summary,
    transactions_for_client, add_transaction,
)
from app.services.credit_service import register_credit_payment, manual_adjustment

SUMMARY_COLUMNS = [
    ("Cliente", 180),
    ("Cupo total", 110),
    ("Saldo deuda", 110),
    ("Disponible", 110),
    ("Estado", 100),
]

TX_COLUMNS = [
    ("Fecha", 90),
    ("Tipo", 80),
    ("Descripción", 220),
    ("Monto", 100),
]

STATUS_LABELS = {
    "sin_credito": ("Sin crédito", COLORS["text_muted"]),
    "al_dia":      ("Al día ✅",   COLORS["success"]),
    "activo":      ("Activo",      COLORS["accent"]),
    "en_riesgo":   ("En riesgo ⚠", COLORS["warning"]),
    "bloqueado":   ("Bloqueado 🔴", COLORS["danger"]),
}


class CreditsView(BaseView):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._summaries: list[dict] = []
        self._selected_client_id: str | None = None
        self._build()

    def _build(self):
        self.page_header("Crédito a Clientes", "Gestión de cartera y cupos de crédito")

        # Top stats
        self._stats_row = ctk.CTkFrame(self, fg_color="transparent")
        self._stats_row.pack(fill="x", padx=theme._s(24), pady=(theme._s(6), 0))
        self._stat_labels = {}
        specs = [
            ("clients",   "Clientes con crédito", "0", COLORS["primary"]),
            ("total_exp",  "Cartera total",        "$ 0", COLORS["danger"]),
            ("total_avail","Cupo disponible",      "$ 0", COLORS["success"]),
            ("blocked",    "Bloqueados",            "0", COLORS["warning"]),
        ]
        for i, (key, title, val, color) in enumerate(specs):
            card = make_card(self._stats_row)
            card.grid(row=0, column=i, padx=(0, 10), sticky="ew")
            self._stats_row.columnconfigure(i, weight=1)
            bar = ctk.CTkFrame(card, fg_color=color, width=4, corner_radius=0)
            bar.pack(side="left", fill="y", padx=(0, 10))
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(side="left", pady=10)
            ctk.CTkLabel(inner, text=title, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
            lbl = ctk.CTkLabel(inner, text=val, font=FONTS["heading"], text_color=COLORS["text"])
            lbl.pack(anchor="w")
            self._stat_labels[key] = lbl

        # Main split: left = client table, right = detail panel
        split = ctk.CTkFrame(self, fg_color="transparent")
        split.pack(fill="both", expand=True, padx=theme._s(24), pady=theme._s(10))
        split.columnconfigure(0, weight=3)
        split.columnconfigure(1, weight=2)

        # Left: client credit table
        left = make_card(split)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(left, text="Clientes con línea de crédito", font=FONTS["subheading"], text_color=COLORS["text"]).pack(anchor="w", padx=12, pady=(10, 4))
        self._summary_table = SimpleTable(left, SUMMARY_COLUMNS, height=theme._s(280))
        self._summary_table.pack(fill="both", expand=True, padx=theme._s(6), pady=(0, theme._s(8)))

        # Right: client detail + actions
        right = make_card(split)
        right.grid(row=0, column=1, sticky="nsew")
        ctk.CTkLabel(right, text="Detalle del cliente", font=FONTS["subheading"], text_color=COLORS["text"]).pack(anchor="w", padx=12, pady=(10, 4))

        self._detail_frame = ctk.CTkFrame(right, fg_color="transparent")
        self._detail_frame.pack(fill="x", padx=12)

        self._detail_name = ctk.CTkLabel(self._detail_frame, text="— Selecciona un cliente —", font=FONTS["body"], text_color=COLORS["text_muted"])
        self._detail_name.pack(anchor="w")

        self._detail_stats = ctk.CTkFrame(self._detail_frame, fg_color="transparent")
        self._detail_stats.pack(fill="x", pady=8)

        # Action buttons
        action_frame = ctk.CTkFrame(right, fg_color="transparent")
        action_frame.pack(fill="x", padx=12, pady=(4, 8))
        success_button(action_frame, "Registrar pago", command=self._register_payment, width=150).pack(side="left", padx=(0, 8))
        primary_button(action_frame, "Ajuste manual", command=self._manual_adjustment, icon="✏️", width=140).pack(side="left")

        # Transaction history
        ctk.CTkLabel(right, text="Historial de movimientos", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", padx=12, pady=(4, 0))
        self._tx_table = SimpleTable(right, TX_COLUMNS, height=theme._s(180))
        self._tx_table.pack(fill="both", expand=True, padx=theme._s(6), pady=(0, theme._s(8)))

    def on_show(self):
        self._load_summaries()
        if self._selected_client_id:
            self._load_client_detail(self._selected_client_id)

    def _load_summaries(self):
        self._summaries = all_clients_credit_summary()

        # Update stats
        count = len(self._summaries)
        total_balance = sum(s["balance"] for s in self._summaries)
        total_avail = sum(s["available"] for s in self._summaries)
        blocked = sum(1 for s in self._summaries if s["status"] == "bloqueado")
        self._stat_labels["clients"].configure(text=str(count))
        self._stat_labels["total_exp"].configure(text=f"$ {total_balance:,.0f}".replace(",", "."))
        self._stat_labels["total_avail"].configure(text=f"$ {total_avail:,.0f}".replace(",", "."))
        self._stat_labels["blocked"].configure(text=str(blocked))

        # Table rows
        rows = []
        for s in self._summaries:
            label, _ = STATUS_LABELS.get(s["status"], ("—", COLORS["text_muted"]))
            rows.append([
                s["client_name"],
                f"$ {s['credit_limit']:,.0f}".replace(",", "."),
                f"$ {s['balance']:,.0f}".replace(",", "."),
                f"$ {s['available']:,.0f}".replace(",", "."),
                label,
            ])
        self._summary_table.set_rows(rows, on_select=self._on_client_select)

    def _on_client_select(self, idx: int):
        self._selected_client_id = str(self._summaries[idx]["client_id"])
        self._load_client_detail(self._selected_client_id)

    def _load_client_detail(self, client_id: str):
        summary = client_credit_summary(client_id)
        self._detail_name.configure(
            text=summary["client_name"],
            font=FONTS["subheading"],
            text_color=COLORS["text"],
        )

        for w in self._detail_stats.winfo_children():
            w.destroy()

        label_color, _ = STATUS_LABELS.get(summary["status"], ("—", COLORS["text_muted"]))
        _, status_color = STATUS_LABELS.get(summary["status"], ("—", COLORS["text_muted"]))

        detail_rows = [
            ("Cupo total:", f"$ {summary['credit_limit']:,.0f}".replace(",", "."), COLORS["text"]),
            ("Saldo deuda:", f"$ {summary['balance']:,.0f}".replace(",", "."), COLORS["danger"] if summary["balance"] > 0 else COLORS["success"]),
            ("Disponible:", f"$ {summary['available']:,.0f}".replace(",", "."), COLORS["success"]),
            ("Estado:", label_color, status_color),
        ]
        for lbl, val, col in detail_rows:
            row = ctk.CTkFrame(self._detail_stats, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=lbl, font=FONTS["small"], text_color=COLORS["text_muted"], width=90, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=val, font=FONTS["subheading"], text_color=col).pack(side="left")

        # Usage bar
        if summary["credit_limit"] > 0:
            usage = min(1.0, summary["balance"] / summary["credit_limit"])
            bar_frame = ctk.CTkFrame(self._detail_stats, fg_color=COLORS["card_border"], height=8, corner_radius=4)
            bar_frame.pack(fill="x", pady=(6, 0))
            bar_color = COLORS["danger"] if usage >= 1.0 else COLORS["warning"] if usage >= 0.8 else COLORS["success"]
            bar_fill = ctk.CTkFrame(bar_frame, fg_color=bar_color, height=8, corner_radius=4,
                                    width=int(bar_frame.winfo_reqwidth() * usage or 200 * usage))
            bar_fill.place(relx=0, rely=0, relwidth=usage, relheight=1)
            ctk.CTkLabel(self._detail_stats, text=f"Uso del cupo: {usage*100:.1f}%", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")

        # Load transactions
        txs = transactions_for_client(client_id)
        tx_rows = []
        for t in sorted(txs, key=lambda x: x.get("created_at", ""), reverse=True):
            type_map = {"cargo": "↑ Cargo", "pago": "↓ Pago", "ajuste": "⟳ Ajuste"}
            sign = -1 if t["type"] == "pago" else 1
            amount_str = f"$ {float(t['amount'])*sign:,.0f}".replace(",", ".")
            tx_rows.append([
                t.get("date", "")[:10],
                type_map.get(t["type"], t["type"]),
                t.get("description", ""),
                amount_str,
            ])
        self._tx_table.set_rows(tx_rows)

    def _register_payment(self):
        if not self._selected_client_id:
            self.show_message("Sin selección", "Selecciona un cliente primero.", "info")
            return

        summary = client_credit_summary(self._selected_client_id)
        if summary["balance"] <= 0:
            self.show_message("Sin deuda", f"{summary['client_name']} no tiene saldo pendiente.", "info")
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title("Registrar pago de crédito")
        dialog.geometry(f"{theme._s(400)}x{theme._s(280)}")
        dialog.configure(fg_color=COLORS["sidebar"])
        dialog.grab_set()
        dialog.lift()

        ctk.CTkLabel(dialog, text="Pago de Crédito", font=FONTS["heading"], text_color=COLORS["text"]).pack(pady=(16, 4))
        ctk.CTkLabel(dialog, text=summary["client_name"], font=FONTS["subheading"], text_color=COLORS["accent"]).pack()
        ctk.CTkLabel(dialog, text=f"Saldo pendiente: $ {summary['balance']:,.0f}".replace(",", "."), font=FONTS["body"], text_color=COLORS["text_muted"]).pack(pady=(2, 10))

        form = ctk.CTkFrame(dialog, fg_color="transparent")
        form.pack(padx=20, fill="x")

        ctk.CTkLabel(form, text="Monto del pago ($)", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
        e_amount = ctk.CTkEntry(form, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(30))
        e_amount.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(form, text="Notas (opcional)", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
        e_notes = ctk.CTkEntry(form, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(30))
        e_notes.pack(fill="x")

        def _confirm():
            try:
                amount = float(e_amount.get() or 0)
            except ValueError:
                return
            ok, msg = register_credit_payment(self._selected_client_id, amount, e_notes.get().strip())
            dialog.destroy()
            self.show_message("Pago registrado" if ok else "Error", msg, "success" if ok else "error")
            if ok:
                self._load_summaries()
                self._load_client_detail(self._selected_client_id)

        ctk.CTkButton(dialog, text="Registrar pago", command=_confirm, fg_color=COLORS["success"], width=160, corner_radius=7).pack(pady=14)

    def _manual_adjustment(self):
        if not self._selected_client_id:
            self.show_message("Sin selección", "Selecciona un cliente primero.", "info")
            return

        summary = client_credit_summary(self._selected_client_id)

        dialog = ctk.CTkToplevel(self)
        dialog.title("Ajuste manual de crédito")
        dialog.geometry(f"{theme._s(400)}x{theme._s(300)}")
        dialog.configure(fg_color=COLORS["sidebar"])
        dialog.grab_set()
        dialog.lift()

        ctk.CTkLabel(dialog, text="Ajuste Manual", font=FONTS["heading"], text_color=COLORS["text"]).pack(pady=(16, 2))
        ctk.CTkLabel(dialog, text=summary["client_name"], font=FONTS["subheading"], text_color=COLORS["accent"]).pack()
        ctk.CTkLabel(dialog, text="Positivo → aumenta deuda  |  Negativo → reduce deuda", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(pady=(4, 10))

        form = ctk.CTkFrame(dialog, fg_color="transparent")
        form.pack(padx=20, fill="x")

        ctk.CTkLabel(form, text="Monto ($)  —  puede ser negativo", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
        e_amount = ctk.CTkEntry(form, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(30))
        e_amount.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(form, text="Motivo *", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
        e_notes = ctk.CTkEntry(form, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(30))
        e_notes.pack(fill="x")

        def _confirm():
            notes = e_notes.get().strip()
            if not notes:
                return
            try:
                amount = float(e_amount.get() or 0)
            except ValueError:
                return
            manual_adjustment(self._selected_client_id, amount, notes)
            dialog.destroy()
            self.show_message("Ajuste registrado", "El ajuste fue guardado correctamente.", "success")
            self._load_summaries()
            self._load_client_detail(self._selected_client_id)

        ctk.CTkButton(dialog, text="Aplicar ajuste", command=_confirm, fg_color=COLORS["primary"], width=160, corner_radius=7).pack(pady=14)
