# Plan de mejora de observabilidad · Andys Motors · INC-2026-1114

**Evaluación Final Transversal · ADY1103 Monitoreo y Observabilidad · Duoc UC**

| | |
|---|---|
| Estudiante | Benjamín Santis Hermosilla |
| Rol asumido | Ingeniero de Observabilidad e Infraestructura |
| Caso | Andys Motors · incidente Nivel 1 "Sábado de agendas fantasma" (14-nov-2026) |
| Entorno | AWS Academy Learner Lab · región `us-east-1` · 1 instancia EC2 `t3.medium` |
| Fecha de la simulación | 8 de diciembre de 2026, 21:21:59 a 22:23:39 (hora de Chile), velocidad ×6 (61,7 min reales) |

---

## Declaración de uso de Inteligencia Artificial

Sí se utilizaron herramientas de Inteligencia Artificial en este trabajo.

| Herramienta | Propósito específico |
|---|---|
| **Claude (Anthropic), modelo Claude Opus**, en la aplicación Claude | Analizar las instrucciones, el post-mortem y el código del caso; proponer la arquitectura; redactar y comentar los archivos de configuración (`prometheus.yml`, reglas, `docker-compose.yml`, agente de CloudWatch); generar el JSON de los tres dashboards de Grafana y del dashboard de CloudWatch; validar las consultas PromQL y las alertas contra una réplica local del entorno del caso; calcular la proyección financiera; redactar este informe y la guía de ejecución; guiar paso a paso la configuración en la consola de AWS; analizar la grabación de pantalla de la simulación para generar los GIF y ordenar y renombrar las capturas; calcular los tiempos de detección; redactar el prompt para la calculadora de precios |

Todo lo generado con IA fue revisado y ejecutado por el estudiante en su propio Learner Lab: las
evidencias (capturas, GIF, correos de SNS y bitácora) provienen de esa ejecución. Los precios de
AWS se verificaron en las páginas oficiales de precios.

**Prompts utilizados:**

1. *"Quiero que me ayudes en la realización de esta evaluación"*, adjuntando el PDF de
   instrucciones y pauta de la EFT y las indicaciones del docente (enlace al repositorio
   `asanchezo-duoc/ADY1103-Activities/Casos/AndysMotors/eft`)
2. *"ya había creado el repositorio con anterioridad, solo tendemos que actualizar los archivos o me
   equivoco?"*
3. *"esta bien, todo listo, continuo con el levantamiento de la infraestructura, pero quiero que edites la
   guia y me menciones en que secciones debo de sacar evidencia"*
4. Consultas durante la configuración en la consola, varias con captura de pantalla adjunta. Por
   ejemplo: *"no me deja conectarme por algun motivo a la instancia, revise el grupo de seguridad y esta bien configurado"*, *"me genera
   este error"*, *"aquí me dices que demo seleccionar 2 métricas, pero no me deja crea la alarma, solo
   se puede individual, es con formulas matematicas que se puede solucionar este problema?"*, *"a que te refieres con datos faltantes"*, *"asi es como tendria que estar
   configurado?"*.
5. *"voy a realizar la grabacion de pantalla, si sucede algun error te dire"* y *"ayudame a agenerar los gif para la entrega de la evaluación"*, para generar los GIF desde la grabación de
   pantalla de la simulación.
6. *"entonces que es lo que falta?"* 
7. *"ya tengo el dashboard, pero creo que lo configure de mala manera"* (dashboard unificado de CloudWatch).
8. *"vamos primero con el archivo, depues la calculadora y al ultimolos demas"* (reexportar las
    alarmas, AWS Pricing Calculator y cierre).
9. *"vamos con la calculadora de aws, como no podemosutilizar CostExplores, intentemos acercanos lo maximo posible a la misma cuota"*
10. *"sigamos con las demas"* (declaración de IA y publicación del repositorio).


---

## Índice

