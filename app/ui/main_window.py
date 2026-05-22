import customtkinter as ctk
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS, NAV_ITEMS
from app.storage.config_store import get_config, save_config


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # ── 1. Detect screen and apply scale BEFORE building any widget ──
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        theme.init_scale(sw, sh)

        # ── 2. Window geometry ──
        self.title("MakeBill - Sistema de Facturación 3D")
        self._apply_geometry(sw, sh)
        self.configure(fg_color=COLORS["bg"])

        # Restore maximized state if it was saved
        cfg = get_config()
        if cfg.get("window_maximized", True):
            self.after(10, lambda: self.state("zoomed"))

        self.bind("<Configure>", self._on_resize)
        self._resize_job = None

        self._views = {}
        self._nav_buttons = {}
        self._current_view = None

        self._build_sidebar()
        self._build_content()
        self._load_views()
        self.show_view("dashboard")

    def _apply_geometry(self, sw: int, sh: int):
        s = theme.SCALE
        # Fallback size for non-maximized: 90% of screen
        w = min(int(sw * 0.90), int(1280 * s))
        h = min(int(sh * 0.90), int(780 * s))
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        # Minimum: ~800×580 equivalent at current scale
        self.minsize(int(820 * s), int(560 * s))

    def _on_resize(self, event):
        # Debounce: save window state 600ms after the last resize
        if event.widget is not self:
            return
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(600, self._save_window_state)

    def _save_window_state(self):
        cfg = get_config()
        cfg["window_maximized"] = self.state() == "zoomed"
        save_config(cfg)

    def _build_sidebar(self):
        sw = theme.SIDEBAR_WIDTH
        nav_h = theme._s(42)
        logo_h = theme._s(70)
        pad_x  = theme._s(16)
        pad_btn = theme._s(10)

        sidebar = ctk.CTkFrame(self, width=sw, fg_color=COLORS["sidebar"], corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Logo area
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent", height=logo_h)
        logo_frame.pack(fill="x", padx=pad_x, pady=(theme._s(20), theme._s(10)))
        logo_frame.pack_propagate(False)
        ctk.CTkLabel(
            logo_frame,
            text="MakeBill",
            font=(FONTS["heading"][0], theme._s(20), "bold"),
            text_color=COLORS["accent"],
        ).pack(anchor="w", pady=(theme._s(10), 0))
        ctk.CTkLabel(
            logo_frame,
            text="Sistema de Facturación",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        # Divider
        ctk.CTkFrame(sidebar, height=1, fg_color=COLORS["card_border"]).pack(
            fill="x", padx=pad_btn, pady=(0, theme._s(10))
        )

        # Nav buttons
        for key, label, icon in NAV_ITEMS:
            btn = ctk.CTkButton(
                sidebar,
                text=f"{icon}{label}",
                anchor="w",
                height=nav_h,
                fg_color="transparent",
                hover_color=COLORS["sidebar_hover"],
                text_color=COLORS["text_muted"],
                font=FONTS["nav"],
                corner_radius=theme._s(8),
                command=lambda k=key: self.show_view(k),
            )
            btn.pack(fill="x", padx=pad_btn, pady=theme._s(2))
            self._nav_buttons[key] = btn

        # Bottom: version
        ctk.CTkLabel(
            sidebar,
            text="v1.0.0",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(side="bottom", pady=theme._s(12))

    def _build_content(self):
        self._content = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        self._content.pack(side="left", fill="both", expand=True)

    def _load_views(self):
        from app.ui.views.dashboard_view import DashboardView
        from app.ui.views.inventory_view import InventoryView
        from app.ui.views.equipment_view import EquipmentView
        from app.ui.views.quotes_view import QuotesView
        from app.ui.views.invoices_view import InvoicesView
        from app.ui.views.credits_view import CreditsView
        from app.ui.views.accounting_view import AccountingView
        from app.ui.views.settings_view import SettingsView

        view_classes = {
            "dashboard": DashboardView,
            "inventory": InventoryView,
            "equipment": EquipmentView,
            "quotes": QuotesView,
            "invoices": InvoicesView,
            "credits": CreditsView,
            "accounting": AccountingView,
            "settings": SettingsView,
        }
        for key, cls in view_classes.items():
            view = cls(self._content, main_window=self)
            view.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._views[key] = view

    def show_view(self, key: str):
        if self._current_view == key:
            return

        # Update nav button styles
        for k, btn in self._nav_buttons.items():
            if k == key:
                btn.configure(fg_color=COLORS["sidebar_active"], text_color=COLORS["white"])
            else:
                btn.configure(fg_color="transparent", text_color=COLORS["text_muted"])

        # Show/hide views
        for k, view in self._views.items():
            if k == key:
                view.lift()
                view.on_show()
            else:
                view.lower()

        self._current_view = key

    def refresh_view(self, key: str = None):
        target = key or self._current_view
        if target and target in self._views:
            self._views[target].on_show()
