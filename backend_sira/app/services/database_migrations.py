"""Migraciones ligeras y compatibles para instalaciones existentes de SIRA."""
from __future__ import annotations

import logging

from sqlalchemy import text
from sqlalchemy.orm import Session


class DatabaseMigrationManager:
    """Ejecuta cambios incrementales sin detener el arranque por una sentencia repetida."""

    MIGRATIONS = (
        "CREATE TABLE IF NOT EXISTS AuditoriaAdmin (id_auditoria INT PRIMARY KEY AUTO_INCREMENT, id_admin INT NOT NULL, accion VARCHAR(100) NOT NULL, entidad VARCHAR(50) NOT NULL, id_entidad INT NULL, detalle TEXT, fecha DATETIME DEFAULT CURRENT_TIMESTAMP)",
        "ALTER TABLE Usuario ADD COLUMN rol VARCHAR(20) NOT NULL DEFAULT 'USUARIO'",
        "ALTER TABLE Usuario ADD COLUMN estado VARCHAR(20) NOT NULL DEFAULT 'ACTIVO'",
        "ALTER TABLE Ficha ADD COLUMN estado VARCHAR(20) NOT NULL DEFAULT 'ACTIVA'",
    )

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def run(self, session: Session) -> None:
        for index, statement in enumerate(self.MIGRATIONS, start=1):
            try:
                session.execute(text(statement))
                session.commit()
                self.logger.info("Migración %s aplicada o ya existente", index)
            except Exception as exc:  # Las migraciones son idempotentes por diseño.
                session.rollback()
                self.logger.info("Migración %s omitida: %s", index, exc)
