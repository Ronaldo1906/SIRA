# Arquitectura y organización POO de SIRA

## Objetivo

SIRA conserva un único punto de entrada (`backend_sira/app/main.py`) para no romper el despliegue actual en Render, pero separa las responsabilidades transversales en clases reutilizables. Las rutas HTTP siguen exponiendo las mismas URLs.

## Estructura organizada

```text
SIRA/
├── backend_sira/
│   └── app/
│       ├── core/
│       │   └── security.py             # PasswordService, TokenService, AuthorizationService
│       ├── services/
│       │   ├── database_migrations.py # DatabaseMigrationManager
│       │   └── file_storage.py         # FileStorageService
│       ├── config.py                   # Settings y variables de entorno
│       ├── database.py                 # Engine, Base y sesiones SQLAlchemy
│       ├── models.py                   # Entidades ORM: Usuario, Ficha, Actividad, etc.
│       ├── schemas.py                  # DTO/contratos Pydantic de entrada y salida
│       └── main.py                     # Composición de dependencias y controladores API
├── frontend_sira/
│   └── src/
│       ├── components/                 # Componentes visuales reutilizables
│       ├── context/                    # Estado transversal de autenticación
│       ├── routes/                     # Configuración de React Router
│       ├── services/                   # Cliente HTTP, sesión y autenticación
│       └── views/                      # Vistas por caso de uso
├── database/
│   ├── RONALDO.original.sql            # Fuente original del esquema
│   ├── build_init_sql.py               # Generador reproducible de init.sql
│   └── init.sql                        # Esquema y datos demo para instalación nueva
├── scripts/                            # Arranque, instalación y carga manual
├── tests/                              # Pruebas end-to-end
└── docs/                               # Arquitectura, seguridad y operación
```

## Aplicación de POO

- `models.py` contiene las entidades persistentes y sus relaciones ORM.
- `PasswordService` encapsula hashing y verificación.
- `TokenService` encapsula emisión y validación de tokens HMAC.
- `AuthorizationService` encapsula reglas de autorización por rol.
- `FileStorageService` encapsula validación, nombres físicos, límites y borrado seguro.
- `DatabaseMigrationManager` encapsula las migraciones incrementales de arranque.
- `main.py` compone estos objetos y conserva funciones adaptadoras para que las rutas existentes no cambien.

El frontend React utiliza composición de componentes y servicios, que es la práctica idiomática de React, en lugar de forzar clases JavaScript para cada vista.

## Regla para futuras funcionalidades

1. Entidad y relación nueva: `models.py` y `database/`.
2. Validación de entrada/salida: `schemas.py`.
3. Regla de negocio reutilizable: una clase en `app/services/`.
4. Seguridad transversal: `app/core/security.py`.
5. Endpoint y serialización HTTP: `main.py` o un router futuro por módulo.
6. Prueba de flujo completo: `tests/`.

La siguiente evolución recomendada es dividir los controladores de `main.py` en `app/routers/auth.py`, `admin.py`, `activities.py`, `deliveries.py` y `materials.py`. No se hizo automáticamente porque mover 1.475 líneas de rutas en un despliegue activo aumenta el riesgo de alterar URLs o dependencias.
