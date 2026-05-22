import customtkinter as ctk
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS


def make_card(parent, **kwargs) -> ctk.CTkFrame:
    return ctk.CTkFrame(
        parent,
        fg_color=COLORS["card"],
        corner_radius=theme._s(10),
        border_width=1,
        border_color=COLORS["card_border"],
        **kwargs,
    )


def stat_card(parent, title: str, value: str, subtitle: str = "", color: str = None) -> ctk.CTkFrame:
    color = color or COLORS["primary"]
    card = make_card(parent)
    accent = ctk.CTkFrame(card, fg_color=color, width=theme._s(4), corner_radius=0)
    accent.pack(side="left", fill="y", padx=(0, theme._s(12)))
    inner = ctk.CTkFrame(card, fg_color="transparent")
    inner.pack(side="left", fill="both", expand=True, pady=theme._s(14), padx=(0, theme._s(14)))
    ctk.CTkLabel(inner, text=title, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
    ctk.CTkLabel(inner, text=value, font=FONTS["heading"], text_color=COLORS["text"]).pack(anchor="w")
    if subtitle:
        ctk.CTkLabel(inner, text=subtitle, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
    return card


def primary_button(parent, text: str, command=None, width=120, icon="") -> ctk.CTkButton:
    label = f"{icon} {text}" if icon else text
    return ctk.CTkButton(
        parent,
        text=label,
        command=command,
        width=theme._s(width),
        height=theme.BUTTON_HEIGHT,
        fg_color=COLORS["primary"],
        hover_color=COLORS["primary_hover"],
        font=FONTS["subheading"],
        corner_radius=theme._s(7),
    )


def danger_button(parent, text: str, command=None, width=100) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        width=theme._s(width),
        height=theme.BUTTON_HEIGHT,
        fg_color=COLORS["danger"],
        hover_color="#B91C1C",
        font=FONTS["subheading"],
        corner_radius=theme._s(7),
    )


def success_button(parent, text: str, command=None, width=100) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        width=theme._s(width),
        height=theme.BUTTON_HEIGHT,
        fg_color=COLORS["success"],
        hover_color="#15803D",
        font=FONTS["subheading"],
        corner_radius=theme._s(7),
    )


def section_title(parent, text: str):
    ctk.CTkLabel(parent, text=text, font=FONTS["heading"], text_color=COLORS["text"]).pack(
        anchor="w", pady=(0, theme._s(10))
    )


def labeled_entry(parent, label: str, row: int, col: int = 0, width=220, default="") -> ctk.CTkEntry:
    ctk.CTkLabel(parent, text=label, font=FONTS["body"], text_color=COLORS["text_muted"]).grid(
        row=row * 2, column=col, sticky="w", padx=theme._s(8), pady=(theme._s(8), 0)
    )
    entry = ctk.CTkEntry(
        parent,
        width=theme._s(width),
        fg_color=COLORS["input_bg"],
        border_color=COLORS["card_border"],
        text_color=COLORS["text"],
        font=FONTS["body"],
    )
    entry.grid(row=row * 2 + 1, column=col, sticky="w", padx=theme._s(8), pady=(0, theme._s(4)))
    if default:
        entry.insert(0, str(default))
    return entry


class SimpleTable(ctk.CTkScrollableFrame):
    """
    Responsive table built from CTkLabels.
    Column widths are defined in base-1080p pixels and scaled automatically.
    """

    def __init__(self, parent, columns: list[tuple[str, int]], **kwargs):
        super().__init__(parent, fg_color=COLORS["card"], **kwargs)
        # Scale column widths once at construction time
        self.columns = [(name, theme._s(w)) for name, w in columns]
        self._rows = []
        self._selected_row = None
        self._on_select = None
        self._build_header()

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=COLORS["table_header"], corner_radius=theme._s(6))
        header.pack(fill="x", padx=2, pady=(2, 0))
        for i, (col_name, col_w) in enumerate(self.columns):
            ctk.CTkLabel(
                header,
                text=col_name,
                font=FONTS["subheading"],
                text_color=COLORS["text"],
                width=col_w,
                anchor="w",
            ).pack(side="left", padx=(theme._s(10) if i == 0 else theme._s(4), theme._s(4)), pady=theme._s(6))

    def set_rows(self, data: list[list], on_select=None):
        for w in self._rows:
            w.destroy()
        self._rows.clear()
        self._on_select = on_select
        pad_first = theme._s(10)
        pad_rest  = theme._s(4)
        row_pad_y = theme._s(5)
        for idx, row_data in enumerate(data):
            bg = COLORS["table_row"] if idx % 2 == 0 else COLORS["table_row_alt"]
            row_frame = ctk.CTkFrame(self, fg_color=bg, corner_radius=theme._s(4))
            row_frame.pack(fill="x", padx=2, pady=1)
            for i, (cell_val, (_, col_w)) in enumerate(zip(row_data, self.columns)):
                lbl = ctk.CTkLabel(
                    row_frame,
                    text=str(cell_val),
                    font=FONTS["body"],
                    text_color=COLORS["text"],
                    width=col_w,
                    anchor="w",
                )
                lbl.pack(side="left", padx=(pad_first if i == 0 else pad_rest, pad_rest), pady=row_pad_y)
                lbl.bind("<Button-1>", lambda e, r=idx: self._on_row_click(r))
                row_frame.bind("<Button-1>", lambda e, r=idx: self._on_row_click(r))
            self._rows.append(row_frame)

    def _on_row_click(self, idx: int):
        if self._selected_row is not None and self._selected_row < len(self._rows):
            orig = COLORS["table_row"] if self._selected_row % 2 == 0 else COLORS["table_row_alt"]
            self._rows[self._selected_row].configure(fg_color=orig)
        self._selected_row = idx
        self._rows[idx].configure(fg_color=COLORS["sidebar_active"])
        if self._on_select:
            self._on_select(idx)

    def get_selected(self) -> int | None:
        return self._selected_row
