# Estrategia de copias de seguridad y recuperación — SIRA

**Versión:** 1.0  
**Fecha:** 3 de diciembre de 2026  
**Alcance:** repositorio `Ronaldo1906/SIRA`, backend FastAPI, base de datos MariaDB/MySQL y despliegue Docker en Render.

## 1. Propósito

Definir cómo proteger los datos de SIRA y cómo recuperarlos ante borrado accidental, corrupción, error de despliegue, pérdida del servicio o incidente de seguridad. Este documento es una estrategia operativa: no afirma que existan copias automáticas ya configuradas.

## 2. Arquitectura observada y riesgo actual

El `Dockerfile` del paquete desplegable instala MariaDB dentro del mismo contenedor que ejecuta FastAPI. `start-sira.sh` inicializa la base `sira` y carga `/app/database/init.sql` en el directorio de datos MariaDB `/var/lib/mysql`; el backend se conecta a `127.0.0.1:3306`. El archivo `docker-compose.yml` describe también el servicio de base de datos local.

En los archivos revisados no se encontró una configuración declarativa de volumen persistente, destino de copias externas ni tarea programada de respaldo. En consecuencia:

- El contenedor o su filesystem **no debe considerarse una copia de seguridad**. En un servicio Render sin almacenamiento persistente, los datos escritos en el filesystem local pueden perderse al reemplazar la instancia o volver a desplegar.
- `SIRA-desplegable.zip`, `database/init.sql` y GitHub contienen código/esquema y datos iniciales, pero no son respaldo de los registros actuales de producción.
- GitHub no debe contener dumps de la base ni secretos. La estrategia requiere un destino privado, independiente del servicio y con acceso controlado.

**Acción prioritaria:** antes de depender de los datos de producción, confirmar si el servicio tiene almacenamiento persistente habilitado. Si no lo tiene, planificar el traslado de MariaDB a un servicio de base de datos administrado/persistente compatible y validar la migración. Un volumen persistente protege frente a ciertos reemplazos de contenedor, pero por sí solo no sustituye los respaldos externos.

## 3. Objetivos propuestos

| Métrica | Objetivo inicial | Significado |
|---|---:|---|
| RPO (pérdida máxima de datos) | 24 horas | Como máximo, perder los cambios posteriores al último respaldo diario confirmado. |
| RTO (tiempo para volver al servicio) | 4 horas | Objetivo para restaurar la base y validar el inicio de sesión y las funciones administrativas. |
| Retención diaria | 30 días | Copias diarias disponibles para recuperación operativa. |
| Retención mensual | 12 meses | Una copia mensual para recuperación histórica. |
| Prueba de restauración | Mensual | Restaurar una copia en un entorno aislado y registrar el resultado. |

Son objetivos propuestos y deben aprobarse según el volumen, criticidad y obligaciones de la institución. Si SIRA requiere menos pérdida de datos, aumentar la frecuencia (por ejemplo, cada 6 horas) y ajustar RPO/RTO.

## 4. Qué respaldar

1. **Base de datos de producción `sira`:** todas las tablas, estructura, índices y registros de usuarios, programas, instructores, fichas, aprendices, competencias, asignaciones y auditoría. El dump debe ser lógico, consistente y adecuado a la versión de MariaDB/MySQL que se utiliza.
2. **Esquema y recursos de inicialización:** `database/init.sql` y cualquier esquema o migración versionada. Estos archivos deben mantenerse en Git como código, no usarse como sustituto de los datos de producción.
3. **Archivos persistentes asociados a usuarios, si se incorporan:** el repositorio revisado no muestra un flujo de archivos subidos ni un directorio de medios persistente. Si se agrega esa función, incluir los archivos y su correspondencia con registros en la estrategia antes de habilitarla.
4. **Configuración necesaria para reconstruir el servicio:** instrucciones de despliegue, versiones y variables requeridas. Guardar los valores sensibles (contraseñas, claves de firma, tokens) en un gestor de secretos institucional; no incluirlos en los dumps, GitHub o este documento. Mantener inventario de nombres y responsables de secretos, y probar el procedimiento de rotación.
5. **Código fuente:** usar GitHub y proteger el acceso a la organización/repositorio. Git permite reconstruir el código, pero no restaura los datos operativos.

