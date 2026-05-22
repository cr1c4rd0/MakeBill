import customtkinter as ctk
from app.ui.views.base_view import BaseView
from app.ui.components.widgets import SimpleTable, primary_button, danger_button
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS
from app.storage import equipment_store

STATUSES = ["activo", "mantenimiento", "inactivo"]
COLUMNS = [
    ("Nombre", 150),
    ("Marca/Modelo", 140),
    ("N° Serie", 110),
    ("Estado", 90),
    ("Tarifa/hora ($)", 110),
    ("F. Compra", 90),
]


class EquipmentView(BaseView):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._items = []
        self._selected_id = None
        self._build()

    def _build(self):
        header = self.page_header("Equipos", "Impresoras 3D y maquinaria")
        primary_button(header, "Nuevo equipo", command=self._new, icon="➕").pack(side="right")

        self._table = SimpleTable(self, COLUMNS, height=theme._s(400))
        self._table.pack(fill="both", expand=True, padx=theme._s(24), pady=theme._s(8))

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=theme._s(24), pady=(0, theme._s(12)))
        primary_button(actions, "Editar", command=self._edit, icon="✏️", width=100).pack(side="left", padx=(0, 8))
        danger_button(actions, "Eliminar", command=self._delete, width=100).pack(side="left")

    def on_show(self):
        self._load()

    def _load(self):
        self._items = equipment_store.all_equipment()
        rows = []
        for eq in self._items:
            status_icon = {"activo": "✅", "mantenimiento": "🔧", "inactivo": "❌"}.get(eq.get("status", ""), "")
            rows.append([
                eq.get("name", ""),
                f"{eq.get('brand', '')} {eq.get('model', '')}".strip(),
                eq.get("serial_number", ""),
                f"{status_icon} {eq.get('status', '')}",
                f"$ {float(eq.get('hour_rate', 0)):,.0f}".replace(",", "."),
                eq.get("purchase_date", ""),
            ])
        self._table.set_rows(rows, on_select=lambda i: self._on_select(i))

    def _on_select(self, idx):
        self._selected_id = str(self._items[idx]["id"])

    def _get_selected(self):
        if not self._selected_id:
            self.show_message("Sin selección", "Selecciona un equipo.", "info")
            return None
        return equipment_store.get_equipment(self._selected_id)

    def _new(self):
        self._open_form(None)

    def _edit(self):
        eq = self._get_selected()
        if eq:
            self._open_form(eq)

    def _delete(self):
        eq = self._get_selected()
        if not eq:
            return
        if self.confirm_dialog("Eliminar equipo", f"¿Eliminar '{eq.get('name', '')}'?"):
            equipment_store.delete_equipment(self._selected_id)
            self._selected_id = None
            self._load()

    def _open_form(self, eq: dict | None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Nuevo equipo" if not eq else "Editar equipo")
        dialog.geometry(f"{theme._s(500)}x{theme._s(560)}")
        dialog.configure(fg_color=COLORS["sidebar"])
        dialog.grab_set()
        dialog.lift()

        ctk.CTkLabel(dialog, text="Equipo / Impresora", font=FONTS["heading"], text_color=COLORS["text"]).pack(pady=(18, 8))

        form = ctk.CTkFrame(dialog, fg_color="transparent")
        form.pack(fill="both", padx=20)
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)

        def entry(label, row, col, default="", w=theme._s(200)):
            ctk.CTkLabel(form, text=label, font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=row*2, column=col, sticky="w", padx=(0 if col==0 else 12, 0), pady=(6,0))
            e = ctk.CTkEntry(form, width=w, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
            e.grid(row=row*2+1, column=col, sticky="w", padx=(0 if col==0 else 12, 0))
            if default:
                e.insert(0, str(default))
            return e

        d = eq or {}
        e_name = entry("Nombre *", 0, 0, d.get("name", ""), w=theme._s(420))
        e_brand = entry("Marca", 1, 0, d.get("brand", ""))
        e_model = entry("Modelo", 1, 1, d.get("model", ""))
        e_serial = entry("N° Serie", 2, 0, d.get("serial_number", ""))
        e_purchase = entry("Fecha de compra (YYYY-MM-DD)", 2, 1, d.get("purchase_date", ""))
        e_value = entry("Valor de compra ($)", 3, 0, d.get("purchase_value", "0"))
        e_rate = entry("Tarifa por hora ($)", 3, 1, d.get("hour_rate", "0"))

        ctk.CTkLabel(form, text="Estado", font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=8, column=0, sticky="w", pady=(6, 0))
        e_status = ctk.CTkComboBox(form, values=STATUSES, width=theme._s(200), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        e_status.grid(row=9, column=0, sticky="w")
        e_status.set(d.get("status", "activo"))

        ctk.CTkLabel(form, text="Notas", font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=10, column=0, columnspan=2, sticky="w", pady=(8, 0))
        e_notes = ctk.CTkTextbox(form, height=theme._s(70), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        e_notes.grid(row=11, column=0, columnspan=2, sticky="ew")
        if d.get("notes"):
            e_notes.insert("1.0", d["notes"])

        def _save():
            name = e_name.get().strip()
            if not name:
                self.show_message("Error", "El nombre es obligatorio.", "error")
                return
            try:
                value = float(e_value.get() or 0)
                rate = float(e_rate.get() or 0)
            except ValueError:
                self.show_message("Error", "Valores numéricos inválidos.", "error")
                return
            record = dict(eq) if eq else {}
            record.update({
                "name": name,
                "brand": e_brand.get().strip(),
                "model": e_model.get().strip(),
                "serial_number": e_serial.get().strip(),
                "purchase_date": e_purchase.get().strip(),
                "purchase_value": value,
                "hour_rate": rate,
                "status": e_status.get(),
                "notes": e_notes.get("1.0", "end").strip(),
            })
            equipment_store.save_equipment(record)
            dialog.destroy()
            self._load()

        ctk.CTkButton(dialog, text="Guardar", command=_save, fg_color=COLORS["primary"], width=140, corner_radius=7).pack(pady=14)
