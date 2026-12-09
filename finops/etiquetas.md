# Taxonomía de etiquetas (AC-6)

La taxonomía parte de la diseñada en la **Evaluación Parcial 4** (cinco claves obligatorias) y se
**mejora con una sexta clave, `AccionCorrectiva`**, que une cada recurso con la acción del
post-mortem que justifica su existencia. Así, en Cost Explorer se puede responder no solo
"¿cuánto cuesta la observabilidad?", sino "¿cuánto cuesta cada acción correctiva del
INC-2026-1114?".

## Claves y valores permitidos

| Clave | Para qué sirve | Valores permitidos (cerrados) |
|---|---|---|
| `Entorno` | Separar laboratorio, pruebas y producción | `Laboratorio`, `Pruebas`, `Produccion` |
| `Responsable` | Equipo (no persona) que responde por el recurso | `EquipoSRE`, `EquipoDesarrollo`, `EquipoFinanzas` |
| `CentroDeCostos` | A qué presupuesto contable se carga el gasto | `CC-TI-OBS` (observabilidad), `CC-TI-PLAT` (plataformas) |
| `Proyecto` | Iniciativa que financia el recurso | `AndysMotorsObservabilidad`, `AndysMotorsPlataforma` |
| `Plataforma` | Plataforma de negocio que usa el recurso | `Transversal`, `Agenda`, `CRM`, `Pagos`, `Web`, `Stock` |
| `AccionCorrectiva` | **Nueva.** Acción del post-mortem que implementa | `AC-1` a `AC-7`, o varias separadas por `/` |

Reglas de nomenclatura (mismas de la EP4):

- Claves en *PascalCase* y valores sin tildes ni espacios, para que funcionen igual en la consola,
  la CLI y los filtros de Cost Explorer.
- Centros de costo con el formato `CC-ÁREA-SUBÁREA` en mayúsculas, igual que en contabilidad.
- Un recurso que sirve a varias plataformas se marca `Plataforma=Transversal`.
- En AWS Organizations, una *Tag Policy* restringe los valores a esta lista y una SCP impide crear
  recursos sin `CentroDeCostos` (propuestas en la EP4). En el Learner Lab no se pueden aplicar.

## Etiquetas aplicadas en el laboratorio

| Recurso | Nombre | Responsable | CentroDeCostos | Proyecto | Plataforma | AccionCorrectiva |
|---|---|---|---|---|---|---|
| Instancia EC2 | `andys-motors-eft` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Transversal | AC-1/AC-2/AC-3 |
| Volumen EBS de la instancia | (raíz de `andys-motors-eft`) | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Transversal | AC-1/AC-2/AC-3 |
| Grupo de seguridad | `andys-motors-eft-sg` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Transversal | AC-1 |
| Log group | `/andysmotors/plataformas` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Transversal | AC-4 |
| Tópico SNS | `andys-alertas-soporte` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Transversal | AC-5 |
| Alarma | `AndysMotors-Agenda-AgendamientosDescartados` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Agenda | AC-5 |
| Alarma | `AndysMotors-CRM-OportunidadesSinCliente` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | CRM | AC-5 |
| Alarma | `AndysMotors-Pagos-RechazosAnomalos` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Pagos | AC-5 |
| Alarma | `AndysMotors-Plataforma-PeticionesLentas` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Transversal | AC-5 |
| Alarma | `AndysMotors-FinOps-IngestaLogs` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Transversal | AC-7 |
| Dashboard CloudWatch | `AndysMotors-INC-2026-1114-Unificado` | EquipoSRE | CC-TI-OBS | AndysMotorsObservabilidad | Transversal | AC-4 |

Todos llevan además `Entorno=Laboratorio`.

**Decisión sobre la instancia.** En el laboratorio, una sola EC2 aloja las plataformas del caso y el
stack de observabilidad (README, sección 4.1). Como la instancia existe para este ejercicio de
observabilidad, su costo se carga a `CC-TI-OBS`. En producción, la arquitectura propuesta separa el
monitoreo en su propia instancia, y cada una se etiqueta con su centro de costos real
(`CC-TI-PLAT` para las plataformas, `CC-TI-OBS` para el monitoreo). La proyección financiera usa
esa arquitectura de producción.

## Cómo se aplicaron

| Recurso | Dónde |
|---|---|
| EC2, volumen EBS, grupo de seguridad | Consola EC2 > recurso > pestaña **Etiquetas** > Administrar etiquetas |
| Log group | Consola CloudWatch > Grupos de registros > `/andysmotors/plataformas` > pestaña **Etiquetas** |
| Tópico SNS | Consola SNS > Temas > `andys-alertas-soporte` > **Editar** > Etiquetas |
| Alarmas y dashboard | CloudShell con [`etiquetar-recursos.sh`](./etiquetar-recursos.sh): la consola no ofrece edición de etiquetas para estos recursos y Tag Editor está bloqueado por una SCP del Learner Lab (hallazgo de la EP4) |

La verificación final también la hace el script: lista cada recurso con sus etiquetas.
