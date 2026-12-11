# CloudWatch: logs centralizados, métricas personalizadas y alarmas (AC-4 y AC-5)

Esta carpeta contiene todo lo que se configuró en Amazon CloudWatch:

| Archivo | Qué es |
|---|---|
| [`amazon-cloudwatch-agent.json`](./amazon-cloudwatch-agent.json) | Configuración del CloudWatch Agent en la instancia EC2 |
| [`dashboard-unificado.json`](./dashboard-unificado.json) | Código fuente del dashboard unificado del incidente |
| Este README | Explicación línea por línea del agente, filtros métricos, alarmas y consultas de Logs Insights |

## 1. Flujo de la telemetría (trazabilidad de la métrica personalizada)

```
Agenda (contenedor)                CloudWatch Logs                 Filtros métricos                    Métricas personalizadas        Alarma (Metric Math)             SNS
 logger.warn("agendamiento   ──▶  /andysmotors/plataformas  ──▶  "agendamiento descartado..."  ──▶  AgendamientosDescartados  ─┐
 descartado sin persistir")       stream "agenda"                 "peticion atendida" POST           AgendamientosSolicitados  ─┴▶  100 × m1 / m2 > 2 %   ──▶  andys-alertas-  ──▶ correo
 /var/log/andysmotors/agenda.log  (CloudWatch Agent, cada 5 s)    /api/agendamientos                 (AndysMotors/Negocio)           (SLA 98 %) → ALARM        soporte          a soporte
```

1. La aplicación escribe una línea JSON por evento en `/var/log/andysmotors/<plataforma>.log`
   (carpeta montada desde el contenedor al host).
2. El **CloudWatch Agent** lee los seis archivos y los envía al log group
   `/andysmotors/plataformas`, un *stream* por plataforma.
3. Dos **filtros métricos** revisan cada línea que llega: uno cuenta los agendamientos descartados y
   otro los agendamientos solicitados (cada `POST /api/agendamientos` atendido). Cada coincidencia
   suma 1 a su **métrica personalizada**.
4. La **alarma** calcula con Metric Math el **porcentaje de agendamientos no guardados** en cada
   minuto y lo compara con el SLA (máximo 2 %). Si lo supera, pasa a `ALARM` y publica en el tópico
   **SNS**, que envía el correo a soporte. Al normalizarse, vuelve a `OK` y avisa de nuevo.

## 2. CloudWatch Agent, explicado

JSON no admite comentarios, por eso la explicación va aquí, campo por campo.

| Campo | Valor | Por qué |
|---|---|---|
| `agent.metrics_collection_interval` | `60` | Métricas de memoria y disco cada 60 s: resolución estándar, sin costo extra de alta resolución |
| `agent.run_as_user` | `root` | Los archivos de `/var/log/andysmotors/` los crean los contenedores como root |
| `agent.logfile` | ruta del log del agente | Para diagnosticar si el agente no envía datos |
| `logs.force_flush_interval` | `5` | El agente envía lo acumulado cada 5 s (por defecto también 5 s; se deja explícito porque define el retraso mínimo de detección en CloudWatch) |
| `collect_list[].file_path` | `/var/log/andysmotors/<plataforma>.log` | Un archivo por plataforma: web, stock, agenda, crm, pagos y gateway |
| `collect_list[].log_group_name` | `/andysmotors/plataformas` | **Un solo log group** para las seis plataformas: un dashboard y una consulta de Logs Insights ven todo el incidente a la vez |
| `collect_list[].log_stream_name` | nombre de la plataforma | Un *stream* por plataforma para filtrar rápido por origen |
| `collect_list[].retention_in_days` | `30` | **Corrige el hallazgo de la EP3** (log group en "Nunca caduca"). 30 días cubren el análisis de un post-mortem y el cierre mensual. No se archiva en S3: no lo necesita el diseño y por eso tampoco está en la proyección de costos |
| `collect_list[].timezone` | `UTC` | Las líneas ya traen `ts` en UTC (ISO 8601) |
| `collect_list[].filters` | `exclude "ruta":"/health"` | **Decisión FinOps:** descarta antes de enviarlas las líneas de los *health checks* (HAProxy cada 5 s y Docker cada 30 s, en las seis plataformas). No aportan nada a un análisis y CloudWatch cobra USD 0,50 por GB ingerido. En la prueba representaron entre 4 % y 10 % del volumen en horario comercial (según el tráfico) y casi el 100 % de madrugada |
| `metrics.namespace` | `CWAgent` | Espacio de nombres por defecto del agente |
| `metrics.append_dimensions.InstanceId` | `${aws:InstanceId}` | Identifica la instancia sin escribir su ID a mano |
| `metrics.metrics_collected.mem` | `mem_used_percent` | CloudWatch no mide la memoria de EC2 por defecto. Se agrega solo esta métrica (1 métrica personalizada) |
| `metrics.metrics_collected.disk` | `used_percent` de `/`, `drop_device` | Uso del disco raíz, sin la dimensión `device` para no duplicar series |

