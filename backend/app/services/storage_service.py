"""Pluggable object storage service with local filesystem backend and S3-compatible interface."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from app.core.config import settings


def sanitize_filename(name: str) -> str:
    base = Path(name or "unnamed").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or "unnamed"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class StorageBackend(Protocol):
    def save_bytes(self, relative_key: str, data: bytes) -> str: ...
    def read_bytes(self, storage_uri: str) -> bytes: ...
    def resolve_local_path(self, storage_uri: str) -> Path: ...
    def delete(self, storage_uri: str) -> bool: ...
    def total_bytes(self) -> int: ...


class LocalStorageBackend:
    """Stores datasets, checkpoints, and exports on the local filesystem."""

    def __init__(self, root_dir: Path | None = None) -> None:
        self.root_dir = (root_dir or settings.storage_dir).resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, relative_key: str) -> Path:
        candidate = (self.root_dir / relative_key).resolve()
        if not str(candidate).startswith(str(self.root_dir)):
            raise ValueError("Storage path escapes root directory")
        return candidate

    def save_bytes(self, relative_key: str, data: bytes) -> str:
        target = self._safe_path(relative_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return f"local://{relative_key.replace(chr(92), '/')}"

    def resolve_local_path(self, storage_uri: str) -> Path:
        prefix = "local://"
        key = storage_uri[len(prefix) :] if storage_uri.startswith(prefix) else storage_uri
        return self._safe_path(key)

    def read_bytes(self, storage_uri: str) -> bytes:
        return self.resolve_local_path(storage_uri).read_bytes()

    def delete(self, storage_uri: str) -> bool:
        path = self.resolve_local_path(storage_uri)
        if path.exists() and path.is_file():
            path.unlink()
            return True
        return False

    def total_bytes(self) -> int:
        if not self.root_dir.exists():
            return 0
        return sum(p.stat().st_size for p in self.root_dir.rglob("*") if p.is_file())


storage = LocalStorageBackend()


def build_dataset_item_key(project_id: int, dataset_id: int, filename: str) -> str:
    safe_name = sanitize_filename(filename)
    return f"projects/{project_id}/datasets/{dataset_id}/{uuid4().hex[:10]}_{safe_name}"
