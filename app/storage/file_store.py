import json
import os
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"


def _ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def read_json(path: Path) -> Any:
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: Any):
    _ensure_dir(path.parent)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class ListStore:
    """Manages a JSON file that contains a list of records."""

    def __init__(self, filename: str):
        self.path = DATA_DIR / filename

    def all(self) -> list[dict]:
        data = read_json(self.path)
        return data if isinstance(data, list) else []

    def get(self, record_id: str) -> dict | None:
        return next((r for r in self.all() if str(r.get("id")) == str(record_id)), None)

    def save(self, record: dict) -> dict:
        records = self.all()
        existing = next((i for i, r in enumerate(records) if str(r.get("id")) == str(record.get("id"))), None)
        if existing is not None:
            records[existing] = record
        else:
            records.append(record)
        write_json(self.path, records)
        return record

    def delete(self, record_id: str) -> bool:
        records = self.all()
        new_records = [r for r in records if str(r.get("id")) != str(record_id)]
        if len(new_records) == len(records):
            return False
        write_json(self.path, new_records)
        return True

    def next_id(self) -> int:
        records = self.all()
        if not records:
            return 1
        return max(int(r.get("id", 0)) for r in records) + 1


class FileStore:
    """Manages a folder where each record is its own JSON file."""

    def __init__(self, folder: str):
        self.folder = DATA_DIR / folder
        _ensure_dir(self.folder)

    def all(self) -> list[dict]:
        records = []
        for f in sorted(self.folder.glob("*.json")):
            data = read_json(f)
            if data:
                records.append(data)
        return records

    def get(self, record_id: str) -> dict | None:
        path = self.folder / f"{record_id}.json"
        return read_json(path)

    def save(self, record: dict) -> dict:
        record_id = record.get("id")
        if not record_id:
            raise ValueError("Record must have an 'id' field")
        write_json(self.folder / f"{record_id}.json", record)
        return record

    def delete(self, record_id: str) -> bool:
        path = self.folder / f"{record_id}.json"
        if path.exists():
            path.unlink()
            return True
        return False