Instalación y carga (en la instancia):

```bash
sudo dnf install -y amazon-cloudwatch-agent
sudo cp cloudwatch/amazon-cloudwatch-agent.json /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 \
     -s -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
```

La instancia usa el perfil `LabInstanceProfile`, así que el agente obtiene permisos del rol, sin
claves en ningún archivo.

## 3. Filtros métricos (métricas personalizadas)

Se crean en la consola: **CloudWatch > Grupos de registros > `/andysmotors/plataformas` >
Filtros de métricas > Crear filtro de métricas**. Todos usan *Valor de la métrica* `1`,
*Valor predeterminado* `0` y unidad `Count`.

| Filtro / métrica | Namespace | Patrón (sintaxis JSON) | Para qué |
|---|---|---|---|
| `AgendamientosSolicitados` | `AndysMotors/Negocio` | `{ $.servicio = "agenda" && $.mensaje = "peticion atendida" && $.metodo = "POST" && $.ruta = "/api/agendamientos" && $.status != 400 }` | Denominador del % de agenda |
| `AgendamientosDescartados` | `AndysMotors/Negocio` | `{ $.mensaje = "agendamiento descartado sin persistir" }` | `agenda_silenciosa` |
| `OportunidadesSinCliente` | `AndysMotors/Negocio` | `{ $.mensaje = "oportunidad creada sin cliente asociado" }` | `crm_huerfano` |
| `PagosProcesados` | `AndysMotors/Negocio` | `{ $.servicio = "pagos" && $.mensaje = "peticion atendida" && $.ruta = "/api/pagos" }` | Denominador del % de rechazo |
| `PagosRechazados` | `AndysMotors/Negocio` | `{ $.servicio = "pagos" && $.mensaje = "peticion atendida" && $.ruta = "/api/pagos" && $.status = 402 }` | `gateway_rechazos` |
| `PeticionesLentas` | `AndysMotors/Tecnico` | `{ $.mensaje = "peticion atendida" && $.duracion_ms > 1000 && $.servicio != "gateway" }` | `db_lenta`, `gateway_lento` |
| `ErroresDependencias` | `AndysMotors/Tecnico` | `{ $.mensaje = "timeout llamando a una dependencia" \|\| $.mensaje = "error de red llamando a una dependencia" }` | Caídas o timeouts entre plataformas |

Decisiones:

- **Sin dimensiones.** Cada filtro genera una sola métrica. Con la dimensión `sucursal`, el filtro
  de agenda generaría 5 métricas (5 × USD 0,30). El desglose por sucursal se obtiene gratis en el
  dashboard con Logs Insights. Es el mismo criterio de baja cardinalidad de la EP4.
- **Siete métricas de filtros + dos del agente = 9 métricas personalizadas**, dentro de las
  10 gratuitas de la capa gratuita de CloudWatch.
- **Proporciones y no solo conteos** para agenda y pagos: el volumen cambia según la hora (en la
  simulación, ~27 agendamientos por minuto antes del correo de las 10:30 y ~40 después; en la feria
  real, ~2 por minuto). Un umbral en porcentaje se conecta directamente con el SLA y sirve para
  cualquier volumen; un conteo fijo, no.
- No se usa el evento `"escenario de falla modificado"`: es una señal del laboratorio, no algo que
  exista en un incidente real.
- Los filtros solo cuentan eventos que llegan **después** de crearlos: se crean antes de simular.

