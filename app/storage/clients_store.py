from .file_store import ListStore

_store = ListStore("clients.json")


def all_clients() -> list[dict]:
    return _store.all()


def get_client(client_id: str) -> dict | None:
    return _store.get(client_id)


def save_client(client: dict) -> dict:
    if not client.get("id"):
        client["id"] = _store.next_id()
    return _store.save(client)


def delete_client(client_id: str) -> bool:
    return _store.delete(client_id)