1. [Introducción](#1-introducción)
2. [Planteamiento del problema](#2-planteamiento-del-problema)
3. [Objetivos de la observabilidad](#3-objetivos-de-la-observabilidad)
4. [Desarrollo de la solución](#4-desarrollo-de-la-solución)
   - [4.1 Arquitectura](#41-arquitectura-propuesta)
   - [4.2 Métricas de infraestructura y PromQL](#42-métricas-de-infraestructura-exporters-y-promql)
   - [4.3 Umbrales y niveles de servicio](#43-umbrales-fundamentados-en-los-niveles-de-servicio)
   - [4.4 Instrumentación y logs](#44-instrumentación-y-logs)
   - [4.5 Alarmas y notificaciones](#45-alarmas-y-notificaciones)
   - [4.6 Dashboards](#46-dashboards)
   - [4.7 Estrategia FinOps](#47-estrategia-finops)
   - [4.8 Evidencias dinámicas y tiempos de detección](#48-evidencias-dinámicas-y-tiempos-de-detección)
5. [Conclusiones](#5-conclusiones)
6. [Estructura del repositorio y reproducción](#6-estructura-del-repositorio-y-reproducción)
7. [Referencias](#7-referencias)

---

## 1. Introducción

**Andys Motors** es una automotora chilena con cinco sucursales (Santiago Centro, Providencia, Maipú,
Concepción y Viña del Mar) que comercializa vehículos nuevos y usados certificados. Su sitio web no
vende: permite consultar el catálogo, solicitar contacto y **agendar visitas**. La venta la cierra un
ejecutivo en el **CRM**, y la reserva o el pie se cobra en la plataforma de **Pagos**, que autoriza
cada transacción con un **proveedor externo**. El ticket promedio es de **CLP 14.800.000** con un
margen bruto de 9 % (CLP 1.332.000 por venta).

En este modelo, el sitio y sus plataformas no generan ingresos por sí mismos: generan **las
oportunidades de venta** (una visita agendada, un cliente en el CRM, una reserva pagada). Por eso, que
una plataforma "esté arriba" no basta: lo que importa es que cada operación del cliente **quede
registrada**. Esa diferencia entre "el sistema responde" y "el negocio funciona" es el centro de este
informe.

La plataforma está compuesta por seis servicios (Sitio web, Stock, Agenda, CRM, Pagos y el proveedor
externo de pagos), una base de datos PostgreSQL central y un balanceador HAProxy. Durante las
evaluaciones parciales se definieron niveles de servicio, se diseñó un stack Prometheus/Grafana, se
centralizaron logs en CloudWatch (EP3) y se auditó el costo de la telemetría (EP4). Esos trabajos se
aprobaron, pero **no estaban implementados en producción** el día del incidente.

## 2. Planteamiento del problema

### 2.1 El incidente en cifras

El sábado 14 de noviembre de 2026, durante la Feria de Usados Certificados (la campaña más importante
del semestre), cuatro fallas se encadenaron entre las 10:12 y las 14:50:

| Hora | Falla | Qué vio el cliente o el negocio | Qué vio la infraestructura |
|---|---|---|---|
| 10:12 | `agenda_silenciosa`: Agenda 2.3.0 responde `201` sin guardar | 486 clientes con una visita confirmada que no existía | Nada: `201` en ~30 ms, sin errores |
| 11:05 | `db_lenta`: reporte de Marketing sin índice en la BD primaria | Todo más lento (300-900 ms extra por consulta) | CPU de RDS al 71 %, sin alarma |
| 11:40 | `gateway_lento`: el proveedor de pagos tarda 3-8 s | "Pagos lentos" en las cajas (ticket P3, no escalado) | CPU de EC2 bajo 46 % |
| 12:10 | `crm_huerfano`: oportunidades creadas sin cliente | 163 oportunidades que los vendedores no veían | Nada |
| 12:30 | `gateway_rechazos`: el antifraude rechaza ~45 % (normal 4 %) | 229 de 412 pagos fallidos (55,6 %) | Respuestas `402`, que no son una caída |

El incidente **no lo detectó ninguna alerta**: lo reportó la sucursal Maipú a las 13:20, cuando nueve
clientes llegaron con su confirmación en el teléfono y no figuraban en el sistema.

| Indicador | Valor |
|---|---|
| MTTD (desde la primera falla) | **3 h 08 min** |
| MTTA (hasta declarar Nivel 1) | 15 min |
| MTTR (hasta restablecer el servicio) | **4 h 38 min** |
| Alertas automáticas disparadas | **0** |
| Impacto económico directo | **CLP 154.843.440** (≈ USD 163.000), sin contar 38 reseñas de una estrella |

### 2.2 Acuerdos e indicadores de nivel de servicio afectados

Niveles de servicio corporativos de Andys Motors (post-mortem, sección 2.3), vigentes en horario
comercial (09:00-19:00):

| SLI (indicador) | Definición | SLO (objetivo interno) | SLA (compromiso) |
|---|---|---|---|
| Disponibilidad técnica | Respuestas no-5xx / respuestas totales | ≥ 99,5 % | ≥ 99,0 % |
| Latencia | p95 del tiempo de respuesta por plataforma | ≤ 2 s | ≤ 3 s |
| Éxito de negocio | Agendamientos confirmados en BD / solicitados | ≥ 99 % | ≥ 98 % |

Cumplimiento durante el incidente (ventana 10:00-15:00):

| SLI | SLO | Observado | Resultado | Falla que lo explica |
|---|---|---|---|---|
| Disponibilidad técnica (todas) | ≥ 99,5 % | 98,6 % (Pagos: 85,9 %) | **Incumplido, también el SLA** | `gateway_lento`, `gateway_rechazos`, `db_lenta` |
| Latencia p95 · Sitio web | ≤ 2 s | 1,9 s | Al límite | `db_lenta` (heredada de Stock) |
| Latencia p95 · Pagos | ≤ 2 s | 7,4 s | **Incumplido, también el SLA (3 s)** | `gateway_lento` |
| Éxito de negocio · Agenda | ≥ 99 % | **0 %** entre 10:12 y 14:50 | **Incumplido, también el SLA** | `agenda_silenciosa` |

El presupuesto de error mensual de los tres SLO se **consumió completo en un solo día** y se
congelaron los despliegues hasta fin de mes.

**Contraste con mis niveles de servicio previos.** En mi sección, la EP1 se reemplazó por un quiz, por
lo que no definí SLO propios en esa evaluación. En la EP3 propuse SLO de referencia, que ahora contrasto
con los corporativos:

| SLI | Mi SLO de referencia (EP3) | SLO corporativo (post-mortem) | Decisión en este plan |
|---|---|---|---|
| Persistencia de agendamientos | ≥ 99,5 % | ≥ 99 % (SLA 98 %) | Se adopta el corporativo, que es el acordado por la empresa. El mío era más exigente, pero ninguno de los dos estaba medido: el problema no era el número, era la ausencia de la medición |
| Latencia p95 de Pagos | < 1.000 ms | ≤ 2 s (SLA 3 s) | Se adopta el corporativo como SLO; mi valor de 1 s se reutiliza como **umbral de alerta temprana** (50 % del SLO) |

### 2.3 Por qué no se vio: ceguera técnica

La observabilidad de Andys Motors se diseñó desde la infraestructura (CPU, memoria, proceso vivo) y no
desde los resultados del negocio:

- Las únicas alarmas eran `CPUUtilization > 80 %`. La CPU nunca pasó de 46 % (EC2) y 71 % (RDS).
- Los *health checks* `/health` respondían `200`: dicen que el **proceso** vive, no que el **negocio**
  funcione.
- Las métricas de negocio (`agendamientos_confirmados_total`, `oportunidades_vinculadas_total`,
  `pagos_total`) **ya existían** en `/metrics`, pero **nadie las recolectaba**.
- Los logs registraban cada `"agendamiento descartado sin persistir"` con su sucursal, pero estaban en
  archivos locales de cada servidor que nadie leía.
- Nadie podía responder "¿cuánto dinero estamos perdiendo por minuto?", y por eso el ticket de pagos se
  trató como P3 durante una hora.

**Causa raíz (5 porqués):** ausencia de observabilidad orientada al negocio. Las fallas técnicas eran
inevitables; que duraran casi cinco horas, no.

### 2.4 Comportamiento anómalo reproducido con el simulador

El script `simular_incidente.py` reproduce la línea de tiempo con el reloj acelerado ×6 (la jornada de
09:00 a 15:10 dura ~62 minutos reales) y deja una bitácora con la hora real de cada falla. Lo observado
en la simulación oficial confirma el patrón del post-mortem:

| Falla | Señal técnica observada | Señal de negocio observada |
|---|---|---|
| `agenda_silenciosa` | **Ninguna**: Agenda sigue en `201`, p95 < 10 ms, 0 % de errores; CPU sin cambios | `agendamientos_confirmados_total` queda **plano** mientras `agendamientos_solicitados_total` sigue subiendo: el éxito de negocio cae de 100 % a 0 % |
| `db_lenta` | La p95 de Stock, CRM y Pagos sube a la vez (Agenda no, porque en modo silencioso ni siquiera escribe en la BD) y la de Web la hereda de Stock; la CPU no cambia | Menos operaciones completadas por minuto |
| `gateway_lento` | p95 del proveedor (`destino="gateway-externo"`) sube de ~0,4 s a 6-8 s y arrastra la p95 de Pagos | Los pagos siguen aprobándose, pero lentos |
| `crm_huerfano` | **Ninguna** | `oportunidades_vinculadas_total` deja de seguir a `oportunidades_creadas_total`: la vinculación cae a 0 % |
| `gateway_rechazos` | Más respuestas `402` en Pagos (no son errores 5xx) | `pagos_total{resultado="rechazado"}` pasa de ~4 % a ~45 % |

Valores medidos en la simulación oficial (dashboard unificado de CloudWatch, 21:15 a 22:30):
p95 calculada desde los logs de **7,9 s en Pagos y 7,4 s en el proveedor, frente a 3 ms en Agenda**, la
plataforma que estaba perdiendo los datos; rechazo de pagos de hasta **~55 %** en una ventana de 5 min;
y la CPU de la EC2 **bajo el 15 %** y la memoria en ~25 % durante todo el incidente. A las 21:43, nueve
minutos después de encenderse `agenda_silenciosa`, el dashboard de Negocio ya contaba **441 visitas
confirmadas al cliente que no existían en el sistema**.

Las fallas silenciosas (`agenda_silenciosa` y `crm_huerfano`) son exactamente las que más dinero
costaron y las que **ninguna métrica técnica puede ver**. Ese es el requisito que guía el diseño.

## 3. Objetivos de la observabilidad

**Objetivo general.** Que, si el incidente INC-2026-1114 se repite, cada una de sus fallas se detecte
**en minutos y no en horas**, se notifique automáticamente a soporte y se pueda medir **cuánto dinero se
está perdiendo mientras dura**, con un costo de operación justificado frente a esas pérdidas y vigilado.

**Objetivos específicos y cómo se miden:**

| # | Objetivo | Indicador de logro | Acción del post-mortem |
|---|---|---|---|
| O1 | Detectar las fallas silenciosas de negocio | Alerta de Agenda y de CRM en **< 5 min** desde que se enciende la falla (bitácora) | AC-2, AC-5 |
| O2 | Aislar la causa de las degradaciones técnicas | Distinguir con PromQL "BD lenta" de "proveedor lento" sin mirar la CPU | AC-1 |
| O3 | Notificar a soporte sin intervención humana | Correo de SNS recibido al pasar a `ALARM` | AC-5 |
| O4 | Centralizar los logs de las seis plataformas | Un log group con retención definida y un dashboard unificado | AC-4 |
| O5 | Traducir la falla a pesos en tiempo real | Panel de pérdida acumulada y ritmo de pérdida en CLP | AC-3 |
| O6 | Atribuir, justificar y controlar el costo de observar | 100 % de los recursos etiquetados, proyección anual vs. pérdidas y alarma sobre el costo variable | AC-6, AC-7 |

Las acciones AC-8 a AC-10 (prohibir despliegues en campaña, réplica de lectura para reportes y pruebas
de persistencia) son de proceso y desarrollo y quedan fuera del encargo técnico. Este plan las
**complementa**: si una de ellas falla, la observabilidad lo detecta.

## 4. Desarrollo de la solución

### 4.1 Arquitectura propuesta

```
                                   EC2 andys-motors-eft (t3.medium · Amazon Linux 2023 · LabInstanceProfile)
                 +------------------------------------------------------------------------------------+
 Internet :80 -->|  HAProxy :80 / :8404 ----------------------------------+                           |
                 |    web :8081   stock :8082   agenda :8083             |  /metrics (Prometheus)    |
                 |    crm :8084   pagos :8085   gateway :8086  postgres  |                           |
                 |       |                                               v                           |
                 |       |  /var/log/andysmotors/*.log        +---------------------+                |
                 |       |                                    |  Prometheus :9090   |<-- node_exporter :9100
                 |       v                                    |  reglas de registro |                |
                 |  CloudWatch Agent ---------------------+   |  reglas de alerta   |                |
                 |                                        |   +----------+----------+                |
                 |                                        |              v                           |
                 |                                        |   Grafana :3000                          |
                 |                                        |   1. Infraestructura (técnico)           |
                 |                                        |   2. Negocio (gerencia comercial)        |
                 |                                        |   3. Costos y Pérdidas (gerencia/finanzas)
                 +----------------------------------------|-------------------------------------------+
                                                          v
                         CloudWatch Logs  /andysmotors/plataformas (retención 30 días, 6 streams)
                              |  7 filtros métricos
                              v
                         Métricas personalizadas  AndysMotors/Negocio · AndysMotors/Tecnico
                              |                                   \
                              v                                    --> Dashboard unificado CloudWatch
                         5 alarmas CloudWatch --> SNS andys-alertas-soporte --> correo a soporte
                         (4 de fallas + 1 de costo de ingesta)
```

**Por qué esta arquitectura:**

| Decisión | Alternativa descartada | Justificación |
|---|---|---|
| **Prometheus + Grafana** para métricas | Publicar todo en CloudWatch con `PutMetricData` | Las aplicaciones ya exponen `/metrics` en formato Prometheus: recolectarlas no requiere tocar código. Prometheus guarda cada 15 s cientos de series sin costo por métrica; en CloudWatch, cada combinación de etiquetas sería una métrica de USD 0,30 al mes (el escenario A de la EP4 mostró cómo eso escala). PromQL permite histogramas (p95) y correlaciones que CloudWatch no calcula sobre métricas personalizadas |
| **CloudWatch** para logs, alarmas y notificación | Alertmanager de Prometheus con correo | CloudWatch es un servicio **administrado y externo a la instancia**: si la EC2 o el contenedor de Prometheus caen, los logs ya enviados y las alarmas siguen funcionando. SNS entrega el correo sin configurar un servidor SMTP. Además centraliza los logs que el post-mortem encontró dispersos |
| **Ambos a la vez** | Elegir uno solo | Son complementarios: Prometheus ve **números** (tasas, latencias, proporciones), CloudWatch ve **eventos** (cada agendamiento descartado, con su sucursal y `request_id`). La alerta de negocio se dispara por dos caminos independientes |
| **Una sola EC2 `t3.medium`** en el laboratorio | Monitoreo en una instancia aparte (Manual 2) | Recomendación del docente y del README del caso: ocho contenedores del caso + tres del monitoreo caben en 4 GB. Simplifica el Learner Lab (una IP, un agente, un grupo de seguridad). Los `mem_limit` de los contenedores de monitoreo protegen a las plataformas |
| Monitoreo en **otro proyecto de Compose** con `network_mode: host` | Agregar Prometheus al `docker-compose.yml` del caso | El observador no comparte ciclo de vida con lo observado (bajar el caso no apaga el monitoreo) y Prometheus alcanza los targets en `localhost:8081-8086`, las mismas direcciones del Manual 1 |
| **En producción**: monitoreo en su propia instancia | Mantener todo junto | En producción, el observador no debe caer con lo observado. La proyección financiera (4.7) ya incluye una EC2 dedicada al monitoreo |

Grupo de seguridad `andys-motors-eft-sg`: 22 (Instance Connect), 80 (sitio público), 3000 (Grafana) y
9090 (Prometheus) **solo desde "Mi IP"**, 8404 solo desde "Mi IP". El 9100 de node_exporter **no** se
abre: solo lo consulta Prometheus dentro de la misma instancia.

| Instancia lanzada (`t3.medium`, 30 GiB gp3) | Reglas de entrada del grupo de seguridad |
|---|---|
| ![](evidencias/capturas/00a-ec2-resumen-lanzamiento.png) | ![](evidencias/capturas/00b-security-group.png) |
| **Las 8 piezas del caso en ejecución (healthy)** | **Monitoreo en su propio proyecto de Compose** |
| ![](evidencias/capturas/00c-contenedores-apps.png) | ![](evidencias/capturas/00d-contenedores-observabilidad.png) |

El puerto 22 queda abierto a `0.0.0.0/0` porque EC2 Instance Connect se conecta desde los rangos de
AWS, no desde la IP del estudiante; en producción se reemplazaría por Session Manager.

### 4.2 Métricas de infraestructura: exporters y PromQL

**Stack desplegado** ([`observabilidad/docker-compose.yml`](observabilidad/docker-compose.yml)):

| Contenedor | Imagen | Función |
|---|---|---|
| `andys-prometheus` | `prom/prometheus:v3.5.0` | Recolección cada 15 s, reglas, retención **15 días o 2 GB** (rotación de datos) |
| `andys-node-exporter` | `prom/node-exporter:v1.9.1` | CPU, memoria, disco y red de la EC2 |
| `andys-grafana` | `grafana/grafana:11.6.0` | Tres dashboards y la fuente de datos cargados por *provisioning* desde el repositorio |

**Targets** ([`prometheus.yml`](observabilidad/prometheus/prometheus.yml), comentado línea por línea):

| Job | Targets | Qué aporta |
|---|---|---|
| `prometheus` | `localhost:9090` | Salud del propio monitoreo |
| `node` | `localhost:9100` | Infraestructura de la EC2 (exporter) |
| `andys-plataformas` | `localhost:8081` a `8086` | Métricas RED y de negocio de las seis plataformas, con las etiquetas `plataforma` y `criticidad` agregadas en el scrape |
| `haproxy` | `localhost:8404` | Estado de los backends y respuestas por código vistas desde el borde (exportador nativo de HAProxy) |

Optimización en la ingesta: `metric_relabel_configs` descarta series que nadie usa (`nodejs_gc_*`,
`nodejs_heap_space_*` y casi todo el exportador de HAProxy). Menos series = menos memoria y disco.

![Targets de Prometheus en UP](evidencias/capturas/01-prometheus-targets.png)

**Reglas de registro** ([`andys-registro.yml`](observabilidad/prometheus/reglas/andys-registro.yml)):
precalculan cada 15 s los SLI (disponibilidad, p95, éxito de agenda, vinculación del CRM, rechazo de
pagos) y las pérdidas en CLP. Así, el dashboard, la alerta y este informe usan **exactamente la misma
fórmula**, y Grafana lee una serie ya calculada en lugar de recalcular histogramas en cada refresco.

**Consultas PromQL para aislar fallas de infraestructura** (detalle y explicación en
[`promql/consultas.md`](promql/consultas.md)):

| # | Consulta | Qué falla aísla |
|---|---|---|
| 1 | `histogram_quantile(0.95, sum by (servicio, le) (rate(http_request_duration_seconds_bucket{route!="/health"}[5m])))` | Qué plataforma está lenta. Si 4 plataformas que usan la BD suben juntas → `db_lenta` |
| 2 | `histogram_quantile(0.95, sum by (destino, le) (rate(dependencia_request_duration_seconds_bucket[5m])))` | Latencia propia vs. heredada: el proveedor externo (`gateway-externo`) como causa de `gateway_lento` |
| 3 | `100 * sum by (servicio) (rate(http_requests_total{route!="/health",status_code=~"5.."}[5m])) / sum by (servicio) (rate(http_requests_total{route!="/health"}[5m]))` | Qué plataforma falla con errores de servidor (base del SLI de disponibilidad) |
| 4 | `count(andys:latencia_p95:segundos5m{servicio=~"stock\|agenda\|crm\|pagos"} > 0.5) or vector(0)` | Correlación de causa común: ≥ 3 plataformas degradadas a la vez = la base de datos |

| Consulta 1 · `db_lenta` | Consulta 2 · `gateway_lento` |
|---|---|
| ![PromQL 1](evidencias/capturas/02-promql-latencia-p95.png) | ![PromQL 2](evidencias/capturas/03-promql-dependencias.png) |
| **Consulta 3 · errores 5xx** | **Consulta 4 · causa común** |
| ![PromQL 3](evidencias/capturas/04-promql-errores-5xx.png) | ![PromQL 4](evidencias/capturas/05-promql-causa-comun.png) |


### 4.3 Umbrales fundamentados en los niveles de servicio

Criterio general: **amarillo / warning = se cruzó el SLO** (todavía se cumple con el cliente, pero se
gasta el presupuesto de error); **rojo / critical = se cruzó el SLA** o el negocio dejó de concretarse.
Los mismos valores se usan en los colores de los dashboards, en las alertas de Prometheus y en las
alarmas de CloudWatch.

| SLI | Verde | Amarillo | Rojo | Alerta | Fundamento |
|---|---|---|---|---|---|
| Éxito de agenda (confirmados / solicitados) | ≥ 99 % | 98-99 % | < 98 % | `AgendaNoPersisteAgendamientos`: < 98 % por 1 min, con ≥ 3 solicitudes en 5 min | SLO 99 % / SLA 98 %. Cada punto porcentual son visitas de CLP 279.720. El mínimo de 3 solicitudes evita alertar con tráfico casi nulo |
| Vinculación del CRM | ≥ 99 % | 98-99 % | < 98 % | `CRMOportunidadesSinCliente`: < 98 % por 1 min | No tiene SLO propio: se le aplica el de éxito de negocio porque mide lo mismo (que la operación quede registrada) |
| Latencia p95 | < 2 s | 2-3 s | > 3 s | `LatenciaSobreSLO` > 2 s por 2 min · `LatenciaDegradada` > 1 s por 2 min (temprana) | SLO 2 s / SLA 3 s. La alerta temprana al 50 % del SLO da margen para actuar; una plataforma sana responde en < 100 ms |
| Plataformas con BD degradadas a la vez | 0 | 1-2 | ≥ 3 | `BaseDeDatosDegradada`: ≥ 3 de stock, agenda, crm y pagos con p95 > 0,5 s, por 1 min | Correlación de causa común (consulta 4): una aplicación lenta afecta a una plataforma; la BD compartida, a todas. 0,5 s es 100 veces la latencia normal de stock y CRM |
| Latencia p95 del proveedor | < 2 s | 2-3 s | > 3 s | `ProveedorPagosLento` > 2 s por 1 min | Pagos hereda la latencia del proveedor: si él supera 2 s, Pagos incumple el SLO |
| Rechazo de pagos | < 8 % | 8-15 % | > 15 % | `PagosRechazosAnomalos` > 15 % por 2 min, con ≥ 5 pagos | Normal 4 % (post-mortem 4.2). 15 % es casi 4 veces lo normal; con el volumen del laboratorio, un umbral más cercano a 4 % se dispararía por azar |
| Disponibilidad | ≥ 99,5 % | 99-99,5 % | < 99 % | `DisponibilidadConsumePresupuesto` < 97 % por 2 min | SLO 99,5 % = presupuesto de error de 0,5 %. Se alerta cuando se consume 6 veces más rápido de lo sostenible (se agotaría en 5 días), práctica de *burn rate* de SRE |
| CPU / memoria / disco de la EC2 | < 70 / 75 / 75 % | hasta 80 / 85 / 85 % | sobre eso | `InstanciaCPUAlta`, `InstanciaMemoriaBaja`, `InstanciaDiscoLleno` por 5 min | Capacidad. Se conservan, pero ya no son la única defensa |

**De dónde sale cada SLO.** Los umbrales usan los niveles de servicio corporativos del post-mortem,
que son los que exige este encargo, y **mis SLO de la EP3 donde aportan**: el umbral de alerta temprana
de 1 s (`LatenciaDegradada`, filtro `PeticionesLentas`) es mi SLO de latencia de Pagos de la EP3
(p95 < 1.000 ms). La tabla de contraste está en la sección 2.2.

**Por qué esta frecuencia de detección (15 s de recolección, 1 min de confirmación).** Se justifica con
el presupuesto de error del SLO de éxito de negocio (99 %). Con el volumen real de la feria
(~1,75 agendamientos por minuto, post-mortem: 486 en 278 min) y 10 horas comerciales al día, un mes
tiene ~31.500 agendamientos, y el presupuesto de error (1 %) es de **~315 agendamientos**. Una falla
total como `agenda_silenciosa` lo consume a 1,75 por minuto:

| Tiempo hasta detectar | Presupuesto mensual consumido |
|---|---|
| 3 h 08 min (post-mortem) | **104 %**: el presupuesto completo, como ocurrió el 14-nov |
| ~1,5 min (esta solución: recolección cada 15 s, regla sobre una ventana de 5 min y `for: 1m`; medido en la sección 4.8) | **~0,8 %** |
| ~3 min (si la recolección fuera cada 60 s) | ~1,7 % |

Recolectar cada 15 s en vez de cada 60 s no cuesta nada adicional en Prometheus (es local) y reduce a
la mitad el presupuesto que se pierde por falla. Por eso se eligió.

**Tolerancia a fallas del rubro.** En una automotora, un agendamiento perdido no se "reintenta": el
cliente llega a la sucursal y no hay nadie esperándolo, y el valor esperado de ese cliente es
CLP 279.720. Por eso las alertas de negocio usan `for` de 1 minuto (se prefiere una falsa alarma
ocasional a 3 horas de ceguera), mientras que las de capacidad usan 5 minutos (un pico de CPU no le
cuesta dinero al negocio).

**Hallazgo de la línea base.** Antes de encender cualquier falla, el dashboard mostró a **Pagos con una
disponibilidad cercana a 99 %, bajo su SLO de 99,5 %**: el proveedor externo devuelve ~1 % de errores
propios en operación normal. El post-mortem no lo menciona porque nadie lo medía. Recomendación: un
reintento automático ante el error `502` del proveedor reduciría esa tasa a ~0,01 %. Por este hallazgo la
alerta de disponibilidad usa consumo de presupuesto y no el umbral de 99,5 % directo: si no, estaría
disparada todo el día y nadie le haría caso.

### 4.4 Instrumentación y logs

**Instrumentación del negocio.** Las plataformas del caso ya estaban instrumentadas con `prom-client`:
cada una expone métricas técnicas (RED) y de negocio en `/metrics`, con la etiqueta `servicio`. La
instrumentación de este plan consiste en **recolectarlas, agregarlas y darles significado**:

| Métrica de la aplicación | SLI / regla de registro que la usa |
|---|---|
| `agendamientos_solicitados_total`, `agendamientos_confirmados_total` (por `sucursal`) | `andys:agenda_exito:ratio5m`, `andys:agenda_exito_sucursal:ratio5m` |
| `oportunidades_creadas_total`, `oportunidades_vinculadas_total` | `andys:crm_vinculacion:ratio5m` |
| `pagos_total{resultado}`, `monto_transado_clp_total` | `andys:pagos_rechazo:ratio5m`, `andys:pagos_fallidos:ratio5m` |
| `http_request_duration_seconds`, `dependencia_request_duration_seconds` | `andys:latencia_p95:segundos5m`, `andys:proveedor_pagos_latencia_p95:segundos5m` |
| Todas las anteriores × parámetros económicos | `andys:perdida_clp:por_minuto`, `andys:perdida_acumulada_clp:total` |

**Logs.** Cada plataforma escribe una línea JSON por evento (`ts`, `nivel`, `servicio`, `mensaje`,
`request_id` y campos del evento) en `/var/log/andysmotors/<plataforma>.log`. El **CloudWatch Agent**
([configuración](cloudwatch/amazon-cloudwatch-agent.json), [explicación campo por campo](cloudwatch/README.md#2-cloudwatch-agent-explicado))
los envía a un único log group `/andysmotors/plataformas`, un stream por plataforma, con:

- **Retención de 30 días** (corrige el hallazgo de la EP3, donde el log group quedó en "Nunca caduca").
- **Filtro de exclusión de los *health checks*** antes de enviarlos (decisión FinOps, sección 4.7).

**Métricas personalizadas a partir de los logs.** Se eligió el camino de **filtros métricos** sobre el
log group (sin código adicional que mantener). Siete filtros convierten eventos en métricas de los
namespaces `AndysMotors/Negocio` y `AndysMotors/Tecnico`
([patrones y decisiones](cloudwatch/README.md#3-filtros-métricos-métricas-personalizadas)). La métrica
principal es `AndysMotors/Negocio · AgendamientosDescartados`, con el patrón
`{ $.mensaje = "agendamiento descartado sin persistir" }`, que junto a `AgendamientosSolicitados`
permite calcular con Metric Math el **porcentaje de agendamientos no guardados**, comparable
directamente con el SLA. El camino alternativo, un script con
`PutMetricData`, ya se implementó en la EP4; aquí no hace falta porque el evento de negocio ya existe en
el log.

![Log group con retención y etiquetas](evidencias/capturas/06-cloudwatch-log-group.png)

*Log group `/andysmotors/plataformas`: retención de 1 mes (antes "Never expire", observación de la EP3), protección contra eliminación activa y las 6 etiquetas FinOps.*

![Filtros métricos](evidencias/capturas/07-cloudwatch-filtros-metricos.png)

*Los 7 filtros de esta solución publican en `AndysMotors/Negocio` y `AndysMotors/Tecnico`, todos con valor 1, valor por defecto 0 y unidad `Count`. El filtro `agendamientos-descartados` (namespace `AndysMotors`, arriba a la izquierda) es el de la EP3: no lo usa ninguna alarma de esta entrega.*

### 4.5 Alarmas y notificaciones

Dos niveles de alerta, por dos caminos independientes:

| Camino | Dónde | Para qué |
|---|---|---|
| **Alarmas de CloudWatch + SNS** | 5 alarmas (4 sobre las métricas personalizadas y 1 de costo) → tópico `andys-alertas-soporte` → correo | **Notificación automática a soporte** (AC-5). Servicio administrado: funciona aunque la instancia caiga |
| **Alertas de Prometheus** | 12 reglas en [`andys-alertas.yml`](observabilidad/prometheus/reglas/andys-alertas.yml) | Detección fina (p95, proporciones, consumo de presupuesto). Se ven en Prometheus > Alerts, como marcas rojas en todos los paneles de Grafana y en las líneas de tiempo de detección |

| Alarma de CloudWatch | Condición | Falla que detecta |
|---|---|---|
| **`AndysMotors-Agenda-AgendamientosDescartados`** (principal) | % no guardados = 100 × descartados / solicitados **> 2 %** (SLA 98 %) en 1 minuto | `agenda_silenciosa` |
| `AndysMotors-CRM-OportunidadesSinCliente` | Suma ≥ 3 en 1 minuto (en operación normal vale 0) | `crm_huerfano` |
| `AndysMotors-Pagos-RechazosAnomalos` | % rechazados = 100 × rechazados / procesados **> 15 %** en 5 minutos (normal 4 %) | `gateway_rechazos` |
| `AndysMotors-Plataforma-PeticionesLentas` | Suma ≥ 10 por minuto, 2 minutos seguidos | `db_lenta`, `gateway_lento` |
| `AndysMotors-FinOps-IngestaLogs` | `AWS/Logs · IncomingBytes` del log group > 44 MB en 1 hora, 2 horas seguidas | Crecimiento anómalo del costo de logs (por ejemplo, un log de depuración olvidado) |

**Cobertura de las alarmas.** Cada falla del post-mortem y el principal costo variable tienen al menos
un control, y cada umbral está pensado para no quedar en ALARM permanente cuando el negocio crece:

| Qué se vigila | Control en CloudWatch | Control en Prometheus | ¿Puede quedar en ALARM permanente si crece el tráfico? |
|---|---|---|---|
| Agenda no guarda (`agenda_silenciosa`) | % no guardados > 2 % | `AgendaNoPersisteAgendamientos` | No: es un porcentaje; con más tráfico el % normal sigue en 0 |
| CRM sin cliente (`crm_huerfano`) | ≥ 3 por minuto | `CRMOportunidadesSinCliente` (%) | No: en operación normal el evento no existe (vale 0) con cualquier volumen |
| Rechazos de pagos (`gateway_rechazos`) | % rechazados > 15 % | `PagosRechazosAnomalos` (%) | No: es un porcentaje; un conteo fijo sí habría quedado en ALARM (descartado por eso) |
| BD lenta y proveedor lento | ≥ 10 peticiones > 1 s por minuto | `BaseDeDatosDegradada`, `LatenciaDegradada`, `ProveedorPagosLento` | No: en operación normal ninguna petición pasa de 1 s |
| Caída de una plataforma o errores 5xx | — (lo ve Prometheus) | `PlataformaSinRespuesta`, `DisponibilidadConsumePresupuesto` | No: proporción y estado `up` |
| Costo de ingesta de logs (el costo variable del diseño) | > 44 MB por hora, 2 h seguidas | — | Solo si el volumen real supera de forma sostenida el doble de la proyección: en ese caso la proyección quedó desactualizada y la alarma cumple su función. El procedimiento es revisar el origen del volumen y, si es crecimiento legítimo, actualizar juntos la proyección y el umbral |
| Costo fijo (EC2, EBS, dashboard) | No requiere alarma: no varía con el uso (70 % del costo) | — | — |

Cada alarma notifica al pasar a `ALARM` y al volver a `OK`: el par de correos deja constancia de cuánto
duró la falla. Ejemplo real de la simulación: la alarma de CRM pasó a `ALARM` a las 21:54:24 y volvió a `OK` a
las 22:19:24, con un correo en cada cambio ([captura](evidencias/capturas/T6b-crm-historial-alarm-y-ok.png)); la de pagos, a
`ALARM` a las 21:59:43 y a `OK` a las 22:19:43 ([captura](evidencias/capturas/T6c-pagos-historial-alarm-y-ok.png)). La justificación de cada umbral está en
[`cloudwatch/README.md`](cloudwatch/README.md#4-alarmas-y-notificación-sns).

#### Trazabilidad de la métrica personalizada, paso a paso (falla `agenda_silenciosa`)

Secuencia completa, desde la línea de log hasta el correo, con la hora de cada paso. La falla se
encendió a las **21:33:59** según la bitácora del simulador.

| # | Paso del flujo | Dónde se ve | Hora | Evidencia |
|---|---|---|---|---|
| 1 | La aplicación Agenda escribe el evento `"agendamiento descartado sin persistir"`, con sucursal y `request_id` | Archivo `/var/log/andysmotors/agenda.log` en la EC2 | 21:36:43 (línea capturada; la falla está activa desde 21:33:59) | `T1-log-origen.png` |
| 2 | El CloudWatch Agent envía la línea al log group | `/andysmotors/plataformas` > stream `agenda` | 21:37:40 (mismo tipo de evento, segundos después) | `T2-log-cloudwatch.png` |
| 3 | El filtro métrico reconoce el patrón | Filtro `AgendamientosDescartados` > Probar patrón | — | `T3-filtro-coincidencias.png` |
| 4 | La métrica personalizada sube desde 0 | Métricas > `AndysMotors/Negocio` > `AgendamientosDescartados` y `AgendamientosSolicitados` | desde 21:34 | `T4-metrica-personalizada.png` |
| 5 | La expresión de la alarma (% no guardados) cruza el 2 % y la alarma pasa a `ALARM` | Alarma `AndysMotors-Agenda-AgendamientosDescartados`, gráfico con la línea del umbral | **21:35:31** | `T5-alarma-alarm.png` |
| 6 | El historial registra el cambio de estado y la acción de SNS | Pestaña Historial de la alarma | 21:35:31 (00:35:31 UTC) | `T6-alarma-historial.png` |
| 7 | Soporte recibe el correo de SNS | Bandeja de entrada | 21:35 | `T7-correo-sns.png` |

![Trazabilidad animada](evidencias/gif/05-trazabilidad-cloudwatch.gif)

| 1. Origen del log | 2. Log en CloudWatch | 3. Filtro métrico |
|---|---|---|
| ![](evidencias/capturas/T1-log-origen.png) | ![](evidencias/capturas/T2-log-cloudwatch.png) | ![](evidencias/capturas/T3-filtro-coincidencias.png) |
| **4. Métrica personalizada** | **5. Alarma en ALARM** | **6. Historial** |
| ![](evidencias/capturas/T4-metrica-personalizada.png) | ![](evidencias/capturas/T5-alarma-alarm.png) | ![](evidencias/capturas/T6-alarma-historial.png) |
| **7. Correo de SNS** | **Suscripción confirmada** | **Segunda alarma (`db_lenta`), 21:44** |
| ![](evidencias/capturas/T7-correo-sns.png) | ![](evidencias/capturas/10-sns-suscripcion-confirmada.png) | ![](evidencias/capturas/T7b-correo-peticiones-lentas.png) |

La configuración exacta de las cinco alarmas, los siete filtros y la suscripción, exportada desde la
cuenta, está en [`cloudwatch/export/`](cloudwatch/export/) (comandos en la captura
[`17-cloudshell-exportacion.png`](evidencias/capturas/17-cloudshell-exportacion.png)).

Configuración de cada alarma en la consola (umbral, períodos, tratamiento de datos faltantes y acciones):

| Agenda (% no guardados) | CRM | Pagos (% rechazados) |
|---|---|---|
| ![](evidencias/capturas/09e-alarma-agenda.png) | ![](evidencias/capturas/09c-alarma-crm.png) | ![](evidencias/capturas/09d-alarma-pagos.png) |
| **Peticiones lentas** | **FinOps: ingesta de logs** | **Notificación en `ALARM` y en `OK`** |
| ![](evidencias/capturas/09b-alarma-peticiones-lentas.png) | ![](evidencias/capturas/09a-alarma-finops-ingesta.png) | ![](evidencias/capturas/09f-alarma-notificacion-alarm-y-ok.png) |

Durante la simulación, dos alarmas en `ALARM` a la vez (agenda y peticiones lentas):

![Alarmas en ALARM](evidencias/capturas/11-cloudwatch-alarmas-en-alarm.png)

![Alertas de Prometheus disparadas](evidencias/capturas/12-prometheus-alertas.png)

*Prometheus > Alerts a las 22:02: las tres alertas de negocio y cuatro técnicas en `FIRING`; las de la instancia siguen inactivas, porque la EC2 nunca estuvo en riesgo.*

| Alertas a las 21:59 (pagos aún en `PENDING`) | Detalle de una regla: expresión, `for`, etiquetas `slo` y `severity`, descripción para soporte |
|---|---|
| ![](evidencias/capturas/12b-prometheus-alertas-detalle.png) | ![](evidencias/capturas/12c-prometheus-regla-agenda.png) |

### 4.6 Dashboards

Los tres dashboards se cargan solos al iniciar Grafana desde
[`observabilidad/grafana/dashboards`](observabilidad/grafana/dashboards). Todos cumplen los mínimos
del encargo: **más de 3 paneles con distintos tipos de visualización**, títulos con unidades y ejes
rotulados, **umbrales con colores dinámicos derivados de los SLO/SLA** (sección 4.3), marcas verticales
rojas cuando se dispara una alerta crítica y un cursor compartido entre paneles para correlacionar.

#### Dashboard 1 · Infraestructura (equipo técnico, lenguaje técnico)

Pregunta: *¿está sana la plataforma y qué componente o dependencia se degradó?*

| Panel | Tipo | Unidad | Semáforo |
|---|---|---|---|
| Targets de Prometheus (`up`) | Stat | UP/DOWN | rojo si DOWN |
| CPU, memoria y disco de la EC2 | Gauge (×3) | % | 70/80 · 75/85 · 75/85 % |
| Latencia p95 por plataforma | Serie de tiempo con bandas | s | 2 s SLO · 3 s SLA |
| Latencia p95 de llamadas a dependencias | Serie de tiempo con bandas | s | 2 s · 3 s |
| Disponibilidad por plataforma | Barra (bar gauge) | % | 99,5 % SLO · 99 % SLA |
| Tasa de errores 5xx | Serie de tiempo | % | 0,5 % · 1 % |
| Tasa de peticiones | Serie de tiempo | req/s | — |
| Plataformas con BD degradadas | Stat | n.º | 1 · 3 |
| Respuestas 402 de Pagos | Stat | % | 8 % · 15 % |
| Resumen RED por plataforma | Tabla con celdas coloreadas | req/s, %, s | SLO/SLA |
| HAProxy: respuestas por código | Serie de tiempo | resp/s | — |
| Línea de tiempo de detección (alertas técnicas) | *State timeline* | — | rojo = disparada |

![Dashboard de Infraestructura reaccionando al incidente](evidencias/gif/01-infraestructura.gif)

![Infraestructura durante db_lenta](evidencias/capturas/19b-grafana-infraestructura-db-lenta.png)

*21:43, durante `db_lenta`: tres plataformas con la BD degradada a la vez (la causa común), mientras CPU, memoria y disco de la EC2 siguen en verde.*

#### Dashboard 2 · Negocio (gerencia comercial, lenguaje ejecutivo)

Pregunta: *¿se están concretando de verdad las visitas, las oportunidades y los pagos?*

| Panel | Tipo | Unidad | Semáforo |
|---|---|---|---|
| Visitas agendadas que quedaron registradas | Stat con tendencia | % | 99 % · 98 % |
| Oportunidades con cliente asignado | Stat con tendencia | % | 99 % · 98 % |
| Pagos aprobados | Stat con tendencia | % | 92 % · 85 % |
| Visitas: solicitadas vs. registradas | Serie de tiempo (2 líneas) | visitas/min | la brecha es la falla |
| Oportunidades: creadas vs. con cliente | Serie de tiempo (2 líneas) | oportunidades/min | la brecha es la falla |
| Pagos por resultado | Barras apiladas | pagos/min | verde/rojo/naranjo por resultado |
| Visitas registradas por sucursal | Barra (bar gauge) | % | 99 % · 98 % |
| Monto aprobado y visitas no registradas en el período | Stat | MM CLP, n.º | — |
| ¿Cuándo avisó el sistema? | *State timeline* | — | rojo = alerta activa |

![Dashboard de Negocio reaccionando al incidente](evidencias/gif/02-negocio.gif)

![Negocio durante agenda_silenciosa](evidencias/capturas/19a-grafana-negocio-durante-incidente.png)

*21:43: 0 % de visitas registradas, 441 visitas confirmadas al cliente que no existen en el sistema y la franja roja de la alerta en la línea de tiempo.*

#### Dashboard 3 · Costos y Pérdidas (gerencia general y finanzas, lenguaje ejecutivo)

Pregunta: *¿cuánto dinero estamos perdiendo ahora y cuánto cuesta evitarlo?*

La pérdida se valoriza con los parámetros de la sección 4.2 del post-mortem (valor esperado = margen
× conversión):

| Evento | Fórmula PromQL (regla `andys:perdida_clp:por_minuto`) | CLP por evento |
|---|---|---|
| Visita no registrada | (solicitados − confirmados) × 279.720 | 279.720 |
| Oportunidad sin cliente | (creadas − vinculadas) × 186.480 | 186.480 |
| Reserva no pagada | máx(fallidos − 4 % del total, 0) × 22 % de abandono × 1.132.200 | 249.084 efectivo |

| Panel | Tipo | Unidad |
|---|---|---|
| Pérdida estimada acumulada | Stat | MM CLP |
| Ritmo de pérdida actual | Stat | MM CLP/hora |
| Pérdida por causa | Dona (*pie chart*) | MM CLP y % |
| Pérdida acumulada por causa | Áreas apiladas | MM CLP |
| Ritmo de pérdida por causa | Serie de tiempo con umbrales | MM CLP/hora |
| Costo mensual de la observabilidad | Stat | MM CLP/mes |
| Costo de observar el período | Stat | CLP |
| Tiempo de falla que paga un año de observabilidad | Stat | segundos |
| Costo anual de observar vs. pérdida del 14-nov | Gauge | % |
| Un año de observabilidad vs. un incidente | Barra (bar gauge) | MM CLP |
| Alertas activas | *State timeline* | — |

La ventana de cálculo es de **5 minutos** para el ritmo (reacciona en menos de un minuto a una falla
total) y **desde el inicio de la jornada** para la pérdida acumulada (diferencia entre contadores, que
en operación normal vale 0). Los pagos con error del proveedor en la línea base (~1 %) generan una
pérdida pequeña y constante: es real, porque un pago con error también es una reserva en riesgo.

![Dashboard de Costos y Pérdidas reaccionando al incidente](evidencias/gif/03-costos-perdidas.gif)

*Grabado durante la simulación oficial. El panel "Tiempo de falla que paga un año de observabilidad" aparece en
"0,0 min" porque se grabó antes de corregir su unidad: con pérdidas de millones por minuto, el valor real es de
segundos, y el JSON del repositorio ya lo muestra en segundos. Las cifras de pérdida están infladas por el volumen
del generador (27-40 agendamientos por minuto frente a ~2 de la feria real); la proyección financiera de la
sección 4.7 usa las cifras del post-mortem.*

#### Dashboard unificado en CloudWatch (AC-4)

`AndysMotors-INC-2026-1114-Unificado` ([código fuente](cloudwatch/dashboard-unificado.json)): estado de
las cinco alarmas, métricas personalizadas de negocio y técnicas con la línea del umbral de cada
alarma, CPU y memoria de la EC2, cuatro widgets de **Logs Insights** que procesan los logs del incidente
(fallas por tipo en el tiempo, descartes por sucursal, latencia por plataforma, pagos por código), el
costo de ingesta del log group con Metric Math y una tabla de los últimos errores con su `request_id`.

![Dashboard unificado de CloudWatch](evidencias/capturas/08-cloudwatch-unificado.png)

*Rango de la simulación oficial (21:15 a 22:30): cada métrica cruza la línea del umbral de su alarma cuando se enciende su falla y vuelve a 0 al apagarse. El widget de estado muestra el estado actual (OK), porque las fallas ya terminaron; el paso por `ALARM` queda en el historial de cada alarma (T6).*

### 4.7 Estrategia FinOps

#### Etiquetado

Taxonomía de la EP4 (`Entorno`, `Responsable`, `CentroDeCostos`, `Proyecto`, `Plataforma`) **mejorada
con `AccionCorrectiva`**, que une cada recurso con la acción del post-mortem que lo justifica. Se
aplicó a la instancia, su volumen, el grupo de seguridad, el log group, el tópico SNS, las cinco
alarmas y el dashboard. Detalle y valores en [`finops/etiquetas.md`](finops/etiquetas.md).

| Etiquetas de la EC2 | Etiquetas del log group | Verificación por CloudShell | Etiquetas del tópico SNS |
|---|---|---|---|
| ![](evidencias/capturas/13-tags-ec2.png) | ![](evidencias/capturas/14-tags-log-group.png) | ![](evidencias/capturas/15-tags-verificacion.png) | ![](evidencias/capturas/10b-sns-etiquetas.png) |
| **Etiquetas del volumen EBS** | **Etiquetas del grupo de seguridad** | | |
| ![](evidencias/capturas/13b-tags-volumen.png) | ![](evidencias/capturas/13c-tags-security-group.png) | | |


#### Control del costo: alarma, Cost Explorer y presupuesto

| Herramienta | En el laboratorio | En producción |
|---|---|---|
| Alarma de costo (`AndysMotors-FinOps-IngestaLogs`) | **Implementada**: vigila el único costo variable del diseño, la ingesta de logs (> 44 MB/h durante 2 h) | Igual, con el umbral recalibrado junto a la proyección |
| Cost Explorer | No está disponible en el Learner Lab; la proyección se contrastó con AWS Pricing Calculator (más abajo) | Activar `Proyecto`, `CentroDeCostos` y `AccionCorrectiva` como **etiquetas de asignación de costos** para ver el gasto real agrupado por proyecto y por acción del post-mortem |
| AWS Budgets | No se creó en el laboratorio | Presupuesto mensual de **USD 45** filtrado por `Proyecto=AndysMotorsObservabilidad`, con aviso por correo al 80 % del gasto real y al 100 % del pronosticado, al mismo tópico SNS de soporte |

La alarma detecta un desvío **en horas** (un log de depuración olvidado); el presupuesto, **en el mes**
(cualquier recurso nuevo que nadie etiquetó como gasto de observabilidad). Juntos cubren el costo
variable y el total.

#### Optimizaciones de costo aplicadas

| Optimización | Dónde | Efecto |
|---|---|---|
| Excluir los *health checks* de los logs antes de enviarlos | Filtro `exclude` del CloudWatch Agent | Entre 4 % y 10 % menos ingesta en horario comercial (según el tráfico) y casi el 100 % de madrugada, cuando solo hay *health checks* |
| Retención de 30 días | Log group | El almacenamiento no crece indefinidamente (hallazgo EP3) |
| Métricas de filtros sin dimensiones | Filtros métricos | 1 métrica por filtro en vez de 1 por sucursal; el desglose sale gratis de Logs Insights |
| Alarmas en porcentaje con Metric Math | Alarmas de agenda y pagos | El umbral es el SLA y sirve para cualquier volumen de tráfico, sin recalibrar |
| 9 métricas personalizadas en total | Filtros + agente | Dentro de las 10 gratuitas de CloudWatch |
| Descartar series sin uso en Prometheus | `metric_relabel_configs` | Menos memoria y disco en la instancia |
| Retención de Prometheus 15 días / 2 GB | Flags de arranque | El disco de la EC2 no se llena |
| Métricas de alta frecuencia en Prometheus y no en CloudWatch | Arquitectura | Las métricas no se cobran por serie |
| Rango de 3 h y refresco manual en el dashboard de CloudWatch | Dashboard | Logs Insights cobra por GB escaneado en cada refresco |

#### Proyección financiera (AC-7)

**Criterio:** cada cifra sale de una medición del laboratorio, de un dato del post-mortem o de un
precio público de AWS. Donde hay un supuesto, se declara y se muestra cuánto cambia el resultado si
el supuesto falla (análisis de sensibilidad). No se incluye nada que el diseño no use.

**Base de volumen de logs: medida, no supuesta.** Con el filtro de *health checks* activo, el log
group recibió **~11 MB por hora** con el tráfico normal y **~22 MB por hora** con el de la campaña
(métrica `AWS/Logs · IncomingBytes`, widget de costo del dashboard unificado). En la simulación
oficial, la hora de mayor carga (21:00 a 22:00, con las cinco fallas activas) registró **16,03 MB**
(USD 0,0078; captura [`08b-finops-ingesta-medida.png`](evidencias/capturas/08b-finops-ingesta-medida.png)).
La tasa de 22 MB/h usada abajo queda un 37 % por encima de lo medido, así que la proyección no
subestima el costo: a 16 MB/h el mes daría 4,7 GB en vez de 6,45 GB.
Para el mes se usa la tasa de campaña en todo el horario comercial, el caso más caro:

> 22 MB/h × 10 h/día × 30 días = 6.600 MB ≈ **6,45 GB/mes**

Fuera del horario comercial solo hay *health checks*, que el agente descarta, así que el aporte
nocturno es prácticamente cero. Esta base es **conservadora**: el generador del laboratorio produce
~27-40 agendamientos por minuto, contra ~2 por minuto de la feria real (486 en 278 min, post-mortem
5.1), así que es poco probable que producción genere más logs que el laboratorio.

**Costo mensual de la observabilidad en producción** (us-east-1, precios on-demand públicos de AWS,
arquitectura de producción con el monitoreo en una instancia dedicada):

| Componente | Cálculo | USD/mes |
|---|---|---|
| EC2 `t3.medium` dedicada a Prometheus + Grafana | 730 h × USD 0,0416 | 30,37 |
| EBS gp3 30 GB (base de datos de Prometheus, 15 días / 2 GB) | 30 GB × USD 0,08 | 2,40 |
| CloudWatch Logs · ingesta | 6,45 GB × USD 0,50 | 3,22 |
| CloudWatch Logs · almacenamiento | 6,45 GB × USD 0,03 (retención 30 días: se guarda como máximo un mes) | 0,19 |
| Métricas personalizadas | 9 (7 filtros + 2 del agente) × USD 0,30, sin descontar la capa gratuita | 2,70 |
| Alarmas estándar | 7 métricas en alarmas × USD 0,10 (las dos alarmas con Metric Math cuentan 2 métricas cada una) | 0,70 |
| Dashboard de CloudWatch | 1 × USD 3,00 | 3,00 |
| Logs Insights (widgets del dashboard) | 5 widgets × 3 h × 22 MB = 0,32 GB por apertura × 20 aperturas/día × 30 días = 193 GB × USD 0,005 | 0,97 |
| Amazon SNS (correo) | Primeros 1.000 correos al mes gratis | 0,00 |
| **Total** | | **USD 43,55/mes ≈ CLP 41.373/mes** |
| **Total anual** | | **USD 522,61 ≈ CLP 496.479/año** |

Tipo de cambio: CLP 950 por USD. **Fuera del diseño, y por eso fuera del costo:** archivo de logs en
S3 o Athena (la retención de 30 días cubre el análisis de un post-mortem y el cierre mensual) y
Amazon Managed Service for Prometheus/Grafana (se usa la versión de código abierto en EC2).

**Contraste con AWS Pricing Calculator.** La misma configuración, ingresada en la calculadora oficial
([estimación pública](https://calculator.aws/#/estimate?id=4a029fc952243a94de2aeb7556ba0a5f5fc0cc1e),
captura [`16-pricing-calculator.png`](evidencias/capturas/16-pricing-calculator.png)), da
**USD 40,39/mes (USD 484,68/año)**: EC2 + EBS USD 32,77, CloudWatch USD 7,62 y SNS USD 0. La diferencia
de USD 3,16 se explica entera por dos líneas:

| Línea | Este informe | Calculadora | Diferencia | Motivo |
|---|---|---|---|---|
| Dashboard de CloudWatch | 3,00 | 0,00 | 3,00 | La calculadora aplica la capa gratuita (3 dashboards al mes). Aquí no se descuenta, porque la cuenta de producción de Andys Motors puede tener ya otros dashboards que la consuman |
| Almacenamiento de logs | 0,19 | 0,03 | 0,16 | La calculadora supone que CloudWatch guarda los logs comprimidos (15 % de lo ingerido). Aquí se calculó sin compresión |
| Resto (EC2, EBS, ingesta, métricas, alarmas, Logs Insights, SNS) | 40,36 | 40,36 | 0,00 | Coinciden línea a línea |

Se mantiene **USD 43,55** como cifra del informe: queda un 7,8 % por encima de la calculadora oficial,
igual que la base de volumen queda por encima de lo medido. Todos los supuestos se equivocan hacia el
lado caro, así que el ROI calculado más abajo es un piso, no un techo.

**Sensibilidad del costo:**

| Si el supuesto falla… | Costo mensual | Costo anual / pérdida de un incidente |
|---|---|---|
| Caso base (tabla anterior) | USD 43,55 | 0,32 % |
| Producción genera **10 veces** más logs que el laboratorio | USD 83,00 | 0,61 % |
| Se usa la telemetría optimizada de la EP4 (escenario B, USD 200,75/mes) | USD 200,75 | 1,48 % |

La EC2 de monitoreo es el 70 % del costo. Es un costo fijo, no crece con el tráfico. Lo que sí crece
con el tráfico (la ingesta de logs) queda vigilado por la alarma `AndysMotors-FinOps-IngestaLogs`
(sección 4.5).

**Pérdida evitable por incidente.** La exposición a cada falla con la solución se arma con tiempos
medidos o tomados del post-mortem, no inventados:

| Tramo | Fallas internas (Agenda, BD, CRM) | Fallas del proveedor (pagos) | Fuente |
|---|---|---|---|
| Detección | ≤ 5 min | ≤ 5 min | Medido en la simulación (sección 4.8): la más lenta fue la de rechazos de pagos: 3 min 45 s en Prometheus y 2 min 44 s en CloudWatch |
| Reconocimiento | 15 min | 15 min | MTTA del post-mortem (13:20 → 13:35) |
| Mitigación | 15 min | 30 min | Post-mortem: cancelar el reporte de Marketing tomó 15 min desde la declaración (13:35 → 13:50); el proveedor redistribuyó su carga en 30 min (13:35 → 14:05) |
| **Exposición total** | **35 min** | **50 min** | |

La pérdida de cada concepto se escala con la duración de su falla:

| Concepto | Pérdida real (post-mortem) | Duración real → con la solución | Pérdida con la solución |
|---|---|---|---|
| Agendamientos perdidos | CLP 76.083.840 | 278 min → 35 min | CLP 9.578.901 |
| Oportunidades sin recontacto | CLP 12.121.200 | 145 min → 35 min | CLP 2.925.807 |
| Reservas no pagadas | CLP 53.213.400 | 160 min → 50 min | CLP 16.629.188 |
| Costos operativos (sala de crisis, recontacto, compensaciones) | CLP 13.425.000 | proporcional a Agenda | CLP 1.690.198 |
| **Total** | **CLP 154.843.440** | | **CLP 30.824.093** |
| **Pérdida evitada por incidente** | | | **CLP 124.019.347 (80 %)** |

El 80 % no es un supuesto: es el resultado de aplicar esos tiempos a la línea de tiempo del
post-mortem.

**Relación costo-beneficio:**

| Indicador | Valor |
|---|---|
| Costo anual de la observabilidad | CLP 496.479 |
| Pérdida evitada en **un** incidente como el del 14-nov | CLP 124.019.347 |
| Retorno (pérdida evitada − costo) / costo | **≈ 249 veces** |
| Costo anual como % de la pérdida de un incidente | **0,32 %** |
| Equivalencia | Un año de observabilidad cuesta menos que **2 visitas agendadas perdidas** (2 × CLP 279.720) |
| Escenario pesimista: la solución solo reduce cada falla a la mitad de su duración real | Pérdida evitada CLP 77.421.720: sigue siendo ~155 veces el costo anual |

Limitaciones del modelo: supone que la pérdida se reparte de forma uniforme durante cada falla (el
tráfico real fue mayor después del correo de las 10:30, así que la pérdida evitada podría ser aún
mayor) y no cuantifica el daño reputacional (38 reseñas de una estrella).

### 4.8 Evidencias dinámicas y tiempos de detección

La simulación oficial se ejecutó con la velocidad por defecto (×6) y la bitácora quedó en
[`evidencias/bitacora/`](evidencias/bitacora/) (inicio en la captura
[`18-simulacion-inicio.png`](evidencias/capturas/18-simulacion-inicio.png)). El script
[`scripts/tiempos_deteccion.py`](scripts/tiempos_deteccion.py) cruzó la bitácora con el historial de
alertas de Prometheus y con la hora de las alarmas de CloudWatch:

Resultado ([`evidencias/bitacora/tiempos_deteccion.md`](evidencias/bitacora/tiempos_deteccion.md),
captura de la ejecución en [`18b-tiempos-deteccion.png`](evidencias/capturas/18b-tiempos-deteccion.png)):

| Falla (hora en el incidente) | Encendida (hora real) | Señal visible en dashboard | Alerta Prometheus | Alarma CloudWatch + SNS | Post-mortem (13:20) |
|---|---|---|---|---|---|
| `agenda_silenciosa` (10:12) | 21:33:59 | 0 min 45 s | 1 min 45 s (`AgendaNoPersisteAgendamientos`) | 1 min 32 s | 3 h 08 min |
| `db_lenta` (11:05) | 21:42:49 | 0 min 55 s | 1 min 55 s (`BaseDeDatosDegradada`) | 1 min 37 s | 2 h 15 min |
| `gateway_lento` (11:40) | 21:48:39 | 0 min 50 s | 1 min 50 s (`ProveedorPagosLento`) | — (¹) | 1 h 40 min |
| `crm_huerfano` (12:10) | 21:53:39 | 0 min 35 s | 1 min 35 s (`CRMOportunidadesSinCliente`) | 0 min 45 s | 1 h 10 min |
| `gateway_rechazos` (12:30) | 21:56:59 | 1 min 45 s | 3 min 45 s (`PagosRechazosAnomalos`) | 2 min 44 s | 0 h 50 min |

(¹) La alarma `PeticionesLentas` ya estaba en `ALARM` por `db_lenta`, así que no cambió de estado; el
proveedor lento lo detectó Prometheus con `ProveedorPagosLento`.

**Lectura:** todas las fallas se detectaron en menos de 4 minutos reales. La peor, rechazos de pagos,
llegó a soporte en 2 min 44 s por CloudWatch: es la única alarma con ventana de 5 minutos, porque un
porcentaje calculado sobre pocos pagos sería engañoso. Llevado al reloj del incidente (×6), eso son
~16 minutos frente a los 50 del post-mortem. La agenda silenciosa, la falla más cara, llegó por correo
en 1 min 32 s reales (~9 min del incidente) frente a 3 h 08 min. CloudWatch fue más rápido que
Prometheus en las cuatro fallas donde cambió de estado, porque evalúa cada minuto sin `for:`; Prometheus, a cambio,
muestra la señal en el dashboard antes (35 a 55 s) y explica la causa (`BaseDeDatosDegradada` cuenta
cuántas plataformas comparten la lentitud).

Los tiempos de la solución son en tiempo **real**: dependen del intervalo de recolección (15 s), de la
ventana de las reglas (5 min) y del `for` de cada alerta, no del reloj acelerado del simulador. Incluso
multiplicados por 6 (leídos en el reloj del incidente) quedan muy por debajo del post-mortem.

Evidencias dinámicas (GIF de cada dashboard antes, durante y después de las fallas): ver sección 4.6 y
la carpeta [`evidencias/gif/`](evidencias/gif/).

## 5. Conclusiones

1. **El incidente no fue un problema de herramientas, sino de qué se miraba.** Las señales existían
   (métricas de negocio en `/metrics`, logs con cada agendamiento descartado), pero nadie las
   recolectaba. La solución no inventa datos: **recolecta, agrega y alerta** sobre lo que las
   aplicaciones ya decían.
2. **La observabilidad debe diseñarse desde el resultado del negocio.** Las dos fallas que más
   costaron (`agenda_silenciosa` y `crm_huerfano`) son invisibles para cualquier métrica técnica: 201,
   rápido, sin errores y con la CPU baja. Solo un SLI de negocio (confirmados / solicitados) las ve, y
   en la simulación lo hizo en minutos en vez de 3 horas.
3. **PromQL permite aislar causas, no solo ver síntomas.** Comparar la latencia de cuatro plataformas a
   la vez apunta a la base de datos; medir la latencia del proveedor desde quien lo llama separa
   "estamos lentos" de "nuestro proveedor está lento". Es lo que habría evitado tratar los pagos como
   un ticket P3 durante una hora.
4. **Dos caminos independientes de detección dan resiliencia.** Prometheus/Grafana da detalle y
   correlación en tiempo real; CloudWatch + SNS da centralización de logs y una notificación que no
   depende de la instancia. La métrica personalizada es trazable desde la línea de log hasta el correo
   de soporte.
5. **Traducir la falla a pesos cambia la conversación.** El dashboard de Costos y Pérdidas responde la
   pregunta que nadie pudo contestar el 14-nov ("¿cuánto estamos perdiendo por minuto?"), y con eso la
   prioridad del incidente se decide con datos y no con intuición.
6. **La inversión se justifica con holgura.** Un año de observabilidad (≈ CLP 496 mil) cuesta el
   0,32 % de la pérdida directa de un solo incidente, menos que 2 visitas agendadas perdidas. El
   etiquetado permite demostrar ese costo recurso por recurso.
7. **La observabilidad también revela problemas que nadie buscaba.** La línea base mostró que Pagos
   opera bajo su SLO de disponibilidad por los errores propios del proveedor, algo que el post-mortem no
   menciona. Siguiente paso recomendado: reintentos ante errores del proveedor y, junto con AC-8 a
   AC-10, revisar los SLO cada trimestre con los datos que ahora sí existen.

## 6. Estructura del repositorio y reproducción

```
.
├── README.md                          Este informe
├── observabilidad/
│   ├── docker-compose.yml             Prometheus + node_exporter + Grafana (comentado)
│   ├── .env.example                   Contraseña de Grafana (el .env real no se sube)
│   ├── prometheus/
│   │   ├── prometheus.yml             Targets y configuración (comentado)
│   │   └── reglas/
│   │       ├── andys-registro.yml     Reglas de registro: SLI y pérdidas en CLP
│   │       └── andys-alertas.yml      Reglas de alerta con sus umbrales
│   └── grafana/
│       ├── provisioning/              Fuente de datos y carga automática de dashboards
│       └── dashboards/                01-infraestructura · 02-negocio · 03-costos-perdidas (JSON)
├── cloudwatch/
│   ├── amazon-cloudwatch-agent.json   Configuración del agente
│   ├── dashboard-unificado.json       Código fuente del dashboard de CloudWatch
│   ├── export/                        Alarmas, filtros y suscripción SNS exportados de la cuenta
│   └── README.md                      Agente, filtros métricos, alarmas, SNS y Logs Insights
├── promql/consultas.md                Consultas PromQL explicadas
├── finops/
│   ├── etiquetas.md                   Taxonomía de etiquetas
│   ├── etiquetar-recursos.sh          Etiquetado y verificación por CloudShell
│   └── prompt-pricing-calculator.md   Prompt usado para la estimación en AWS Pricing Calculator
├── scripts/tiempos_deteccion.py       Cruza la bitácora con las alertas
└── evidencias/                        Capturas, GIF, bitácora y tiempos de detección
```

Reproducción resumida (sobre el entorno del caso levantado con el Manual 1 del docente):

```bash
git clone https://github.com/Santixie/ADY1103-Examen-AndysMotors.git
cd ADY1103-Examen-AndysMotors/observabilidad
cp .env.example .env && nano .env          # contraseña de Grafana
docker compose up -d                       # Prometheus :9090 · Grafana :3000
```

Luego: CloudWatch Agent con `cloudwatch/amazon-cloudwatch-agent.json`, filtros métricos, tópico SNS
confirmado, alarmas y dashboard según [`cloudwatch/README.md`](cloudwatch/README.md), y simulación con
`python3 scripts/simular_incidente.py` del repositorio del docente.

## 7. Referencias

- Sánchez, A. (2026). *ADY1103-Activities: caso Andys Motors, post-mortem INC-2026-1114, script de
  simulación y entorno de demostración*. GitHub. https://github.com/asanchezo-duoc/ADY1103-Activities/tree/main/Casos/AndysMotors
- Amazon Web Services. (2026). *Amazon CloudWatch pricing*. https://aws.amazon.com/cloudwatch/pricing/
- Amazon Web Services. (2026). *Amazon EC2 On-Demand pricing*. https://aws.amazon.com/ec2/pricing/on-demand/
- Amazon Web Services. (2026). *Creating metrics from log events using filters*. Amazon CloudWatch Logs User Guide.
- Amazon Web Services. (2026). *CloudWatch agent configuration file*. Amazon CloudWatch User Guide.
- Prometheus Authors. (2026). *Recording rules* y *Alerting rules*. https://prometheus.io/docs/
- Grafana Labs. (2026). *Provision Grafana*. https://grafana.com/docs/grafana/latest/administration/provisioning/
- Beyer, B., Jones, C., Petoff, J. y Murphy, N. (2016). *Site Reliability Engineering*. O'Reilly (cap. 4 y 6: SLO y alertas sobre consumo del presupuesto de error).