## 5. Frecuencia, destino y retención

- Ejecutar un respaldo lógico completo de `sira` **una vez al día**, fuera de las horas de mayor uso; registrar hora y zona horaria.
- Copiarlo inmediatamente a un almacenamiento privado separado de Render y de la instancia de base de datos. Usar una cuenta institucional con autenticación multifactor y permisos mínimos; idealmente, una cuenta de respaldo distinta a la de operación.
- Cifrar los archivos antes de transferirlos y exigir cifrado en tránsito. La clave de cifrado debe guardarse por separado en un gestor de secretos y tener un procedimiento de recuperación por personal autorizado.
- Conservar los últimos 30 respaldos diarios y 12 mensuales. Borrar copias vencidas de forma controlada, respetando cualquier política institucional de conservación de datos.
- Aplicar, si el proveedor lo permite, bloqueo contra modificación/borrado (inmutabilidad u Object Lock) a las copias de retención larga.
- Mantener un manifiesto por copia: fecha/hora, versión del motor, tamaño, checksum SHA-256, resultado del comando, destino y responsable. No guardar datos personales en nombres de archivos ni logs.

## 6. Procedimiento de creación de un respaldo lógico

El siguiente ejemplo es para una instancia donde `mariadb-dump` tiene acceso autorizado a la base. **No colocar la contraseña directamente en la línea de comandos ni registrar credenciales en el shell.** Proveerla mediante un archivo de opciones temporal con permisos `0600`, un gestor de secretos o el mecanismo seguro del proveedor. Guardar el resultado en un almacenamiento temporal seguro y transferirlo cifrado al destino externo; limpiar el temporal al confirmar la copia remota.

```bash
umask 077
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="sira-${STAMP}.sql.gz"

mariadb-dump \
  --defaults-extra-file=/ruta/segura/cliente.cnf \
  --host="$DB_HOST" --port="${DB_PORT:-3306}" \
  --user="$DB_USER" \
  --single-transaction --routines --events --triggers \
  --hex-blob --default-character-set=utf8mb4 \
  "$DB_NAME" | gzip -9 > "$OUT"

# Verificar que gzip puede leer el archivo y generar el checksum.
gzip -t "$OUT"
sha256sum "$OUT" > "${OUT}.sha256"
```

El cliente de respaldo debe ser compatible con la versión del servidor. En bases con tablas que no sean transaccionales, coordinar una ventana de mantenimiento o emplear un método que asegure consistencia. La persona responsable debe confirmar el código de salida de `mariadb-dump`, la integridad del gzip y la recepción en el destino remoto; un archivo local que no se haya copiado fuera de la instancia no cuenta como respaldo completado.

### Sobre el Render actual

Dado que la base se ejecuta dentro del contenedor de la aplicación, el comando anterior solo funcionará desde el entorno donde esté disponible MariaDB y con credenciales suficientes. La consola/Shell del servicio puede servir para una extracción puntual si está disponible, pero **no es un mecanismo de programación o almacenamiento confiable**. No depender de que un proceso programado dentro del contenedor siga ejecutándose ni dejar copias en `/tmp` o `/var/lib/mysql`. La automatización debe ejecutarse desde un proceso externo confiable o desde un proveedor de base de datos que ofrezca respaldos administrados, y enviar la copia a un destino independiente.

## 7. Procedimiento de restauración

