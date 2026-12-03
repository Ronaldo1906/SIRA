# Documentación de seguridad de SIRA

## Alcance

Este documento describe los controles implementados en el backend FastAPI, frontend React, almacenamiento de archivos y base de datos MySQL/MariaDB. No sustituye una auditoría de seguridad ni una política institucional de protección de datos.

## Controles implementados

### Autenticación y sesiones

- El login acepta correo o número de documento.
- `PasswordService` centraliza el hash SHA-256 compatible con datos heredados.
- `TokenService` firma el token con HMAC-SHA256 usando `SECRET_KEY`.
- Las rutas protegidas reciben `Authorization: Bearer <token>`.
- Las contraseñas no se devuelven en respuestas de usuarios.
- La sesión del frontend se mantiene en `localStorage` mediante `session.js`.

### Autorización

- `AuthorizationService` valida identidad y rol.
- Las operaciones administrativas exigen `ADMINISTRADOR` y devuelven `401` o `403` cuando corresponde.
- Los roles funcionales son `ADMINISTRADOR`, `INSTRUCTOR`, `APRENDIZ` y `USUARIO`.
- El frontend adapta la navegación según el rol, pero el backend es la autoridad de seguridad y no se confía en la interfaz.

### Base de datos

- Las consultas usan parámetros SQLAlchemy/text bind para evitar concatenar datos del usuario.
- El esquema usa claves primarias, únicas, foráneas y restricciones `CHECK`.
- Las operaciones críticas realizan `commit` y disponen de `rollback` en los flujos que capturan errores.
- La migración de arranque ejecuta cada sentencia de forma independiente para que una columna ya existente no impida las siguientes.

### Archivos

- `FileStorageService` genera nombres físicos UUID y no utiliza directamente el nombre enviado por el usuario como ruta.
- Se aplica `MAX_UPLOAD_MB`.
- Se rechazan archivos vacíos.
- El borrado verifica que la ruta resuelta permanezca dentro de `UPLOAD_DIR`, evitando traversal mediante `../`.
- Los archivos se registran en `Repositorio` y se sirven únicamente bajo `/uploads/`.

### Configuración y despliegue

- La configuración se lee desde variables de entorno mediante `pydantic-settings`.
- `SECRET_KEY`, contraseñas de base de datos y `DATABASE_URL` deben configurarse como secretos del entorno de Render o Docker; no deben subirse al repositorio.
- `CORS_ORIGINS` es configurable. En producción debe restringirse al dominio real en lugar de usar `*`.
- HTTPS debe terminarse en Render o en el proxy de producción.

## Riesgos conocidos y plan de endurecimiento

1. **Contraseñas:** SHA-256 y compatibilidad con texto plano heredado no son el estándar recomendado para producción. Migrar a Argon2id o bcrypt en el próximo cambio de datos, rehashing al iniciar sesión y eliminación del fallback plano.
2. **Tokens:** el formato HMAC actual no tiene expiración ni revocación. Migrar a tokens con `exp`, `iat`, audiencia y rotación de claves, o a una sesión persistida con expiración.
3. **Rutas frontend:** deben añadirse `ProtectedRoute` y `RoleRoute`; aun así, toda autorización debe permanecer en backend.
4. **CORS:** reemplazar `CORS_ORIGINS=*` por una lista explícita del dominio de producción.
5. **Documentación interactiva:** restringir `/docs` y `/openapi.json` en producción si la política institucional lo exige.
6. **Subidas:** añadir lista de extensiones/MIME permitidos, análisis antivirus y almacenamiento externo persistente para producción.
7. **Auditoría:** agregar una FK de `AuditoriaAdmin.id_admin` a `Usuario.id_usuario` cuando se haga una migración controlada del esquema.
8. **Calidad:** incorporar Ruff/Black/Bandit, ESLint y GitHub Actions como controles automáticos antes del despliegue.

## Checklist operativo antes de publicar

- [ ] `SECRET_KEY` aleatoria de al menos 32 bytes.
- [ ] Contraseña de MariaDB distinta de la demo.
- [ ] `DEBUG=False`.
- [ ] `CORS_ORIGINS` restringido.
- [ ] Backup probado y restaurable.
- [ ] Logs sin contraseñas, tokens ni datos personales innecesarios.
- [ ] Suite E2E ejecutada y build de frontend generado.
- [ ] Dependencias revisadas y vulnerabilidades corregidas.
