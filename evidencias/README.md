# Evidencias

| Carpeta | Contenido |
|---|---|
| `capturas/` | Capturas estáticas de la simulación oficial del 8 de diciembre de 2026 (21:21:59 a 22:23:39) |
| `gif/` | GIF de cada dashboard reaccionando al incidente simulado, con la hora real sobreimpresa |
| `bitacora/` | Bitácora CSV de `simular_incidente.py` y `tiempos_deteccion.md` |

| Archivo | Qué muestra | Sección del informe |
|---|---|---|
| `capturas/00a-ec2-resumen-lanzamiento.png` | Resumen de la EC2 `t3.medium` al lanzarla | 4.1 |
| `capturas/00b-security-group.png` | Reglas de entrada de `andys-motors-eft-sg` | 4.1 |
| `capturas/00c-contenedores-apps.png` | Las 8 piezas del caso en `healthy` | 4.1 |
| `capturas/00d-contenedores-observabilidad.png` | Prometheus, node_exporter y Grafana en su propio Compose | 4.1 |
| `capturas/01-prometheus-targets.png` | Status > Targets con los 9 targets en UP | 4.2 |
| `capturas/02-promql-latencia-p95.png` | Consulta 1 durante `db_lenta` | 4.2 |
| `capturas/03-promql-dependencias.png` | Consulta 2 durante `gateway_lento` | 4.2 |
| `capturas/04-promql-errores-5xx.png` | Consulta 3 | 4.2 |
| `capturas/05-promql-causa-comun.png` | Consulta 4 durante `db_lenta` (valor 3) | 4.2 |
| `capturas/06-cloudwatch-log-group.png` | Log group con retención de 1 mes y etiquetas | 4.4 |
| `capturas/07-cloudwatch-filtros-metricos.png` | Los filtros métricos con namespace, valor, valor por defecto y unidad | 4.4 |
| `capturas/08-cloudwatch-unificado.png` | Dashboard unificado de CloudWatch con el rango de la simulación | 4.6 |
| `capturas/08b-finops-ingesta-medida.png` | Widget FinOps: 16,03 MB ingeridos en la hora de mayor carga | 4.7 |
| `capturas/09a-alarma-finops-ingesta.png` a `09e-alarma-agenda.png` | Configuración de las 5 alarmas | 4.5 |
| `capturas/09f-alarma-notificacion-alarm-y-ok.png` | Notificación SNS en `ALARM` y en `OK` | 4.5 |
| `capturas/10-sns-suscripcion-confirmada.png` | Suscripción por correo confirmada | 4.5 |
| `capturas/10b-sns-etiquetas.png` | Etiquetas del tópico SNS | 4.7 |
| `capturas/11-cloudwatch-alarmas-en-alarm.png` | Dos alarmas en `ALARM` durante la simulación | 4.5 |
| `capturas/12-prometheus-alertas.png` | Prometheus > Alerts con alertas en FIRING (22:02) | 4.5 |
| `capturas/12b-prometheus-alertas-detalle.png` | Alerts a las 21:59, pagos en PENDING | 4.5 |
| `capturas/12c-prometheus-regla-agenda.png` | Detalle de la regla `AgendaNoPersisteAgendamientos` | 4.5 |
| `capturas/13-tags-ec2.png` | Etiquetas de la instancia | 4.7 |
| `capturas/13b-tags-volumen.png` | Etiquetas del volumen EBS de la instancia | 4.7 |
| `capturas/13c-tags-security-group.png` | Etiquetas del grupo de seguridad `andys-motors-eft-sg` | 4.7 |
| `capturas/14-tags-log-group.png` | Etiquetas del log group (CLI) | 4.7 |
| `capturas/15-tags-verificacion.png` | Salida de `finops/etiquetar-recursos.sh` (5 alarmas, dashboard, log group) | 4.7 |
| `capturas/16-pricing-calculator.png` | Estimación en AWS Pricing Calculator | 4.7 |
| `capturas/17-cloudshell-exportacion.png` | Comandos que generaron `cloudwatch/export/` | 4.5 |
| `capturas/18-simulacion-inicio.png` | Inicio de la simulación oficial (21:21:59) | 4.8 |
| `capturas/18b-tiempos-deteccion.png` | Ejecución de `tiempos_deteccion.py` en la EC2 | 4.8 |
| `capturas/19a-grafana-negocio-durante-incidente.png` | Negocio a las 21:43 (0 %, 441 visitas no registradas) | 4.6 |
| `capturas/19b-grafana-infraestructura-db-lenta.png` | Infraestructura a las 21:43 (3 BD degradadas) | 4.6 |
| `capturas/T1-log-origen.png` | Trazabilidad 1: línea "agendamiento descartado" en `agenda.log` de la EC2 | 4.5 |
| `capturas/T2-log-cloudwatch.png` | Trazabilidad 2: el mismo evento en el log group | 4.5 |
| `capturas/T3-filtro-coincidencias.png` | Trazabilidad 3: "Probar patrón" con 24 coincidencias de 50 | 4.5 |
| `capturas/T4-metrica-personalizada.png` | Trazabilidad 4: `AgendamientosDescartados` y `AgendamientosSolicitados` | 4.5 |
| `capturas/T5-alarma-alarm.png` | Trazabilidad 5: alarma en ALARM | 4.5 |
| `capturas/T6-alarma-historial.png` | Trazabilidad 6: historial, cambio a ALARM y acción SNS a las 00:35:31 UTC | 4.5 |
| `capturas/T6b-crm-historial-alarm-y-ok.png` | Historial de la alarma de CRM: ALARM 21:54:24 y OK 22:19:24, ambos con acción SNS | 4.5 |
| `capturas/T6c-pagos-historial-alarm-y-ok.png` | Historial de la alarma de pagos: ALARM 21:59:43 y OK 22:19:43 | 4.5 |
| `capturas/T7-correo-sns.png` | Trazabilidad 7: correo de SNS de las 21:35 | 4.5 |
| `capturas/T7b-correo-peticiones-lentas.png` | Correo de la alarma de peticiones lentas (21:44) | 4.5 |
| `gif/01-infraestructura.gif` | Infraestructura durante `db_lenta` (×3) | 4.6 |
| `gif/02-negocio.gif` | Negocio al encenderse `agenda_silenciosa` (×3) | 4.6 |
| `gif/03-costos-perdidas.gif` | Pérdida acumulada creciendo (×8) | 4.6 |
| `gif/05-trazabilidad-cloudwatch.gif` | Recorrido animado del log a la alarma y el correo | 4.5 |
