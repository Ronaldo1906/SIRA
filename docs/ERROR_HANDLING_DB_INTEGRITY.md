# Manejo de errores e integridad referencial

## Alcance

Este documento registra los controles actuales de SIRA, su ubicación en el código y las verificaciones necesarias para la entrega final. La palabra “robusto” se considera cumplida solo cuando el comportamiento está cubierto por código, logs, transacciones y pruebas; la documentación por sí sola no oculta las brechas pendientes.

## Manejo de errores por nivel

### Frontend

El cliente Axios centraliza la URL base y las vistas muestran los errores devueltos por la API. Las respuestas de autenticación y autorización se traducen en estados de sesión o mensajes de interfaz. La mejora pendiente es un interceptor global que normalice `401`, `403`, `422`, `5xx`, errores de red y expiración de sesión en un único componente de notificación.

### API FastAPI

`backend_sira/app/main.py` valida entradas y responde con `HTTPException` para casos de negocio: `400` para datos inválidos, `401` para falta de sesión o token incorrecto, `403` para permisos insuficientes, `404` para recursos inexistentes, `413` para archivos grandes y `503` para problemas de base de datos. También existe un fallback para endpoints inexistentes.

El arranque registra errores de conexión y el gestor de migraciones realiza `rollback` por sentencia fallida. Las operaciones de escritura existentes deben mantener la secuencia `try → execute → commit` y `except → rollback → log → respuesta controlada`.

### Servicios y seguridad

`PasswordService`, `TokenService`, `AuthorizationService`, `FileStorageService` y `DatabaseMigrationManager` encapsulan errores de seguridad, autorización, archivos y esquema. El almacenamiento valida tamaño, nombre, contenido vacío y permanencia de la ruta dentro de `UPLOAD_DIR`.

### Persistencia

SQLAlchemy expone `SQLAlchemyError`; las rutas que escriben deben capturarlo, ejecutar `rollback`, registrar el contexto sin contraseñas/tokens y devolver un error estable. No se deben devolver trazas SQL al usuario.

## Integridad referencial actual

El esquema fuente `RONALDO.sql` y el esquema incluido en `SIRA-desplegable.zip` contienen claves primarias, claves únicas y claves foráneas para las entidades principales: usuarios, instructores, aprendices, fichas, programas, competencias, resultados, actividades, entregas, retroalimentaciones, comentarios, repositorios y notificaciones. `Repositorio` además tiene un `CHECK` de exclusividad entre actividad y entrega.

Hay `ON DELETE CASCADE` explícito para la especialización de `Instructor` y `Aprendiz` respecto de `Usuario`. Varias otras relaciones no tienen `ON DELETE`/`ON UPDATE` explícito, por lo que el motor aplica su comportamiento por defecto y puede bloquear borrados con dependencias. Esto es integridad referencial válida, pero no una política completa de ciclo de vida.

`AuditoriaAdmin` se crea mediante migración de arranque y actualmente conserva `id_admin` como entero obligatorio. La FK hacia `Usuario` debe agregarse en una migración controlada después de comprobar que no existen registros huérfanos.

## Consultas de auditoría recomendadas

Antes de modificar reglas de borrado, ejecutar consultas como las siguientes en una copia de la base:

```sql
SELECT a.id_aprendiz FROM Aprendiz a
LEFT JOIN Usuario u ON u.id_usuario = a.id_aprendiz
WHERE u.id_usuario IS NULL;

SELECT e.id_entrega FROM Entrega e
LEFT JOIN Actividad a ON a.id_actividad = e.id_actividad
LEFT JOIN Aprendiz ap ON ap.id_aprendiz = e.id_aprendiz
WHERE a.id_actividad IS NULL OR ap.id_aprendiz IS NULL;

SELECT r.id_repositorio FROM Repositorio r
LEFT JOIN Actividad a ON a.id_actividad = r.id_actividad
LEFT JOIN Entrega e ON e.id_entrega = r.id_entrega
WHERE (r.id_actividad IS NOT NULL AND a.id_actividad IS NULL)
   OR (r.id_entrega IS NOT NULL AND e.id_entrega IS NULL);
```

El resultado esperado para cada consulta es cero filas. También debe comprobarse `SHOW ENGINE INNODB STATUS` ante fallos de integridad y mantener `FOREIGN_KEY_CHECKS=1` durante la operación normal. El uso temporal de `FOREIGN_KEY_CHECKS=0` en `init.sql` solo corresponde a reinicialización controlada del esquema.

## Acciones para marcar el requisito como final

1. Añadir manejadores globales FastAPI para `SQLAlchemyError` y excepciones inesperadas, con respuesta JSON uniforme, `request_id` y logging estructurado sin datos sensibles.
2. Añadir interceptor global de Axios para errores de sesión, autorización, validación, servidor y red.
3. Auditar todos los `commit` y `rollback` de `main.py`.
4. Definir explícitamente `ON DELETE` y `ON UPDATE` según reglas de negocio; no usar cascadas indiscriminadamente en auditoría o historial.
5. Crear una migración versionada para la FK de `AuditoriaAdmin` y probarla con datos reales anonimizados.
6. Incorporar pruebas de huérfanos, borrado restringido, cascada esperada y rollback.

## Estado de cumplimiento

El proyecto tiene controles funcionales y una base referencial sólida, pero este documento clasifica el requisito como **parcial** hasta implementar los manejadores globales, el interceptor frontend, las acciones referenciales explícitas y las pruebas automatizadas descritas arriba.
