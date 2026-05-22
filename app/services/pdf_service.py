from pathlib import Path
from fpdf import FPDF
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent.parent
EXPORTS_DIR = BASE_DIR / "exports"

STATUS_LABELS = {
    "borrador": "BORRADOR",
    "enviada": "ENVIADA",
    "aprobada": "APROBADA",
    "rechazada": "RECHAZADA",
    "facturado": "FACTURADO",
    "pendiente": "PENDIENTE",
    "pagada": "PAGADA",
    "anulada": "ANULADA",
}

COLORS = {
    "primary": (37, 99, 235),
    "dark": (15, 23, 42),
    "gray": (100, 116, 139),
    "light_gray": (241, 245, 249),
    "white": (255, 255, 255),
    "green": (22, 163, 74),
    "red": (220, 38, 38),
    "border": (203, 213, 225),
}


class MakeBillPDF(FPDF):
    def __init__(self, config: dict, doc_type: str = "COTIZACIÓN"):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.config = config
        self.doc_type = doc_type
        self.set_margins(15, 15, 15)
        self.set_auto_page_break(auto=True, margin=20)

    def header(self):
        config = self.config
        # Background header bar
        self.set_fill_color(*COLORS["primary"])
        self.rect(0, 0, 210, 35, "F")

        # Logo (if exists)
        logo_path = config.get("logo_path", "")
        if logo_path and Path(logo_path).exists():
            self.image(logo_path, x=10, y=5, h=25)
            self.set_x(55)
        else:
            self.set_xy(10, 8)

        # Company name
        self.set_text_color(*COLORS["white"])
        self.set_font("Helvetica", "B", 16)
        self.set_xy(10, 8)
        self.cell(120, 8, config.get("company_name", ""), ln=False)

        # NIT
        self.set_font("Helvetica", "", 9)
        self.set_xy(10, 17)
        self.cell(120, 5, f"NIT: {config.get('nit', '')}", ln=False)

        # Doc type box (top right)
        self.set_fill_color(*COLORS["dark"])
        self.set_text_color(*COLORS["white"])
        self.set_font("Helvetica", "B", 13)
        self.set_xy(145, 6)
        self.cell(55, 12, self.doc_type, border=0, align="C", fill=True)

        self.set_y(38)

    def footer(self):
        self.set_y(-18)
        self.set_draw_color(*COLORS["border"])
        self.line(15, self.get_y(), 195, self.get_y())
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*COLORS["gray"])
        footer_text = self.config.get("footer_text", "")
        self.cell(0, 5, footer_text, align="C")
        self.ln(4)
        self.cell(0, 4, f"Generado por MakeBill  |  Pág. {self.page_no()}", align="C")

    def section_title(self, title: str):
        self.set_fill_color(*COLORS["light_gray"])
        self.set_text_color(*COLORS["dark"])
        self.set_font("Helvetica", "B", 9)
        self.cell(0, 7, f"  {title}", border=0, fill=True, ln=True)
        self.ln(1)

    def kv_row(self, label: str, value: str, w_label=45, w_value=80):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*COLORS["gray"])
        self.cell(w_label, 6, label, ln=False)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*COLORS["dark"])
        self.cell(w_value, 6, value, ln=True)

    def company_client_block(self, doc: dict, client: dict):
        y_start = self.get_y()

        # Left: Company info
        self.set_xy(15, y_start)
        self.section_title("EMPRESA EMISORA")
        config = self.config
        lines = [
            ("Dirección:", config.get("address", "")),
            ("Ciudad:", config.get("city", "")),
            ("Teléfono:", config.get("phone", "")),
            ("Email:", config.get("email", "")),
            ("Régimen:", config.get("regime", "")),
        ]
        for label, val in lines:
            self.set_x(15)
            self.kv_row(label, val)

        # Right: Client info
        self.set_xy(108, y_start)
        self.section_title("CLIENTE")
        self.set_xy(108, self.get_y())
        client_lines = [
            ("Nombre:", client.get("name", "N/A")),
            ("NIT/CC:", client.get("nit_cc", "")),
            ("Dirección:", client.get("address", "")),
            ("Ciudad:", client.get("city", "")),
            ("Teléfono:", client.get("phone", "")),
            ("Email:", client.get("email", "")),
        ]
        y_right = y_start + 7
        for label, val in client_lines:
            self.set_xy(108, y_right)
            self.kv_row(label, str(val), w_label=35, w_value=67)
            y_right += 6

        self.set_y(max(self.get_y(), y_right) + 3)

    def doc_info_block(self, doc: dict, doc_type: str):
        self.section_title(f"DATOS DEL DOCUMENTO")
        number = doc.get("number", doc.get("id", ""))
        date_str = doc.get("created_at", "")[:10]
        status = STATUS_LABELS.get(doc.get("status", ""), doc.get("status", "").upper())

        left_items = [
            ("Número:", number),
            ("Fecha:", date_str),
            ("Estado:", status),
        ]
        right_items = []
        if doc_type == "COTIZACIÓN":
            validity = doc.get("validity_days", 30)
            right_items = [
                ("Validez:", f"{validity} días"),
                ("Condición pago:", doc.get("payment_terms", "")),
            ]
        else:
            due = doc.get("due_date", "")
            right_items = [
                ("Vencimiento:", due),
                ("Forma de pago:", doc.get("payment_method", "")),
            ]
            if doc.get("dian_resolution"):
                right_items.append(("Res. DIAN:", doc["dian_resolution"]))

        y_start = self.get_y()
        for label, val in left_items:
            self.set_x(15)
            self.kv_row(label, str(val))
        y_left = self.get_y()

        y_right = y_start
        for label, val in right_items:
            self.set_xy(108, y_right)
            self.kv_row(label, str(val), w_label=40, w_value=62)
            y_right += 6

        self.set_y(max(y_left, y_right) + 3)

    def items_table(self, items: list[dict]):
        self.section_title("DETALLE DE SERVICIOS / PRODUCTOS")

        # Table header
        self.set_fill_color(*COLORS["primary"])
        self.set_text_color(*COLORS["white"])
        self.set_font("Helvetica", "B", 8)
        col_w = [80, 18, 18, 25, 20, 25]
        headers = ["Descripción", "Cant.", "Unidad", "Precio Unit.", "IVA %", "Subtotal"]
        for i, h in enumerate(headers):
            align = "L" if i == 0 else "C"
            self.cell(col_w[i], 7, h, border=0, align=align, fill=True)
        self.ln()

        # Rows
        self.set_text_color(*COLORS["dark"])
        self.set_font("Helvetica", "", 8)
        fill = False
        for item in items:
            self.set_fill_color(248, 250, 252) if fill else self.set_fill_color(*COLORS["white"])
            qty = float(item.get("quantity", 1))
            unit_price = float(item.get("unit_price", 0))
            iva_rate = float(item.get("iva_rate", 0.19))
            subtotal = qty * unit_price
            desc = str(item.get("description", ""))

            # Multi-line description
            x_before = self.get_x()
            y_before = self.get_y()
            self.multi_cell(col_w[0], 6, desc, border=0, fill=True)
            y_after = self.get_y()
            row_h = y_after - y_before

            self.set_xy(x_before + col_w[0], y_before)
            self.cell(col_w[1], row_h, f"{qty:g}", border=0, align="C", fill=True)
            self.cell(col_w[2], row_h, str(item.get("unit", "und")), border=0, align="C", fill=True)
            self.cell(col_w[3], row_h, _fmt_money(unit_price), border=0, align="R", fill=True)
            self.cell(col_w[4], row_h, f"{iva_rate*100:.0f}%", border=0, align="C", fill=True)
            self.cell(col_w[5], row_h, _fmt_money(subtotal), border=0, align="R", fill=True)
            self.ln()

            # Separator line
            self.set_draw_color(*COLORS["border"])
            self.line(15, self.get_y(), 195, self.get_y())
            fill = not fill

    def totals_block(self, doc: dict):
        self.ln(3)
        subtotal = float(doc.get("subtotal", 0))
        iva = float(doc.get("iva", 0))
        total = float(doc.get("total", 0))

        def total_row(label, value, bold=False, color=COLORS["dark"]):
            self.set_x(130)
            self.set_font("Helvetica", "B" if bold else "", 9)
            self.set_text_color(*COLORS["gray"] if not bold else COLORS["dark"])
            self.cell(35, 7, label, align="R")
            self.set_text_color(*color)
            self.set_font("Helvetica", "B" if bold else "", 9)
            self.cell(30, 7, value, align="R", ln=True)

        total_row("Subtotal:", _fmt_money(subtotal))
        total_row(f"IVA (19%):", _fmt_money(iva))
        self.set_draw_color(*COLORS["primary"])
        self.line(130, self.get_y(), 195, self.get_y())
        self.ln(1)
        total_row("TOTAL:", _fmt_money(total), bold=True, color=COLORS["primary"])

    def notes_block(self, doc: dict):
        notes = doc.get("notes", "")
        if not notes:
            return
        self.ln(4)
        self.section_title("OBSERVACIONES")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*COLORS["dark"])
        self.set_x(15)
        self.multi_cell(0, 5, notes)

    def dian_block(self, doc: dict):
        config = self.config
        res = config.get("dian_resolution", "")
        res_date = config.get("dian_resolution_date", "")
        prefix = config.get("dian_prefix", "")
        f_from = config.get("dian_from", "")
        f_to = config.get("dian_to", "")
        if not res:
            return
        self.ln(4)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(*COLORS["gray"])
        text = (
            f"Factura autorizada mediante Resolución DIAN No. {res} del {res_date}, "
            f"habilitando prefijo {prefix} del {f_from} al {f_to}."
        )
        self.multi_cell(0, 4, text, align="C")


