# Plan de aseguramiento de calidad de SIRA

## Propósito

Este plan define los controles mínimos para entregar cambios de SIRA de manera reproducible y medible. Aplica al backend FastAPI, frontend React/Vite, scripts de base de datos y paquete Docker que consume Render.

## Estándares de desarrollo

El backend se mantiene compatible con Python 3.12, FastAPI, SQLAlchemy 2 y Pydantic 2. El frontend se construye con React y Vite. Las consultas deben usar parámetros, las respuestas no deben exponer contraseñas ni tokens y las rutas administrativas deben autorizarse en el backend.

Los cambios deben conservar nombres de rutas existentes, incluir validación de entrada, manejar transacciones con `commit`/`rollback`, actualizar la documentación y evitar secretos en Git. Los archivos de configuración deben usar variables de entorno y el despliegue debe ser reproducible desde el Dockerfile raíz y `SIRA-desplegable.zip`.

## Puertas de calidad

| Puerta | Verificación | Criterio de aprobación |
|---|---|---|
| Sintaxis backend | `python -m py_compile` sobre la aplicación | Cero errores |
| Análisis Python | Ruff usando `pyproject.toml` | Cero errores bloqueantes |
| Frontend | `npm run build` | Build exitoso |
| Análisis frontend | ESLint cuando esté instalado en el proyecto | Cero errores |
| Prueba funcional | `tests/e2e_test.py` contra la URL local o de staging | 32 comprobaciones OK, 0 fallos |
| Base de datos | `/api/health` y auditoría de claves foráneas | API y BD en estado `ok`; sin huérfanos |
| Empaquetado | `unzip -t SIRA-desplegable.zip` y build Docker | Paquete legible y contenedor arrancable |

## Métricas monitoreadas

La suite debe registrar al menos el número de casos ejecutados, aprobados y fallidos; el tiempo total; cobertura de endpoints críticos; resultado de compilación; disponibilidad reportada por `/api/health`; cantidad de errores HTTP 4xx/5xx en logs; tiempo de respuesta de login y operaciones principales; tamaño del build frontend; y número de vulnerabilidades de dependencias.

Los umbrales iniciales son cero fallos E2E, cero errores de compilación, cero secretos detectados, cero errores Ruff bloqueantes y cero registros huérfanos en la auditoría referencial. La disponibilidad y el rendimiento deben medirse en el entorno de despliegue; `/api/health` es un chequeo puntual y no reemplaza un monitor histórico.

## Herramientas configuradas en el proyecto

- **Ruff:** reglas y exclusiones en `pyproject.toml` para análisis estático Python.
- **Py_compile:** validación de sintaxis sin depender de un servidor activo.
- **Vite:** build reproducible mediante `frontend_sira/npm run build`.
- **Pruebas E2E:** `tests/e2e_test.py`.
- **GitHub Actions:** `.github/workflows/quality.yml` ejecuta compilación Python, Ruff, build del frontend y validaciones del ZIP en cada `push` o pull request.

ESLint se deja como siguiente puerta del frontend porque el repositorio actual no tenía el paquete ni una configuración compatible. El build de Vite sí está configurado y es obligatorio; agregar ESLint requiere incorporar sus dependencias al `package-lock.json` y resolver primero los hallazgos existentes.

## Procedimiento de entrega

El desarrollador ejecuta localmente las puertas disponibles, revisa el diff, actualiza documentación y genera el paquete de despliegue. GitHub Actions repite las verificaciones en un entorno limpio. Solo después se publica en `main`; Render puede iniciar el despliegue automático y se valida `/api/health` más la suite E2E contra la URL publicada.

## Evidencia y mantenimiento

Cada entrega debe conservar el SHA del commit, resultado de Actions, resultado E2E, URL o ambiente validado y cualquier migración SQL ejecutada. Si una métrica falla, el cambio no se considera listo: se corrige, se repite la verificación y se documenta la excepción si existe una aprobación explícita.
