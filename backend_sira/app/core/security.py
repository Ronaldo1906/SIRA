"""Servicios de seguridad de SIRA.

Las clases de este módulo encapsulan hashing compatible con datos heredados,
firmado/verificación de tokens y autorización por rol. Las rutas solo deben
consumir estos servicios, no conocer los detalles criptográficos.
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import Optional

from fastapi import HTTPException


class PasswordService:
    """Hash y verificación de contraseñas.

    SHA-256 se conserva temporalmente por compatibilidad con los datos demo y
    heredados. Para producción se recomienda migrar progresivamente a Argon2.
    """

    @staticmethod
    def hash(plain: str) -> str:
        return hashlib.sha256(plain.encode("utf-8")).hexdigest()

    @classmethod
    def verify(cls, plain: str, stored: Optional[str]) -> bool:
        if not stored:
            return False
        value = stored.strip()
        return hmac.compare_digest(value, cls.hash(plain)) or hmac.compare_digest(value, plain)


@dataclass(frozen=True)
class TokenIdentity:
    user_id: int
    role: str


class TokenService:
    """Emite y valida el formato de token HMAC utilizado actualmente por SIRA."""

    def __init__(self, secret_key: str):
        self._secret_key = secret_key.encode("utf-8")

    def create(self, user_id: int, role: str, issued_at: int) -> str:
        payload = f"{user_id}|{role}|{issued_at}"
        signature = hmac.new(self._secret_key, payload.encode(), hashlib.sha256).hexdigest()
        return f"{payload}|{signature}"

    def decode(self, authorization: Optional[str]) -> TokenIdentity:
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="Debes iniciar sesión")
        parts = authorization[7:].strip().split("|")
        if len(parts) != 4:
            raise HTTPException(status_code=401, detail="Token inválido")
        payload = "|".join(parts[:3])
        expected = hmac.new(self._secret_key, payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(parts[3], expected):
            raise HTTPException(status_code=401, detail="Token inválido")
        try:
            return TokenIdentity(user_id=int(parts[0]), role=parts[1])
        except (ValueError, IndexError) as exc:
            raise HTTPException(status_code=401, detail="Token inválido") from exc


class AuthorizationService:
    """Reglas de autorización reutilizables para las rutas HTTP."""

    def __init__(self, token_service: TokenService):
        self._token_service = token_service

    def identity(self, authorization: Optional[str]) -> TokenIdentity:
        return self._token_service.decode(authorization)

    def require_role(self, authorization: Optional[str], role: str) -> int:
        identity = self.identity(authorization)
        if identity.role != role:
            raise HTTPException(status_code=403, detail=f"Se requiere rol de {role.lower()}")
        return identity.user_id

    def require_admin(self, authorization: Optional[str]) -> int:
        return self.require_role(authorization, "ADMINISTRADOR")
