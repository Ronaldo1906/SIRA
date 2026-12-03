Listo. El error 500 de la pantalla de Administración quedó corregido y el sitio está desplegado y en vivo con la versión `0473afe` más ese único arreglo.

## Qué causaba el 500

El registro de Render mostraba:

```
sqlalchemy.exc.ProgrammingError: (pymysql.err.ProgrammingError)
(1146, "Table 'sira.AuditoriaAdmin' doesn't exist")
```

al pedir `GET /api/admin/auditoria`. En `backend_sira/app/main.py` (dentro de `SIRA-desplegable.zip`), el bloque de arranque (`@app.on_event("startup")`) ejecutaba en un solo `try` tres sentencias: `ALTER TABLE Usuario ADD COLUMN estado`, `ALTER TABLE Ficha ADD COLUMN estado` y `CREATE TABLE IF NOT EXISTS AuditoriaAdmin`. Como `database/init.sql` ya crea esas columnas, el primer `ALTER` fallaba y se descartaba todo el bloque, así que la tabla de auditoría nunca llegaba a crearse y el endpoint reventaba con 500.

## Corrección aplicada (mínima)

Solo se tocó ese bloque de migración de arranque: ahora cada sentencia se ejecuta en su propio `try` con `commit`, y ante error hace `db.rollback()` sin abortar las demás; el `db.close()` también va en su propio `try`. No se cambió nada más del backend, ni el frontend, ni `init.sql`, ni el `Dockerfile`, ni el comando de arranque de Render (`/bin/sh /usr/local/bin/start-sira.sh`).

- Commit: `bf63130b8b0e9b6ddd48992e39ad2af534d0484a` — "fix: crear tabla AuditoriaAdmin al arrancar"
- Rama: `fix/auditoria-admin` (subida a GitHub). **`main` no se modificó**: sigue en `bf6693a4`.
- El ZIP corregido conserva las mismas 104 entradas que el original; el único archivo distinto es `backend_sira/app/main.py`.

Antes de subirlo lo probé en local con MariaDB 10.11: con el código original la tabla no existía y el endpoint daba 500; con el parche la tabla se crea al arrancar y responde 200.

## Despliegue en Render

- Servicio: `sira` (`srv-dc8rr0e1egvs73dcccmg`), runtime Docker, plan Free, Virginia.
- Deploy: `dep-dc8s5ipksfps73ad63pg` — **"Deploy succeeded | Live"**, 47.2 s, fuente `bf63130`.
- URL: https://sira-j9c6.onrender.com

## Verificación en producción

| Prueba | Resultado |
|---|---|
| `GET /` y `/administracion` | 200 |
| `POST /api/login` (admin) | 200, token emitido |
| `GET /api/admin/auditoria` | **200** (antes 500), devuelve `[]` |
| `GET /api/admin/resumen` | 200 |
| `usuarios`, `programas`, `instructores`, `fichas`, `aprendices`, `competencias` | 200 en todos |

Ya puedes entrar a https://sira-j9c6.onrender.com/administracion y la sección debe cargar sin el error 500.

Si quieres que el arreglo quede también en la rama principal, puedo fusionar `fix/auditoria-admin` en `main` (es un avance directo sobre `0473afe`, sin conflictos esperados); no lo hice para no alterar `main` sin tu confirmación.
