{{/* The chart name is the service name; every resource is named after it. */}}
{{- define "service.name" -}}
{{- .Chart.Name -}}
{{- end -}}

{{- define "service.selectorLabels" -}}
app.kubernetes.io/name: {{ include "service.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{/* Labels required by the service contract, plus the Helm defaults. */}}
{{- define "service.labels" -}}
{{ include "service.selectorLabels" . }}
app.kubernetes.io/version: {{ include "service.imageTag" . | trunc 63 | quote }}
app.kubernetes.io/part-of: {{ .Values.system | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
backstage.io/kubernetes-id: {{ include "service.name" . }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
{{- end -}}

{{- define "service.imageTag" -}}
{{- .Values.image.tag | default .Chart.AppVersion -}}
{{- end -}}

{{- define "service.image" -}}
{{- printf "%s:%s" .Values.image.repository (include "service.imageTag" .) -}}
{{- end -}}

{{- define "service.containerSecurityContext" -}}
allowPrivilegeEscalation: false
readOnlyRootFilesystem: true
capabilities:
  drop: [ALL]
{{- end -}}

{{- define "service.databaseEnv" -}}
{{- if .Values.database.enabled -}}
- name: DATABASE_URL
  valueFrom:
    secretKeyRef:
      name: {{ include "service.name" . }}-db-app # created by CloudNativePG
      key: uri
{{- end }}
{{- end -}}

{{/* Canary weight as an integer between 1 and 100. */}}
{{- define "service.canaryWeight" -}}
{{- $weight := int .Values.rollout.canaryWeight -}}
{{- if or (lt $weight 1) (gt $weight 100) -}}
{{- fail "rollout.canaryWeight must be between 1 and 100" -}}
{{- end -}}
{{- $weight -}}
{{- end -}}
