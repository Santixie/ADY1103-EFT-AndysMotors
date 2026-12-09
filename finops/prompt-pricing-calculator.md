# Prompt usado para crear la estimación en AWS Pricing Calculator

Prompt redactado con Claude y entregado textual a un agente de IA de navegador, que llenó la
calculadora pública (sin iniciar sesión). Resultado: estimación
[AndysMotors EFT - Observabilidad INC-2026-1114](https://calculator.aws/#/estimate?id=4a029fc952243a94de2aeb7556ba0a5f5fc0cc1e),
USD 40,39/mes. La conciliación con la cifra del informe (USD 43,55) está en el README, sección 4.7.

```
Necesito que armes una estimación en AWS Pricing Calculator (https://calculator.aws/) y me entregues el enlace público. No inicies sesión en ninguna cuenta, no ingreses datos personales y no compres nada: la calculadora es pública y gratuita.

Contexto: es la proyección de costo mensual de una solución de observabilidad (Prometheus + Grafana en EC2 y CloudWatch) para un informe académico. El total esperado es cercano a USD 43,55/mes. Ingresa exactamente estos valores; no agregues servicios ni opciones extra.

1. Crea una nueva estimación ("Create estimate").

2. Agrega "Amazon EC2":
   - Descripción: Prometheus + Grafana dedicada
   - Región: US East (N. Virginia) / us-east-1
   - Tenancy: Shared. Sistema operativo: Linux
   - Workload: Constant usage, 1 instancia
   - Tipo de instancia: t3.medium
   - Pricing strategy: On-Demand, uso 100 % (730 h/mes)
   - Amazon EBS: gp3, 30 GB, IOPS 3000 y throughput 125 MB/s (valores por defecto incluidos)
   - Sin monitoreo detallado, sin snapshots, sin transferencia de datos
   - Resultado esperado: ~USD 32,77/mes (instancia ~30,37 + EBS ~2,40)

3. Agrega "Amazon CloudWatch":
   - Descripción: Logs, metricas, alarmas y dashboard
   - Región: US East (N. Virginia)
   - Metrics: 9 métricas personalizadas (custom metrics). APIs en 0.
   - Dashboards: 1
   - Alarms: 7 métricas de alarma de resolución estándar (standard resolution). Alta resolución y compuestas en 0.
   - Logs: Standard logs, datos ingeridos 6,45 GB/mes. Si pide almacenamiento o archivo, usar 6,45 GB.
   - Logs Insights: 193 GB escaneados/mes
   - Todo lo demás (Events, Contributor Insights, Vended logs, Synthetics, etc.) en 0
   - Resultado esperado: ~USD 10,78/mes

4. Agrega "Amazon Simple Notification Service (SNS)":
   - Descripción: Notificaciones por correo de las alarmas
   - Región: US East (N. Virginia)
   - Notificaciones por EMAIL: 50 al mes. Todo lo demás en 0
   - Resultado esperado: USD 0

5. Renombra la estimación como: AndysMotors EFT - Observabilidad INC-2026-1114

6. Usa "Share" > "Agree and continue" y copia el enlace público.

Entrégame:
a) El enlace público de la estimación.
b) El costo mensual de cada servicio y el total mensual y anual, tal como los muestra la calculadora.
c) Cualquier campo que no hayas encontrado o que tuviste que interpretar, y qué valor usaste.
d) Si el total difiere de USD 43,55 en más de USD 1, explica de qué línea sale la diferencia (por ejemplo, capa gratuita aplicada o almacenamiento de logs calculado distinto). No cambies los valores para forzar el total.
```
