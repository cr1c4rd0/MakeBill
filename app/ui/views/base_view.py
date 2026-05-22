import customtkinter as ctk
import app.ui.theme as theme
from app.ui.theme import COLORS, FONTS


class BaseView(ctk.CTkFrame):
    def __init__(self, parent, main_window=None, **kwargs):
        super().__init__(parent, fg_color=COLORS["bg"], corner_radius=0, **kwargs)
        self.main_window = main_window

    def on_show(self):
        """Called every time this view becomes active. Override to refresh data."""
        pass

    def page_header(self, title: str, subtitle: str = "") -> ctk.CTkFrame:
        px = theme._s(24)
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=px, pady=(theme._s(20), theme._s(4)))
        ctk.CTkLabel(header, text=title, font=FONTS["title"], text_color=COLORS["text"]).pack(side="left")
        if subtitle:
            ctk.CTkLabel(
                header, text=subtitle, font=FONTS["body"], text_color=COLORS["text_muted"]
            ).pack(side="left", padx=(theme._s(12), 0), pady=(theme._s(8), 0))
        return header

    def _dialog_geometry(self, base_w: int, base_h: int) -> str:
        w = theme._s(base_w)
        h = theme._s(base_h)
        return f"{w}x{h}"

    def show_message(self, title: str, message: str, kind: str = "info"):
        color = {"info": COLORS["primary"], "success": COLORS["success"], "error": COLORS["danger"]}.get(
            kind, COLORS["primary"]
        )
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry(self._dialog_geometry(380, 170))
        dialog.configure(fg_color=COLORS["sidebar"])
        dialog.grab_set()
        dialog.lift()
        ctk.CTkLabel(dialog, text=title, font=FONTS["heading"], text_color=color).pack(pady=(theme._s(20), theme._s(6)))
        ctk.CTkLabel(
            dialog, text=message, font=FONTS["body"], text_color=COLORS["text"],
            wraplength=theme._s(340)
        ).pack(pady=theme._s(4))
        ctk.CTkButton(
            dialog,
            text="Aceptar",
            command=dialog.destroy,
            fg_color=color,
            width=theme._s(100),
            height=theme.BUTTON_HEIGHT,
            corner_radius=theme._s(7),
        ).pack(pady=theme._s(12))

    def confirm_dialog(self, title: str, message: str) -> bool:
        result = {"value": False}
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry(self._dialog_geometry(390, 190))
        dialog.configure(fg_color=COLORS["sidebar"])
        dialog.grab_set()
        dialog.lift()
        ctk.CTkLabel(dialog, text=title, font=FONTS["heading"], text_color=COLORS["warning"]).pack(
            pady=(theme._s(20), theme._s(6))
        )
        ctk.CTkLabel(
            dialog, text=message, font=FONTS["body"], text_color=COLORS["text"],
            wraplength=theme._s(350)
        ).pack(pady=theme._s(4))
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(pady=theme._s(14))

        def _yes():
            result["value"] = True
            dialog.destroy()

        ctk.CTkButton(
            btn_frame, text="Sí", command=_yes, fg_color=COLORS["danger"],
            width=theme._s(90), height=theme.BUTTON_HEIGHT, corner_radius=theme._s(7)
        ).pack(side="left", padx=theme._s(8))
        ctk.CTkButton(
            btn_frame, text="Cancelar", command=dialog.destroy, fg_color=COLORS["card_border"],
            width=theme._s(90), height=theme.BUTTON_HEIGHT, corner_radius=theme._s(7)
        ).pack(side="left", padx=theme._s(8))
        dialog.wait_window()
        return result["value"]
