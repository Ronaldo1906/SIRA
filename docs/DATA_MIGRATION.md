# Migración de datos y esquema en SIRA

## Resumen

SIRA **sí utiliza migraciones**, pero actualmente son migraciones ligeras e idempotentes, no un sistema versionado con Alembic. Se usan en tres momentos distintos: instalación inicial, generación reproducible del esquema y arranque de una instalación existente.

## Dónde se utiliza cada mecanismo

| Ubicación | Qué hace | Cuándo se ejecuta | Tipo |
|---|---|---|---|
| `database/init.sql` | Crea/recrea tablas, restricciones y datos demo | Primera inicialización del volumen MariaDB mediante Docker Compose | Inicialización completa |
| `database/RONALDO.original.sql` | Fuente original del modelo SQL | No se ejecuta directamente en producción | Fuente histórica |
| `database/build_init_sql.py` | Genera `init.sql`, agrega `password`, estados, datos demo y correcciones | Cuando se modifica la fuente SQL o el esquema base | Generador reproducible |
| `scripts/init_db.sh` | Carga `database/init.sql` en una base manual y crea el usuario `sira` | Instalación local sin Docker | Inicialización manual |
| `backend_sira/app/services/database_migrations.py` | Ejecuta `CREATE TABLE IF NOT EXISTS AuditoriaAdmin` y agrega columnas `rol`, `estado` y `Ficha.estado` | Cada arranque de FastAPI, contra instalaciones existentes | Migración incremental |
| `backend_sira/app/main.py` | Invoca `DatabaseMigrationManager` en el evento startup | Arranque local, Docker o Render | Orquestación |

## Flujo de una instalación nueva

Con Docker Compose, MariaDB ejecuta `database/init.sql` solamente cuando el volumen `db_data` está vacío. Ese script crea la base `sira`, tablas, claves foráneas, restricciones y datos demo. Después FastAPI ejecuta el gestor incremental; si las tablas y columnas ya existen, las sentencias se omiten sin detener el arranque.

En instalación manual, `scripts/init_db.sh` carga el mismo `init.sql` y crea el usuario de aplicación. `build_init_sql.py` debe ejecutarse antes si se cambió `RONALDO.original.sql`.

## Flujo de una instalación existente

Al iniciar FastAPI, `models.Base.metadata.create_all()` crea tablas ausentes que estén representadas en los modelos. Luego `DatabaseMigrationManager.run()` ejecuta cada sentencia de forma independiente, confirma las exitosas y hace `rollback` de una sentencia fallida antes de continuar. Esto evita el problema que ocurrió con `AuditoriaAdmin`, donde una tabla faltante provocaba un error del panel administrativo.

Estas migraciones no eliminan datos existentes y no recrean la base. En cambio, `database/init.sql` sí contiene `DROP TABLE` y debe tratarse como un script de instalación o reinicialización de demo, nunca como una migración de producción sobre datos valiosos.

## Qué no existe todavía

No hay historial versionado de migraciones con Alembic, no hay tabla de versiones del esquema y no hay un comando automático para migrar datos entre Render, local y otro servidor. La migración actual tampoco modifica datos históricos para cambiar SHA-256 a Argon2id ni agrega todavía la FK de `AuditoriaAdmin`.

## Procedimiento seguro recomendado

Antes de cambiar el esquema en un entorno con datos reales, se debe exportar la base y respaldar `backend_sira/uploads` o el almacenamiento equivalente. Después se prueba el cambio en una copia, se ejecuta una migración incremental reversible cuando sea posible, se valida con `/api/health` y la suite E2E, y solo entonces se publica.

Un respaldo SQL local puede generarse con:

```bash
mkdir -p backups
mysqldump -h 127.0.0.1 -P 3306 -u sira -p \
  --single-transaction --routines --triggers sira \
  > backups/sira_$(date +%Y%m%d_%H%M%S).sql
```

La restauración se realiza sobre una base de destino previamente confirmada:

```bash
mysql -h 127.0.0.1 -P 3306 -u root -p sira < backups/sira_YYYYMMDD_HHMMSS.sql
```

En Render gratuito no debe asumirse persistencia de la base dentro del contenedor. Por ello, los respaldos deben ejecutarse desde un servicio externo o desde un entorno con almacenamiento persistente y conservarse fuera de Render. Los archivos subidos requieren un respaldo separado del SQL.

## Evolución recomendada

Para una entrega profesional, el siguiente paso es adoptar Alembic con una carpeta `backend_sira/alembic/versions/`, una tabla `alembic_version`, migraciones pequeñas con `upgrade/downgrade` y un comando de despliegue que ejecute `alembic upgrade head` antes de iniciar Uvicorn. Hasta realizar esa transición, las migraciones actuales están centralizadas y documentadas en `DatabaseMigrationManager`.
