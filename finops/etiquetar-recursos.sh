#!/usr/bin/env bash
# =============================================================================
# etiquetar-recursos.sh · Taxonomía FinOps (AC-6) para alarmas y dashboard
# =============================================================================
# Se ejecuta en AWS CloudShell (usa las credenciales de la sesión, sin claves en
# el código). Etiqueta los recursos que la consola no permite etiquetar
# (alarmas de CloudWatch y dashboard) y luego muestra las etiquetas de TODOS los
# recursos del caso para verificar.
#
#   bash etiquetar-recursos.sh
# =============================================================================
set -euo pipefail

REGION="${AWS_REGION:-us-east-1}"
CUENTA="$(aws sts get-caller-identity --query Account --output text)"
LOG_GROUP="/andysmotors/plataformas"
TOPICO="andys-alertas-soporte"
DASHBOARD="AndysMotors-INC-2026-1114-Unificado"

# Etiquetas comunes de la taxonomía (finops/etiquetas.md)
COMUNES=(Key=Entorno,Value=Laboratorio Key=Responsable,Value=EquipoSRE
         Key=CentroDeCostos,Value=CC-TI-OBS Key=Proyecto,Value=AndysMotorsObservabilidad)

etiquetar_alarma () {   # $1 = nombre de la alarma, $2 = Plataforma
  aws cloudwatch tag-resource --region "$REGION" \
    --resource-arn "arn:aws:cloudwatch:${REGION}:${CUENTA}:alarm:$1" \
    --tags "${COMUNES[@]}" Key=Plataforma,Value="$2" Key=AccionCorrectiva,Value=AC-5
  echo "  etiquetada alarma $1"
}

echo "== Etiquetando alarmas (AC-5)"
etiquetar_alarma AndysMotors-Agenda-AgendamientosDescartados Agenda
etiquetar_alarma AndysMotors-CRM-OportunidadesSinCliente     CRM
etiquetar_alarma AndysMotors-Pagos-RechazosAnomalos          Pagos
etiquetar_alarma AndysMotors-Plataforma-PeticionesLentas     Transversal

# La alarma de costo pertenece a la acción AC-7 (proyección y control del costo)
aws cloudwatch tag-resource --region "$REGION" \
  --resource-arn "arn:aws:cloudwatch:${REGION}:${CUENTA}:alarm:AndysMotors-FinOps-IngestaLogs" \
  --tags "${COMUNES[@]}" Key=Plataforma,Value=Transversal Key=AccionCorrectiva,Value=AC-7
echo "  etiquetada alarma AndysMotors-FinOps-IngestaLogs"

echo "== Etiquetando dashboard (AC-4)"
aws cloudwatch tag-resource --region "$REGION" \
  --resource-arn "arn:aws:cloudwatch::${CUENTA}:dashboard/${DASHBOARD}" \
  --tags "${COMUNES[@]}" Key=Plataforma,Value=Transversal Key=AccionCorrectiva,Value=AC-4

echo
echo "== Verificación: etiquetas de cada recurso"
for ALARMA in AndysMotors-Agenda-AgendamientosDescartados AndysMotors-CRM-OportunidadesSinCliente \
              AndysMotors-Pagos-RechazosAnomalos AndysMotors-Plataforma-PeticionesLentas \
              AndysMotors-FinOps-IngestaLogs; do
  echo "-- alarma $ALARMA"
  aws cloudwatch list-tags-for-resource --region "$REGION" \
    --resource-arn "arn:aws:cloudwatch:${REGION}:${CUENTA}:alarm:${ALARMA}" --output table
done
echo "-- dashboard $DASHBOARD"
aws cloudwatch list-tags-for-resource --region "$REGION" \
  --resource-arn "arn:aws:cloudwatch::${CUENTA}:dashboard/${DASHBOARD}" --output table
echo "-- log group $LOG_GROUP"
aws logs list-tags-for-resource --region "$REGION" \
  --resource-arn "arn:aws:logs:${REGION}:${CUENTA}:log-group:${LOG_GROUP}" --output table
echo "-- tópico SNS $TOPICO"
aws sns list-tags-for-resource --region "$REGION" \
  --resource-arn "arn:aws:sns:${REGION}:${CUENTA}:${TOPICO}" --output table
echo "-- instancias EC2 con Proyecto=AndysMotorsObservabilidad"
aws ec2 describe-instances --region "$REGION" \
  --filters Name=tag:Proyecto,Values=AndysMotorsObservabilidad Name=instance-state-name,Values=running \
  --query 'Reservations[].Instances[].{Id:InstanceId,Tags:Tags}' --output json
