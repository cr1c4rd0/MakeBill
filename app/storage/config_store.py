from pathlib import Path
from .file_store import read_json, write_json, DATA_DIR

CONFIG_PATH = DATA_DIR / "config.json"

DEFAULT_CONFIG = {
    "company_name": "Mi Empresa 3D S.A.S.",
    "nit": "900.000.000-0",
    "address": "Calle 1 # 1-1, Bogotá D.C.",
    "phone": "601-0000000",
    "email": "contacto@empresa3d.com",
    "city": "Bogotá D.C.",
    "department": "Cundinamarca",
    "regime": "Responsable de IVA",
    "dian_resolution": "18764000001234",
    "dian_resolution_date": "2024-01-01",
    "dian_prefix": "FV",
    "dian_from": 1,
    "dian_to": 1000,
    "quote_prefix": "COT",
    "invoice_counter": 0,
    "quote_counter": 0,
    "iva_rate": 0.19,
    "quote_validity_days": 30,
    "logo_path": "",
    "payment_terms": "Contado",
    "bank_info": "",
    "footer_text": "Gracias por su preferencia.",
}


def get_config() -> dict:
    data = read_json(CONFIG_PATH)
    if not data:
        write_json(CONFIG_PATH, DEFAULT_CONFIG)
        return dict(DEFAULT_CONFIG)
    # Merge defaults for any missing keys
    merged = dict(DEFAULT_CONFIG)
    merged.update(data)
    return merged


def save_config(config: dict):
    write_json(CONFIG_PATH, config)
