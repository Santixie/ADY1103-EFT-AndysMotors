# Consultas PromQL para aislar fallas de infraestructura

Estas consultas están en el dashboard de **Infraestructura** y se pueden ejecutar en
`http://<IP>:9090/graph`. Las cuatro primeras son las consultas de aislamiento de fallas que pide el
encargo; las demás completan el diagnóstico. Todas están **optimizadas**:

- **Agregan antes de calcular**: `sum by (servicio, le)` reduce cientos de series de buckets a unas
  pocas antes de `histogram_quantile`, que es la operación cara.
- **Filtran en el selector**, no después: `{route!="/health"}` descarta los *health checks* al leer
  la serie, en vez de traerlos y restarlos.
- **Reutilizan reglas de registro** (`andys:*`) para lo que se consulta en cada refresco del
  dashboard y en cada evaluación de alertas: se calcula una vez cada 15 s y se lee muchas veces.
- **Usan `$__rate_interval`** en Grafana: el intervalo mínimo seguro para `rate()` según el
  `scrape_interval` (15 s), sin elegirlo a mano.

---

## Consulta 1. Latencia p95 por plataforma

```promql
histogram_quantile(0.95,
  sum by (servicio, le) (
    rate(http_request_duration_seconds_bucket{route!="/health"}[5m])
  )
)
```

Guardada como regla de registro `andys:latencia_p95:segundos5m`.

| | |
|---|---|
| **Qué responde** | ¿Qué plataforma está lenta para sus clientes, y cuánto? |
| **Cómo aísla la falla** | Con `db_lenta`, **stock, crm y pagos suben a la vez** (agenda también, salvo cuando `agenda_silenciosa` le impide escribir en la BD). Web sube porque espera a stock: la consulta 2 lo confirma como latencia heredada. Varias plataformas distintas degradadas al mismo tiempo apuntan a su único recurso común: la base de datos. Con `gateway_lento`, **solo pagos** sube. |
| **Umbrales** | 2 s = SLO (amarillo) · 3 s = SLA (rojo) · 1 s = alerta temprana `LatenciaDegradada` |

## Consulta 2. Latencia p95 de las llamadas a dependencias, por destino

```promql
histogram_quantile(0.95,
  sum by (destino, le) (
    rate(dependencia_request_duration_seconds_bucket[5m])
  )
)
```

| | |
|---|---|
| **Qué responde** | ¿La lentitud es propia o heredada de quien se llama? |
| **Cómo aísla la falla** | Mide desde el que llama. Si `gateway-externo` sube de ~0,4 s a 6-8 s mientras la CPU de la instancia no cambia, la causa es el **proveedor externo**, no Andys Motors. Es la "medición propia del proveedor" que el post-mortem echó de menos. Sobre esta serie (solo `destino="gateway-externo"`) está la regla `andys:proveedor_pagos_latencia_p95:segundos5m` y la alerta `ProveedorPagosLento`. |

## Consulta 3. Tasa de errores 5xx por plataforma

```promql
100 *
  sum by (servicio) (rate(http_requests_total{route!="/health", status_code=~"5.."}[5m]))
/
  sum by (servicio) (rate(http_requests_total{route!="/health"}[5m]))
```

En el dashboard se lee de las reglas `andys:http_errores_5xx:rate5m` y `andys:http_peticiones:rate5m`.

| | |
|---|---|
| **Qué responde** | ¿Qué plataforma está fallando a sus clientes con errores de servidor? |
| **Cómo aísla la falla** | Separa los errores **propios** (5xx) de los rechazos de negocio (402 en pagos, que no son una caída). Un 5xx en web junto a timeouts hacia una dependencia identifica cuál de las plataformas de atrás cayó. Es la base del SLI de disponibilidad (≥ 99,5 %). |

## Consulta 4. Correlación de causa común: plataformas con base de datos degradadas

```promql
count(
  andys:latencia_p95:segundos5m{servicio=~"stock|agenda|crm|pagos"} > 0.5
) or vector(0)
```

| | |
|---|---|
| **Qué responde** | ¿Cuántas de las cuatro plataformas que usan la base de datos están lentas **al mismo tiempo**? |
| **Cómo aísla la falla** | Un 1 apunta a una aplicación; un **3 o 4 apunta a la base de datos** (alerta `BaseDeDatosDegradada`). Es la pregunta que, el 14-nov, habría llevado a buscar el reporte de Marketing a las 11:06 y no a las 13:50. `or vector(0)` devuelve 0 (y no "sin datos") cuando todo está sano. |

## Consulta 5. CPU de la instancia frente a la latencia

```promql
100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])))
```

Se muestra junto a la consulta 1 para demostrar el hallazgo central del post-mortem: durante
`db_lenta` y `gateway_lento` **la latencia sube y la CPU no**. Una alarma de CPU > 80 % nunca
habría visto este incidente.

## Consulta 6. Proporción de pagos rechazados (HTTP 402)

```promql
100 *
  sum(rate(http_requests_total{servicio="pagos", route="/api/pagos", status_code="402"}[5m]))
/
  sum(rate(http_requests_total{servicio="pagos", route="/api/pagos"}[5m]))
```

Normal ≈ 4 %. Con `gateway_rechazos` sube a ~45 %. Visto solo como código HTTP no es una caída, pero
cada rechazo es una reserva en riesgo.

## Consulta 7. Plataformas que no responden

```promql
up{job="andys-plataformas"} == 0
```

Detecta la caída del proceso o del contenedor. Alerta `PlataformaSinRespuesta`.

---

## Consultas de negocio (dashboard de Negocio)

```promql
# Éxito de agenda: confirmados en BD / solicitados (regla andys:agenda_exito:ratio5m)
sum(increase(agendamientos_confirmados_total[5m])) / sum(increase(agendamientos_solicitados_total[5m]))

# Vinculación del CRM (regla andys:crm_vinculacion:ratio5m)
sum(increase(oportunidades_vinculadas_total[5m])) / sum(increase(oportunidades_creadas_total[5m]))

# Pagos por resultado, por minuto
sum by (resultado) (rate(pagos_total[5m])) * 60
```

## Consultas de pérdidas (dashboard de Costos y Pérdidas)

```promql
# Ritmo de pérdida en CLP por minuto, por causa (regla andys:perdida_clp:por_minuto)
clamp_min(sum(rate(agendamientos_solicitados_total[5m])) - sum(rate(agendamientos_confirmados_total[5m])), 0) * 60 * 279720
clamp_min(sum(rate(oportunidades_creadas_total[5m]))    - sum(rate(oportunidades_vinculadas_total[5m])), 0)  * 60 * 186480
clamp_min(sum(rate(pagos_total{resultado=~"rechazado|error"}[5m])) - 0.04 * sum(rate(pagos_total[5m])), 0)   * 60 * 0.22 * 1132200

# Pérdida acumulada total, en millones de CLP
sum(andys:perdida_acumulada_clp:total) / 1e6
```

`clamp_min(..., 0)` evita pérdidas negativas por el ruido estadístico de las ventanas.
