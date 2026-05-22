import customtkinter as ctk
from tkinter import filedialog
from app.ui.views.base_view import BaseView
from app.ui.components.widgets import make_card, primary_button
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS
from app.storage.config_store import get_config, save_config

REGIMES = [
    "Responsable de IVA",
    "No responsable de IVA (Régimen simple)",
    "Gran contribuyente",
]

CLIENTS_COLUMNS_INFO = "Gestión de clientes disponible en el módulo de Cotizador al crear una cotización."


class SettingsView(BaseView):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._entries = {}
        self._build()

    def _build(self):
        self.page_header("Configuración", "Datos de empresa y parámetros DIAN")

        scroll = ctk.CTkScrollableFrame(self, fg_color=COLORS["bg"])
        scroll.pack(fill="both", expand=True, padx=theme._s(24), pady=theme._s(8))
        scroll.columnconfigure(0, weight=1)
        scroll.columnconfigure(1, weight=1)

        # Company info card
        company_card = make_card(scroll)
        company_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 12))
        ctk.CTkLabel(company_card, text="Datos de la Empresa", font=FONTS["subheading"], text_color=COLORS["accent"]).pack(anchor="w", padx=14, pady=(12, 6))

        cf = ctk.CTkFrame(company_card, fg_color="transparent")
        cf.pack(fill="x", padx=14, pady=(0, 12))
        fields = [
            ("company_name", "Nombre / Razón social *", 380),
            ("nit", "NIT (con dígito verificación)", 220),
            ("address", "Dirección", 380),
            ("city", "Ciudad", 180),
            ("department", "Departamento", 180),
            ("phone", "Teléfono", 180),
            ("email", "Correo electrónico", 260),
        ]
        for key, label, w in fields:
            ctk.CTkLabel(cf, text=label, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", pady=(4, 0))
            e = ctk.CTkEntry(cf, width=theme._s(w), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(30))
            e.pack(anchor="w")
            self._entries[key] = e

        ctk.CTkLabel(cf, text="Régimen tributario", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", pady=(4, 0))
        regime_combo = ctk.CTkComboBox(cf, values=REGIMES, width=theme._s(300), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        regime_combo.pack(anchor="w")
        self._entries["regime"] = regime_combo

        # Logo
        ctk.CTkLabel(cf, text="Logo (ruta al archivo PNG/JPG)", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", pady=(8, 0))
        logo_row = ctk.CTkFrame(cf, fg_color="transparent")
        logo_row.pack(anchor="w", fill="x")
        logo_entry = ctk.CTkEntry(logo_row, width=theme._s(280), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(30))
        logo_entry.pack(side="left", padx=(0, 8))
        self._entries["logo_path"] = logo_entry

        def _browse_logo():
            path = filedialog.askopenfilename(filetypes=[("Imagen", "*.png *.jpg *.jpeg")])
            if path:
                logo_entry.delete(0, "end")
                logo_entry.insert(0, path)

        ctk.CTkButton(logo_row, text="Buscar…", command=_browse_logo, width=90, height=30,
                      fg_color=COLORS["card_border"], corner_radius=6).pack(side="left")

        # DIAN card
        dian_card = make_card(scroll)
        dian_card.grid(row=0, column=1, sticky="nsew", pady=(0, 12))
        ctk.CTkLabel(dian_card, text="Datos DIAN / Facturación", font=FONTS["subheading"], text_color=COLORS["accent"]).pack(anchor="w", padx=14, pady=(12, 6))

        df = ctk.CTkFrame(dian_card, fg_color="transparent")
        df.pack(fill="x", padx=14, pady=(0, 12))
        dian_fields = [
            ("dian_resolution", "N° Resolución DIAN", 240),
            ("dian_resolution_date", "Fecha resolución (YYYY-MM-DD)", 180),
            ("dian_prefix", "Prefijo de factura", 80),
            ("dian_from", "Desde (consecutivo)", 100),
            ("dian_to", "Hasta (consecutivo)", 100),
            ("quote_prefix", "Prefijo cotización", 80),
            ("payment_terms", "Condición de pago por defecto", 200),
            ("quote_validity_days", "Validez cotización (días)", 80),
        ]
        for key, label, w in dian_fields:
            ctk.CTkLabel(df, text=label, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", pady=(4, 0))
            e = ctk.CTkEntry(df, width=theme._s(w), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(30))
            e.pack(anchor="w")
            self._entries[key] = e

        ctk.CTkLabel(df, text="IVA por defecto (%)", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w", pady=(4, 0))
        iva_combo = ctk.CTkComboBox(df, values=["19", "5", "0"], width=theme._s(80), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        iva_combo.pack(anchor="w")
        self._entries["iva_rate_display"] = iva_combo

        # Footer & Bank
        footer_card = make_card(scroll)
        footer_card.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(footer_card, text="Textos del documento PDF", font=FONTS["subheading"], text_color=COLORS["accent"]).pack(anchor="w", padx=14, pady=(12, 6))
        ff = ctk.CTkFrame(footer_card, fg_color="transparent")
        ff.pack(fill="x", padx=14, pady=(0, 12))
        ctk.CTkLabel(ff, text="Pie de página", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
        e_footer = ctk.CTkEntry(ff, width=theme._s(500), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"], height=theme._s(30))
        e_footer.pack(anchor="w", pady=(0, 8))
        self._entries["footer_text"] = e_footer
        ctk.CTkLabel(ff, text="Información bancaria (para facturas)", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
        e_bank = ctk.CTkTextbox(ff, height=theme._s(60), fg_color=COLORS["input_bg"], border_color=COLORS["card_border"], text_color=COLORS["text"])
        e_bank.pack(anchor="w", fill="x")
        self._entries["bank_info"] = e_bank

        # Save button
        primary_button(scroll, "Guardar configuración", command=self._save, icon="💾", width=220).grid(
            row=2, column=0, columnspan=2, pady=12, sticky="w"
        )

    def on_show(self):
        config = get_config()
        for key, widget in self._entries.items():
            if key == "iva_rate_display":
                iva_pct = str(int(float(config.get("iva_rate", 0.19)) * 100))
                widget.set(iva_pct)
            elif key == "bank_info":
                widget.delete("1.0", "end")
                widget.insert("1.0", config.get("bank_info", ""))
            elif hasattr(widget, "set"):
                widget.set(str(config.get(key, "")))
            else:
                widget.delete(0, "end")
                widget.insert(0, str(config.get(key, "")))

    def _save(self):
        config = get_config()
        for key, widget in self._entries.items():
            if key == "iva_rate_display":
                try:
                    config["iva_rate"] = int(widget.get()) / 100
                except ValueError:
                    pass
            elif key == "bank_info":
                config["bank_info"] = widget.get("1.0", "end").strip()
            elif hasattr(widget, "get"):
                val = widget.get()
                if key in ("dian_from", "dian_to", "quote_validity_days"):
                    try:
                        config[key] = int(val)
                    except ValueError:
                        config[key] = val
                else:
                    config[key] = val
        save_config(config)
        self.show_message("Guardado", "Configuración guardada correctamente.", "success")
