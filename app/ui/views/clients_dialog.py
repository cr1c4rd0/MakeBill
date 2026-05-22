import customtkinter as ctk
from app.ui.theme import COLORS, FONTS
from app.storage import clients_store
from app.storage.credits_store import client_credit_summary
from app.ui.components.widgets import SimpleTable, primary_button, danger_button

COLUMNS = [
    ("Nombre", 160),
    ("NIT/CC", 120),
    ("Ciudad", 110),
    ("Teléfono", 100),
    ("Cupo crédito", 110),
    ("Saldo cartera", 110),
]


def open_clients_manager(parent):
    dialog = ctk.CTkToplevel(parent)
    dialog.title("Gestión de Clientes")
    dialog.geometry("780x540")
    dialog.configure(fg_color=COLORS["bg"])
    dialog.grab_set()
    dialog.lift()

    clients: list[dict] = []
    selected_id: list = [None]

    ctk.CTkLabel(dialog, text="Clientes", font=FONTS["heading"], text_color=COLORS["text"]).pack(anchor="w", padx=20, pady=(16, 4))

    table = SimpleTable(dialog, COLUMNS, height=320)
    table.pack(fill="both", expand=True, padx=16, pady=4)

    actions = ctk.CTkFrame(dialog, fg_color="transparent")
    actions.pack(fill="x", padx=16, pady=(4, 10))

    def load():
        nonlocal clients
        clients = clients_store.all_clients()
        rows = []
        for c in clients:
            limit = float(c.get("credit_limit", 0))
            balance = client_credit_summary(c["id"])["balance"] if limit > 0 else 0.0
            rows.append([
                c.get("name", ""),
                c.get("nit_cc", ""),
                c.get("city", ""),
                c.get("phone", ""),
                f"$ {limit:,.0f}".replace(",", ".") if limit > 0 else "—",
                f"$ {balance:,.0f}".replace(",", ".") if limit > 0 else "—",
            ])
        table.set_rows(rows, on_select=lambda i: selected_id.__setitem__(0, str(clients[i]["id"])))

    def new_client():
        _open_client_form(dialog, None, on_save=load)

    def edit_client():
        if not selected_id[0]:
            return
        c = clients_store.get_client(selected_id[0])
        if c:
            _open_client_form(dialog, c, on_save=load)

    def delete_client():
        if not selected_id[0]:
            return
        c = clients_store.get_client(selected_id[0])
        if c:
            confirm = ctk.CTkToplevel(dialog)
            confirm.title("Confirmar")
            confirm.geometry("340x150")
            confirm.configure(fg_color=COLORS["sidebar"])
            confirm.grab_set()
            ctk.CTkLabel(confirm, text=f"¿Eliminar '{c.get('name', '')}'?", font=FONTS["body"], text_color=COLORS["text"]).pack(pady=(20, 10))
            btn_row = ctk.CTkFrame(confirm, fg_color="transparent")
            btn_row.pack()

            def _yes():
                clients_store.delete_client(selected_id[0])
                selected_id[0] = None
                confirm.destroy()
                load()

            ctk.CTkButton(btn_row, text="Sí", command=_yes, fg_color=COLORS["danger"], width=80, corner_radius=7).pack(side="left", padx=6)
            ctk.CTkButton(btn_row, text="Cancelar", command=confirm.destroy, fg_color=COLORS["card_border"], width=80, corner_radius=7).pack(side="left", padx=6)

    primary_button(actions, "Nuevo", command=new_client, icon="➕", width=100).pack(side="left", padx=(0, 8))
    primary_button(actions, "Editar", command=edit_client, icon="✏️", width=100).pack(side="left", padx=(0, 8))
    danger_button(actions, "Eliminar", command=delete_client, width=100).pack(side="left")
    ctk.CTkButton(actions, text="Cerrar", command=dialog.destroy, fg_color=COLORS["card_border"], width=100, corner_radius=7).pack(side="right")

    load()


def _open_client_form(parent, client: dict | None, on_save=None):
    dialog = ctk.CTkToplevel(parent)
    dialog.title("Nuevo cliente" if not client else "Editar cliente")
    dialog.geometry("460x600")
    dialog.configure(fg_color=COLORS["sidebar"])
    dialog.grab_set()
    dialog.lift()

    ctk.CTkLabel(dialog, text="Datos del Cliente", font=FONTS["heading"], text_color=COLORS["text"]).pack(pady=(16, 8))

    form = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
    form.pack(fill="both", expand=True, padx=20)

    fields = [
        ("name", "Nombre / Razón social *", 380),
        ("nit_cc", "NIT o CC (sin dígito verificación)", 220),
        ("address", "Dirección", 380),
        ("city", "Ciudad", 220),
        ("department", "Departamento", 220),
        ("phone", "Teléfono", 180),
        ("email", "Correo electrónico", 260),
    ]
    entries = {}
    d = client or {}
    for key, label, w in fields:
        ctk.CTkLabel(form, text=label, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", pady=(4, 0))
        e = ctk.CTkEntry(form, width=w, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=30)
        e.pack(anchor="w")
        if d.get(key):
            e.insert(0, str(d[key]))
        entries[key] = e

    ctk.CTkLabel(form, text="Régimen", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", pady=(4, 0))
    regime_combo = ctk.CTkComboBox(form, values=["Responsable de IVA", "No responsable de IVA"], width=260,
                                    fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
    regime_combo.set(d.get("regime", "No responsable de IVA"))
    regime_combo.pack(anchor="w")

    # Credit section
    ctk.CTkFrame(form, height=1, fg_color=COLORS["card_border"]).pack(fill="x", pady=(14, 6))
    ctk.CTkLabel(form, text="💳  Crédito", font=FONTS["subheading"], text_color=COLORS["accent"]).pack(anchor="w")
    ctk.CTkLabel(form, text="Cupo de crédito ($)  —  0 = sin crédito", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", pady=(4, 0))
    e_credit = ctk.CTkEntry(form, width=180, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=30)
    e_credit.insert(0, str(int(float(d.get("credit_limit", 0)))))
    e_credit.pack(anchor="w")

    def _save():
        name = entries["name"].get().strip()
        if not name:
            return
        try:
            credit_limit = float(e_credit.get() or 0)
        except ValueError:
            credit_limit = 0.0
        record = dict(client) if client else {}
        record.update({key: e.get().strip() for key, e in entries.items()})
        record["regime"] = regime_combo.get()
        record["credit_limit"] = max(0.0, credit_limit)
        clients_store.save_client(record)
        dialog.destroy()
        if on_save:
            on_save()

    ctk.CTkButton(dialog, text="Guardar", command=_save, fg_color=COLORS["primary"], width=140, corner_radius=7).pack(pady=14)