def _fmt_money(value: float) -> str:
    return f"$ {value:,.0f}".replace(",", ".")


def _recalc(doc: dict) -> dict:
    items = doc.get("items", [])
    subtotal = 0.0
    iva_total = 0.0
    for item in items:
        qty = float(item.get("quantity", 1))
        unit_price = float(item.get("unit_price", 0))
        iva_rate = float(item.get("iva_rate", 0.19))
        sub = qty * unit_price
        subtotal += sub
        iva_total += sub * iva_rate
    doc["subtotal"] = subtotal
    doc["iva"] = iva_total
    doc["total"] = subtotal + iva_total
    return doc


def generate_quote_pdf(quote: dict, client: dict, config: dict) -> Path:
    quote = _recalc(quote)
    pdf = MakeBillPDF(config, "COTIZACIÓN")
    pdf.add_page()

    pdf.company_client_block(quote, client)
    pdf.doc_info_block(quote, "COTIZACIÓN")
    pdf.items_table(quote.get("items", []))
    pdf.totals_block(quote)
    pdf.notes_block(quote)

    out_dir = EXPORTS_DIR / "quotes"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_id = str(quote.get("id", "quote")).replace("/", "-").replace("\\", "-")
    out_path = out_dir / f"{safe_id}.pdf"
    pdf.output(str(out_path))
    return out_path


def generate_invoice_pdf(invoice: dict, client: dict, config: dict) -> Path:
    invoice = _recalc(invoice)
    pdf = MakeBillPDF(config, "FACTURA DE VENTA")
    pdf.add_page()

    pdf.company_client_block(invoice, client)
    pdf.doc_info_block(invoice, "FACTURA")
    pdf.items_table(invoice.get("items", []))
    pdf.totals_block(invoice)
    pdf.notes_block(invoice)
    pdf.dian_block(invoice)

    out_dir = EXPORTS_DIR / "invoices"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_id = str(invoice.get("id", "invoice")).replace("/", "-").replace("\\", "-")
    out_path = out_dir / f"{safe_id}.pdf"
    pdf.output(str(out_path))
    return out_path
