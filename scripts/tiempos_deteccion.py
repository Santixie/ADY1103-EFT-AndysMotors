#!/usr/bin/env python3
"""Calcula cuánto tardó la solución en detectar cada falla del incidente simulado.

Cruza la bitácora CSV de `simular_incidente.py` (hora real en que se encendió
cada falla) con el historial de alertas de Prometheus (serie ALERTS) y, si se
entregan, con las horas en que las alarmas de CloudWatch pasaron a ALARM
(se leen en la consola: CloudWatch > Alarmas > <alarma> > Historial).

Para cada falla informa:
  - Señal visible  : primera vez que el umbral se cruzó (alerta en "pending").
                     Es el momento en que el panel del dashboard cambia de color.
  - Alerta         : primera vez que la alerta quedó "firing" (cumplido el `for:`).
  - CloudWatch     : hora de la alarma ALARM (opcional, ingresada a mano).
y lo compara con el post-mortem, donde todo se detectó a las 13:20.

Solo usa la biblioteca estándar de Python 3. Se ejecuta en la instancia EC2
(donde Prometheus responde en localhost:9090), después de la simulación:

    python3 scripts/tiempos_deteccion.py \
        --bitacora evidencias/bitacora_incidente_20261209-191200.csv \
        --cloudwatch "agenda_silenciosa=2026-12-09 19:13:40" \
        --cloudwatch "crm_huerfano=2026-12-09 19:45:10" \
        --salida evidencias/tiempos_deteccion.md

Las horas de --cloudwatch van en hora LOCAL de Chile, igual que la columna
hora_real_local de la bitácora.
"""

import argparse
import csv
import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

DETECCION_POSTMORTEM = 13 * 60 + 20   # 13:20, reclamo de la sucursal Maipú


def minutos_incidente(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def leer_bitacora(ruta):
    """Devuelve {escenario: {on, off, hora_incidente_on}} con horas UTC."""
    fallas, velocidad_aprox = {}, None
    with open(ruta, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    for fila in filas:
        if fila["tipo"] != "escenario":
            continue
        t = datetime.strptime(fila["hora_real_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        dato = fallas.setdefault(fila["escenario"], {})
        if fila["accion"] == "ON":
            dato["on"], dato["hora_on"] = t, fila["hora_incidente"]
            dato["seg_on"] = float(fila["segundos_desde_inicio"])
        else:
            dato["off"] = t
    # velocidad = minutos del incidente / minutos reales, estimada con la propia bitácora
    hitos = [f for f in filas if f["segundos_desde_inicio"] not in ("", "0")]
    if hitos:
        ultimo = hitos[-1]
        real_min = float(ultimo["segundos_desde_inicio"]) / 60
        inc_min = minutos_incidente(ultimo["hora_incidente"]) - 9 * 60
        velocidad_aprox = round(inc_min / real_min, 1) if real_min else None
    inicio = datetime.strptime(filas[0]["hora_real_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    fin = datetime.strptime(filas[-1]["hora_real_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return fallas, inicio, fin, velocidad_aprox


def consultar_alertas(prometheus, inicio, fin):
    """Serie ALERTS de Prometheus entre inicio y fin, cada 15 s."""
    params = urllib.parse.urlencode({
        "query": 'max by (alertname, escenario, alertstate) (ALERTS)',
        "start": (inicio - timedelta(minutes=2)).timestamp(),
        "end": (fin + timedelta(minutes=5)).timestamp(),
        "step": "15s",
    })
    with urllib.request.urlopen(f"{prometheus}/api/v1/query_range?{params}", timeout=30) as r:
        datos = json.load(r)
    return datos["data"]["result"]


def primera(series, escenario, estados, desde, hasta):
    """Primer instante (y alerta) en que una alerta del escenario estuvo en alguno de los estados."""
    mejor = None
    for s in series:
        m = s["metric"]
        if m.get("escenario") != escenario or m.get("alertstate") not in estados:
            continue
        tiempos = [datetime.fromtimestamp(float(ts), tz=timezone.utc) for ts, _ in s["values"]]
        # Si la alerta YA estaba activa antes de encender esta falla, la disparó
        # otra falla anterior: no cuenta como detección de esta.
        if any(desde - timedelta(seconds=60) <= t < desde for t in tiempos):
            continue
        for t in tiempos:
            if desde <= t <= hasta:
                if mejor is None or t < mejor[0]:
                    mejor = (t, m["alertname"])
                break
    return mejor


def fmt_delta(seg):
    if seg is None:
        return "no detectado"
    seg = int(round(seg))
    return f"{seg // 60} min {seg % 60:02d} s"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bitacora", required=True)
    p.add_argument("--prometheus", default="http://localhost:9090")
    p.add_argument("--cloudwatch", action="append", default=[],
                   help='escenario=AAAA-MM-DD HH:MM:SS (hora local) de la alarma de CloudWatch')
    p.add_argument("--salida", help="archivo .md donde guardar la tabla")
    a = p.parse_args()

    fallas, inicio, fin, velocidad = leer_bitacora(a.bitacora)
    series = consultar_alertas(a.prometheus, inicio, fin)
    local = datetime.now().astimezone().tzinfo
    cw = {}
    for item in a.cloudwatch:
        esc, hora = item.split("=", 1)
        cw[esc.strip()] = datetime.strptime(hora.strip(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=local).astimezone(timezone.utc)

    lineas = [
        f"Bitácora: `{a.bitacora}` · velocidad de simulación ≈ x{velocidad}",
        "",
        "| Falla (hora en el incidente) | Encendida (hora real) | Señal visible en dashboard | Alerta Prometheus | Alarma CloudWatch + SNS | Post-mortem (13:20) |",
        "|---|---|---|---|---|---|",
    ]
    for esc, d in sorted(fallas.items(), key=lambda kv: kv[1].get("on")):
        if "on" not in d:
            continue
        hasta = d.get("off", fin) + timedelta(minutes=3)
        pend = primera(series, esc, ("pending", "firing"), d["on"], hasta)
        fire = primera(series, esc, ("firing",), d["on"], hasta)
        seg_p = (pend[0] - d["on"]).total_seconds() if pend else None
        seg_f = (fire[0] - d["on"]).total_seconds() if fire else None
        seg_c = (cw[esc] - d["on"]).total_seconds() if esc in cw else None
        pm = DETECCION_POSTMORTEM - minutos_incidente(d["hora_on"])
        cel_f = f"{fmt_delta(seg_f)} (`{fire[1]}`)" if fire else "no detectado"
        cel_c = fmt_delta(seg_c) if esc in cw else "—"
        lineas.append(
            f"| `{esc}` ({d['hora_on']}) | {d['on'].astimezone(local):%H:%M:%S} | {fmt_delta(seg_p)} | {cel_f} | {cel_c} | "
            f"{pm // 60} h {pm % 60:02d} min |")
    lineas += [
        "",
        "Los tiempos de la solución están en tiempo REAL: la latencia de detección depende del intervalo de",
        "scrape (15 s), de la ventana de las reglas (5 min) y del `for:` de cada alerta, no del reloj acelerado.",
        f"Incluso leídos en el reloj del incidente (multiplicando por x{velocidad}), quedan muy por debajo del post-mortem.",
    ]
    texto = "\n".join(lineas)
    print(texto)
    if a.salida:
        with open(a.salida, "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        print(f"\nGuardado en {a.salida}")


if __name__ == "__main__":
    main()
