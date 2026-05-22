COLORS = {
    "bg": "#0F172A",
    "sidebar": "#1E293B",
    "sidebar_hover": "#334155",
    "sidebar_active": "#2563EB",
    "card": "#1E293B",
    "card_border": "#334155",
    "primary": "#2563EB",
    "primary_hover": "#1D4ED8",
    "success": "#16A34A",
    "warning": "#D97706",
    "danger": "#DC2626",
    "text": "#F1F5F9",
    "text_muted": "#94A3B8",
    "text_dark": "#0F172A",
    "input_bg": "#0F172A",
    "table_header": "#334155",
    "table_row": "#1E293B",
    "table_row_alt": "#253347",
    "white": "#FFFFFF",
    "accent": "#38BDF8",
}

# Base font sizes (for 1920×1080). Scaled at runtime by init_scale().
_BASE_FONTS = {
    "title":      ("Segoe UI", 22, "bold"),
    "heading":    ("Segoe UI", 14, "bold"),
    "subheading": ("Segoe UI", 11, "bold"),
    "body":       ("Segoe UI", 10),
    "small":      ("Segoe UI", 9),
    "nav":        ("Segoe UI", 11),
    "mono":       ("Consolas", 10),
}

FONTS = dict(_BASE_FONTS)

# Layout dimensions — updated by init_scale()
SCALE: float = 1.0
SIDEBAR_WIDTH: int = 220
BUTTON_HEIGHT: int = 34
ROW_HEIGHT: int = 32


def init_scale(screen_w: int, screen_h: int) -> float:
    """
    Compute a scale factor from the actual screen resolution.
    Base reference: 1920×1080. Clamped to [0.70, 1.80].
    Updates FONTS and layout constants in-place so every module
    that imports from theme gets the correct values immediately.
    """
    global SCALE, SIDEBAR_WIDTH, BUTTON_HEIGHT, ROW_HEIGHT, FONTS

    raw = min(screen_w / 1920, screen_h / 1080)
    SCALE = max(0.70, min(raw, 1.80))

    SIDEBAR_WIDTH = _s(220)
    BUTTON_HEIGHT = _s(34)
    ROW_HEIGHT    = _s(32)

    for key, spec in _BASE_FONTS.items():
        family = spec[0]
        size   = max(8, round(spec[1] * SCALE))
        rest   = spec[2:]
        FONTS[key] = (family, size) + rest

    return SCALE


def _s(px: int) -> int:
    """Scale a pixel value by the current SCALE factor."""
    return max(1, round(px * SCALE))


NAV_ITEMS = [
    ("dashboard",   "  Dashboard",    "📊"),
    ("inventory",   "  Inventario",   "📦"),
    ("equipment",   "  Equipos",      "🖨️"),
    ("quotes",      "  Cotizador",    "📋"),
    ("invoices",    "  Facturación",  "🧾"),
    ("credits",     "  Crédito",      "💳"),
    ("accounting",  "  Contabilidad", "📈"),
    ("settings",    "  Configuración","⚙️"),
]