1. Abrir un incidente y detener temporalmente escrituras si la base está corrupta o hay riesgo de sobrescribir datos válidos. Informar al responsable de SIRA y registrar hora, alcance y último punto de recuperación esperado.
2. Elegir el respaldo íntegro más reciente anterior al incidente. Verificar el checksum contra el manifiesto, descifrarlo en un entorno seguro y validar `gzip -t`.
3. Preparar una base aislada con una versión compatible de MariaDB/MySQL. No restaurar primero sobre producción; usar una base/servicio de recuperación para inspección y pruebas.
4. Crear la base destino y restaurar usando credenciales seguras. Ejemplo:

   ```bash
   gzip -dc sira-AAAAMMDDTHHMMSSZ.sql.gz \
     | mariadb --defaults-extra-file=/ruta/segura/cliente.cnf \
       --host="$DB_HOST" --port="${DB_PORT:-3306}" \
       --user="$DB_USER" "$DB_NAME"
   ```

5. Validar recuentos y relaciones de las tablas críticas, acceso de administrador, `/api/login`, `/api/admin/resumen`, `/api/admin/auditoria`, y funciones representativas de usuarios, fichas y programas. Revisar logs de aplicación y base de datos.
6. Tras la aprobación del responsable, cambiar la conexión de la aplicación a la base recuperada o restaurar los datos en la instancia de producción. Hacerlo con una ventana de mantenimiento y un punto de reversión claro.
7. Confirmar con usuarios autorizados que los datos recientes son coherentes, vigilar el servicio y crear una nueva copia completa después de la recuperación.
8. Documentar la duración, el respaldo usado, las diferencias de datos, los errores y las acciones preventivas. Eliminar con seguridad copias temporales y credenciales temporales.

La ejecución del restore sobre producción es una acción destructiva: requiere autorización del responsable del servicio y respaldo previo del estado actual cuando todavía sea recuperable.

## 8. Pruebas y supervisión

- Cada día: verificar que la tarea concluyó, el objeto remoto existe, su tamaño no es cero, el checksum coincide y se respeta la retención.
- Cada mes: restaurar la copia más reciente en un entorno aislado, ejecutar las validaciones de API anteriores y medir el RTO. No usar datos de prueba en una base accesible públicamente.
- Cada trimestre y después de cambios de infraestructura: revisar permisos, claves de cifrado, continuidad del destino remoto, instrucciones de restauración y responsables suplentes.
- Alertar al responsable si una copia falla, no llega al destino, no pasa la verificación o excede 24 horas de antigüedad. Tratar una tarea sin alerta de éxito verificable como fallida.
- Mantener un registro de prueba y guardar evidencia sin incluir contraseñas ni datos sensibles innecesarios.

## 9. Responsabilidades y seguridad

- **Responsable del servicio:** aprueba RPO/RTO, proveedores, retención y restauraciones en producción; asigna responsables y suplentes.
- **Operador autorizado:** revisa el resultado diario, investiga fallos, protege las copias y lleva el registro de pruebas.
- **Desarrolladores:** mantienen las instrucciones de reconstrucción y migraciones compatibles; no agregan secretos ni datos de producción a Git.

Las copias contienen datos personales y académicos. Limitar el acceso por rol, usar MFA, cifrado y auditoría del almacenamiento, y cumplir las políticas aplicables de protección de datos y conservación institucional. Cuando una cuenta o clave se vea comprometida, revocar/rotar credenciales, proteger las copias no afectadas y revisar accesos y logs.

## 10. Lista de implementación pendiente

- [ ] Confirmar en Render si el servicio tiene disco persistente y documentar su alcance; no asumirlo por el hecho de que la aplicación arranque.
- [ ] Evaluar y, si corresponde, migrar MariaDB embebida a un servicio administrado/persistente compatible.
- [ ] Elegir almacenamiento externo privado e independiente, responsable y mecanismo de cifrado/retención.
- [ ] Automatizar el respaldo diario fuera del contenedor de aplicación y configurar alertas de éxito/fallo.
- [ ] Hacer una copia inicial verificada y una prueba completa de restauración en un entorno aislado.
- [ ] Aprobar formalmente RPO/RTO y retención; revisar este documento después de cambios de arquitectura.

**Estado actual:** estrategia documentada; no se ha configurado ni verificado un servicio de respaldo automático ni se ha probado una restauración de producción. La primera prioridad es confirmar la persistencia real de la base en Render y asegurar un respaldo externo verificable.
