from pathlib import Path

from app.config import get_settings


def _base_dir() -> Path:
    path = Path(get_settings().storage_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save(document_id: str, data: bytes) -> str:
    # Dateiname nur aus der generierten ID, nie aus dem Upload-Namen (kein Path Traversal).
    path = _base_dir() / f"{document_id}.pdf"
    path.write_bytes(data)
    return str(path)


def load(file_path: str) -> bytes:
    return Path(file_path).read_bytes()


def delete(file_path: str) -> None:
    Path(file_path).unlink(missing_ok=True)
