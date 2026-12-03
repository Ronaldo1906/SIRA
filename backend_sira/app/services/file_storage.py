"""Servicio de almacenamiento local de archivos de SIRA."""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile


class FileStorageService:
    """Gestiona nombres físicos, límites y borrado seguro dentro de UPLOAD_DIR."""

    def __init__(self, base_dir: Path, max_size_mb: int):
        self.base_dir = base_dir.resolve()
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(self, file: UploadFile, subfolder: str = "") -> tuple[str, str, int]:
        if not file.filename:
            raise HTTPException(status_code=400, detail="El archivo no tiene nombre")
        content = file.file.read()
        if len(content) > self.max_size_bytes:
            limit_mb = self.max_size_bytes // (1024 * 1024)
            raise HTTPException(status_code=413, detail=f"El archivo supera {limit_mb} MB")
        if not content:
            raise HTTPException(status_code=400, detail="El archivo está vacío")

        safe_subfolder = self._safe_subfolder(subfolder)
        destination_dir = self.base_dir / safe_subfolder if safe_subfolder else self.base_dir
        destination_dir.mkdir(parents=True, exist_ok=True)
        extension = Path(file.filename).suffix.lower()[:12]
        physical_name = f"{uuid.uuid4().hex}{extension}"
        destination = destination_dir / physical_name
        destination.write_bytes(content)
        relative = f"{safe_subfolder}/{physical_name}" if safe_subfolder else physical_name
        return file.filename, f"/uploads/{relative}", max(1, round(len(content) / 1024))

    def delete(self, public_url: str) -> None:
        if not public_url or not public_url.startswith("/uploads/"):
            return
        candidate = (self.base_dir / public_url[len("/uploads/") :]).resolve()
        try:
            if candidate.is_file() and self.base_dir in candidate.parents:
                candidate.unlink()
        except OSError:
            # El borrado de un archivo ya inexistente no debe tumbar una operación.
            return

    @staticmethod
    def _safe_subfolder(value: str) -> str:
        cleaned = value.strip().replace("\\", "/").strip("/")
        if not cleaned or cleaned in {".", ".."} or ".." in Path(cleaned).parts:
            raise HTTPException(status_code=400, detail="Subcarpeta de archivo inválida")
        return cleaned
