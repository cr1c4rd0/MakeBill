import customtkinter as ctk
from app.ui.views.base_view import BaseView
from app.ui.components.widgets import SimpleTable, primary_button, danger_button, make_card
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS
from app.storage import inventory_store

CATEGORIES = ["Filamento", "Resina", "Post-procesado", "Consumibles", "Empaque", "Otro"]
UNITS = ["kg", "g", "L", "mL", "m", "und", "rollo", "caja"]

COLUMNS = [
    ("Nombre", 160),
    ("Categoría", 110),
    ("Stock", 70),
    ("Unidad", 60),
    ("Stock mín.", 80),
    ("Costo/u", 90),
    ("P. Venta/u", 90),
]


class InventoryView(BaseView):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._items = []
        self._selected_id = None
        self._build()

    def _build(self):
        header = self.page_header("Inventario", "Materiales e insumos para impresión 3D")
        primary_button(header, "Nuevo ítem", command=self._new_item, icon="➕").pack(side="right")

        # Table
        self._table = SimpleTable(self, COLUMNS, height=theme._s(380))
        self._table.pack(fill="both", expand=True, padx=theme._s(24), pady=theme._s(8))

        # Action bar
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=theme._s(24), pady=(0, theme._s(12)))
        primary_button(actions, "Editar", command=self._edit_selected, icon="✏️", width=100).pack(side="left", padx=(0, 8))
        danger_button(actions, "Eliminar", command=self._delete_selected, width=100).pack(side="left")

    def on_show(self):
        self._load()

    def _load(self):
        self._items = inventory_store.all_items()
        rows = []
        for it in self._items:
            stock = float(it.get("stock", 0))
            min_s = float(it.get("min_stock", 0))
            stock_str = f"⚠ {stock:g}" if stock <= min_s and min_s > 0 else f"{stock:g}"
            rows.append([
                it.get("name", ""),
                it.get("category", ""),
                stock_str,
                it.get("unit", ""),
                f"{min_s:g}",
                f"$ {float(it.get('cost_per_unit', 0)):,.0f}".replace(",", "."),
                f"$ {float(it.get('sale_price', 0)):,.0f}".replace(",", "."),
            ])
        self._table.set_rows(rows, on_select=self._on_select)

    def _on_select(self, idx: int):
        self._selected_id = str(self._items[idx]["id"])

    def _get_selected_item(self):
        if self._selected_id is None:
            self.show_message("Sin selección", "Selecciona un ítem de la tabla.", "info")
            return None
        return inventory_store.get_item(self._selected_id)

    def _new_item(self):
        self._open_form(None)

    def _edit_selected(self):
        item = self._get_selected_item()
        if item:
            self._open_form(item)

    def _delete_selected(self):
        item = self._get_selected_item()
        if not item:
            return
        if self.confirm_dialog("Eliminar ítem", f"¿Eliminar '{item.get('name', '')}'? Esta acción no se puede deshacer."):
            inventory_store.delete_item(self._selected_id)
            self._selected_id = None
            self._load()

    def _open_form(self, item: dict | None):
        is_new = item is None
        dialog = ctk.CTkToplevel(self)
        dialog.title("Nuevo ítem" if is_new else "Editar ítem")
        dialog.geometry(f"{theme._s(480)}x{theme._s(520)}")
        dialog.configure(fg_color=COLORS["sidebar"])
        dialog.grab_set()
        dialog.lift()

        ctk.CTkLabel(dialog, text="Ítem de Inventario", font=FONTS["heading"], text_color=COLORS["text"]).pack(pady=(18, 10))

        form = ctk.CTkFrame(dialog, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=20)

        def entry(label, row, default="", width=theme._s(200)):
            ctk.CTkLabel(form, text=label, font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=row*2, column=0, sticky="w", pady=(6,0))
            e = ctk.CTkEntry(form, width=width, fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
            e.grid(row=row*2+1, column=0, sticky="w")
            if default:
                e.insert(0, str(default))
            return e

        def combo(label, row, values, default=""):
            ctk.CTkLabel(form, text=label, font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=row*2, column=1, sticky="w", padx=(16,0), pady=(6,0))
            c = ctk.CTkComboBox(form, values=values, width=theme._s(160), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
            c.grid(row=row*2+1, column=1, sticky="w", padx=(16,0))
            if default:
                c.set(default)
            return c

        e_name = entry("Nombre *", 0, item.get("name", "") if item else "", width=theme._s(380))
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)

        e_cat = combo("Categoría", 1, CATEGORIES, item.get("category", CATEGORIES[0]) if item else CATEGORIES[0])
        e_unit = combo("Unidad", 1, UNITS, item.get("unit", "kg") if item else "kg")

        e_stock = entry("Stock actual", 2, item.get("stock", "0") if item else "0")
        e_min = entry("Stock mínimo", 2, item.get("min_stock", "0") if item else "0", width=theme._s(160))
        e_cost = entry("Costo por unidad ($)", 3, item.get("cost_per_unit", "0") if item else "0")
        e_sale = entry("Precio de venta ($)", 3, item.get("sale_price", "0") if item else "0", width=theme._s(160))

        ctk.CTkLabel(form, text="Descripción", font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=8, column=0, columnspan=2, sticky="w", pady=(6,0))
        e_desc = ctk.CTkTextbox(form, height=theme._s(60), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        e_desc.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(0,8))
        if item and item.get("description"):
            e_desc.insert("1.0", item["description"])

        def _save():
            name = e_name.get().strip()
            if not name:
                self.show_message("Error", "El nombre es obligatorio.", "error")
                return
            try:
                stock = float(e_stock.get() or 0)
                min_s = float(e_min.get() or 0)
                cost = float(e_cost.get() or 0)
                sale = float(e_sale.get() or 0)
            except ValueError:
                self.show_message("Error", "Los valores numéricos no son válidos.", "error")
                return

            record = dict(item) if item else {}
            record.update({
                "name": name,
                "category": e_cat.get(),
                "unit": e_unit.get(),
                "stock": stock,
                "min_stock": min_s,
                "cost_per_unit": cost,
                "sale_price": sale,
                "description": e_desc.get("1.0", "end").strip(),
            })
            inventory_store.save_item(record)
            dialog.destroy()
            self._load()

        ctk.CTkButton(dialog, text="Guardar", command=_save, fg_color=COLORS["primary"], width=140, corner_radius=7).pack(pady=10)