## 4. Alarmas y notificación SNS

Tópico SNS: **`andys-alertas-soporte`** (tipo Estándar), con una suscripción por correo
**confirmada** antes de la simulación. Cada alarma notifica al pasar a `ALARM` (inicio de la falla)
y al volver a `OK` (fin de la falla), así el correo deja constancia de la duración.

| Alarma | Métrica o expresión | Período | Condición | Datos faltantes |
|---|---|---|---|---|
| **`AndysMotors-Agenda-AgendamientosDescartados`** (AC-5, principal) | `IF(m2 >= 5, 100 * m1 / m2, 0)` con m1 = `AgendamientosDescartados` y m2 = `AgendamientosSolicitados` (Suma) | 1 min | **> 2 %** en 1 de 1 período | No infringe |
| `AndysMotors-CRM-OportunidadesSinCliente` | `OportunidadesSinCliente` (Suma) | 1 min | ≥ 3 en 1 de 1 período | No infringe |
| `AndysMotors-Pagos-RechazosAnomalos` | `IF(m2 >= 10, 100 * m1 / m2, 0)` con m1 = `PagosRechazados` y m2 = `PagosProcesados` (Suma) | 5 min | **> 15 %** en 1 de 1 período | No infringe |
| `AndysMotors-Plataforma-PeticionesLentas` | `PeticionesLentas` (Suma) | 1 min | ≥ 10 en 2 de 2 períodos | No infringe |
| `AndysMotors-FinOps-IngestaLogs` | `AWS/Logs · IncomingBytes`, `LogGroupName=/andysmotors/plataformas` (Suma) | 1 hora | > 46.137.344 bytes (44 MB) en 2 de 2 períodos | No infringe |

Por qué esos umbrales (detalle en el README principal, sección 4.3):

- **Agenda: más de 2 % de agendamientos no guardados.** Es literalmente el SLA de éxito de negocio
  (≥ 98 %). `IF(m2 >= 5, …, 0)` exige al menos 5 solicitudes en el minuto para no alertar con
  tráfico mínimo (1 descarte de 1 solicitud sería 100 %). Se evalúa 1 de 1 período porque el
  post-mortem mostró que detectar tarde cuesta CLP 279.720 por agendamiento. En producción, con el
  volumen real de la feria (~2 por minuto), la misma expresión se usa con período de 5 minutos.
- **Oportunidades sin cliente ≥ 3 por minuto.** En operación normal este evento **no existe** (vale
  0); con ~40 oportunidades por minuto, 3 equivalen a ~7 %, sobre el 2 % que tolera el SLA de éxito de
  negocio. Se usa un conteo para mostrar también esa variante; la versión en porcentaje es análoga a
  la de agenda.
- **Pagos: más de 15 % de rechazos en 5 minutos.** Lo normal es 4 % (post-mortem 4.2). Un conteo fijo
  no sirve: en la simulación, solo por el 4 % normal, hay entre 5 y 7 rechazos cada 5 minutos. 15 % es
  casi 4 veces lo normal, y con ~100 pagos cada 5 minutos un 15 % por azar es prácticamente imposible.
  Con el 45 % del incidente, la alarma se dispara en el primer período completo. El mínimo de 10
  pagos evita falsas alarmas de madrugada.
- **Peticiones lentas ≥ 10 por minuto durante 2 minutos.** "Lenta" es más de 1 s: la mitad del SLO
  de latencia (2 s), como alerta temprana. En operación normal ninguna petición pasa de 1 s; con
  `db_lenta` hay ~100 por minuto. Se exigen 2 períodos seguidos para no alertar por un pico.
- **Ingesta de logs > 44 MB por hora durante 2 horas.** Controla el principal costo variable del
  diseño (AC-7). 44 MB es el doble de la tasa medida con el tráfico de la campaña (22 MB/h), que es
  la base de la proyección. Se exigen 2 horas seguidas para que un pico puntual no alerte. Si se
  dispara por crecimiento legítimo del negocio, la proyección quedó desactualizada: se actualizan
  juntos la proyección y el umbral, en vez de dejar la alarma en ALARM permanente.
- **"No infringe" con datos faltantes:** si no llegan logs (de madrugada) no hay evidencia de falla.

