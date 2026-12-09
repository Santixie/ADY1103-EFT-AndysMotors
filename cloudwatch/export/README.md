# Definiciones exportadas desde la cuenta

Configuración real de las alarmas, los filtros métricos y la suscripción SNS, exportada desde CloudShell
después de crearlas por consola (ver `cloudwatch/README.md`, sección 4). Así la configuración queda
versionada completa en el repositorio y no solo descrita en el informe.

| Archivo | Comando |
|---|---|
| `alarmas.json` | `aws cloudwatch describe-alarms --alarm-name-prefix AndysMotors` |
| `filtros-metricos.json` | `aws logs describe-metric-filters --log-group-name /andysmotors/plataformas` |
| `sns-suscripciones.json` | `aws sns list-subscriptions-by-topic --topic-arn <ARN>` |
