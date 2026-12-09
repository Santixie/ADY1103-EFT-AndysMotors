Bitácora: `/home/ec2-user/evidencias/bitacora_incidente_20261208-212158.csv` · velocidad de simulación ≈ x6.0

| Falla (hora en el incidente) | Encendida (hora real) | Señal visible en dashboard | Alerta Prometheus | Alarma CloudWatch + SNS | Post-mortem (13:20) |
|---|---|---|---|---|---|
| `agenda_silenciosa` (10:12) | 21:33:59 | 0 min 45 s | 1 min 45 s (`AgendaNoPersisteAgendamientos`) | 1 min 32 s | 3 h 08 min |
| `db_lenta` (11:05) | 21:42:49 | 0 min 55 s | 1 min 55 s (`BaseDeDatosDegradada`) | 1 min 37 s | 2 h 15 min |
| `gateway_lento` (11:40) | 21:48:39 | 0 min 50 s | 1 min 50 s (`ProveedorPagosLento`) | — | 1 h 40 min |
| `crm_huerfano` (12:10) | 21:53:39 | 0 min 35 s | 1 min 35 s (`CRMOportunidadesSinCliente`) | 0 min 45 s | 1 h 10 min |
| `gateway_rechazos` (12:30) | 21:56:59 | 1 min 45 s | 3 min 45 s (`PagosRechazosAnomalos`) | 2 min 44 s | 0 h 50 min |

Los tiempos de la solución están en tiempo REAL: la latencia de detección depende del intervalo de
scrape (15 s), de la ventana de las reglas (5 min) y del `for:` de cada alerta, no del reloj acelerado.
Incluso leídos en el reloj del incidente (multiplicando por x6.0), quedan muy por debajo del post-mortem.

Generado con `scripts/tiempos_deteccion.py` en la EC2 el 2026-12-08 a las 23:58 (copia de `~/tiempos_deteccion.md`).
Horas de CloudWatch tomadas del historial de cada alarma: agenda 21:35:31, peticiones lentas 21:44:26,
CRM 21:54:24, pagos 21:59:43.