**Ninguna alarma queda en ALARM permanente cuando crece el tráfico:** las de agenda y pagos son
porcentajes, las de CRM y peticiones lentas cuentan eventos que valen 0 en operación normal, y la de
costo tiene un procedimiento explícito para recalibrarla.

**Definiciones exportadas.** Como las alarmas y los filtros se crean por consola, su configuración
exacta se exporta desde CloudShell a [`export/`](./export/) para que quede versionada en el
repositorio (no solo descrita):

```bash
aws cloudwatch describe-alarms --alarm-name-prefix AndysMotors > alarmas.json
aws logs describe-metric-filters --log-group-name /andysmotors/plataformas > filtros-metricos.json
aws sns list-subscriptions-by-topic --topic-arn <ARN del tópico> \
  --query 'Subscriptions[].{Protocolo:Protocol,Estado:SubscriptionArn}' > sns-suscripciones.json
```

## 5. Consultas de Logs Insights del dashboard

Todas usan el log group `/andysmotors/plataformas`.

**Eventos de falla por tipo, por minuto** (gráfico de líneas):
```
filter nivel != "info"
| stats sum(strcontains(mensaje, "agendamiento descartado")) as Agenda_descartados,
        sum(strcontains(mensaje, "oportunidad creada sin cliente")) as CRM_sin_cliente,
        sum(strcontains(mensaje, "dependencia")) as Errores_dependencias
  by bin(1m)
```

**Agendamientos descartados por sucursal** (barras):
```
filter mensaje = "agendamiento descartado sin persistir"
| stats count(*) as descartados by sucursal
| sort descartados desc
```

**Latencia por plataforma desde los logs** (tabla):
```
filter mensaje = "peticion atendida"
| stats pct(duracion_ms, 95) as p95_ms, avg(duracion_ms) as promedio_ms, count(*) as peticiones by servicio
| sort p95_ms desc
```

**Pagos por código de respuesta** (torta):
```
filter servicio = "pagos" and ruta = "/api/pagos"
| stats count(*) as pagos by status
| sort pagos desc
```

**Últimos eventos de advertencia y error, trazables por `request_id`** (tabla):
```
fields @timestamp, servicio, nivel, mensaje, sucursal, destino, request_id
| filter nivel != "info" and mensaje != "escenario de falla modificado"
| sort @timestamp desc
| limit 50
```

Para seguir una petición completa entre plataformas, se copia un `request_id` de la tabla y se busca:
```
filter request_id = "<request_id>" | fields @timestamp, servicio, mensaje, ruta, status, duracion_ms | sort @timestamp asc
```

## 6. Dashboard unificado

Se crea en **CloudWatch > Paneles > Crear panel** con el nombre
`AndysMotors-INC-2026-1114-Unificado`, y luego **Acciones > Ver/editar código fuente**, pegando
[`dashboard-unificado.json`](./dashboard-unificado.json) después de reemplazar `ACCOUNT_ID` (ID de la
cuenta, 12 dígitos) e `INSTANCE_ID` (ID de la instancia).

| Fila | Contenido |
|---|---|
| 1 | Estado de las cinco alarmas |
| 2 | Negocio: % de agendamientos no guardados (con la línea del SLA), oportunidades sin cliente y % de pagos rechazados, con la línea del umbral de cada alarma |
| 3 | Métricas técnicas: peticiones lentas, errores de dependencias, y CPU/memoria de la EC2 (para mostrar que la infraestructura "en verde" no veía el incidente) |
| 4 | Logs Insights: fallas por tipo en el tiempo, descartes por sucursal, latencia por plataforma, pagos por código, y costo de ingesta del log group calculado con Metric Math (`IncomingBytes` / 1 GiB × USD 0,50) |
| 5 | Logs Insights: tabla de los últimos eventos de advertencia y error, con su `request_id` para seguir una petición entre plataformas |
| 5 | Tabla con los últimos eventos de error, con su `request_id` |

**FinOps del dashboard:** los widgets de Logs Insights cobran por GB escaneado en cada refresco
(USD 0,005 por GB). Por eso el dashboard abre con un rango de 3 horas y la actualización automática
se activa solo mientras se observa un incidente.
