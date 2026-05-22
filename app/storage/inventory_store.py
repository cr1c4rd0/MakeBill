from .file_store import ListStore

_store = ListStore("inventory.json")


def all_items() -> list[dict]:
    return _store.all()


def get_item(item_id: str) -> dict | None:
    return _store.get(item_id)


def save_item(item: dict) -> dict:
    if not item.get("id"):
        item["id"] = _store.next_id()
    return _store.save(item)


def delete_item(item_id: str) -> bool:
    return _store.delete(item_id)


def update_stock(item_id: str, delta: float) -> dict | None:
    item = _store.get(item_id)
    if not item:
        return None
    item["stock"] = max(0.0, float(item.get("stock", 0)) + delta)
    return _store.save(item)
