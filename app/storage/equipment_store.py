from .file_store import ListStore

_store = ListStore("equipment.json")


def all_equipment() -> list[dict]:
    return _store.all()


def get_equipment(eq_id: str) -> dict | None:
    return _store.get(eq_id)


def save_equipment(equipment: dict) -> dict:
    if not equipment.get("id"):
        equipment["id"] = _store.next_id()
    return _store.save(equipment)


def delete_equipment(eq_id: str) -> bool:
    return _store.delete(eq_id)
