{{- define "finops-sentinel.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "finops-sentinel.fullname" -}}
{{- printf "%s-%s" .Release.Name (include "finops-sentinel.name" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "finops-sentinel.labels" -}}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
app.kubernetes.io/name: {{ include "finops-sentinel.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}

{{- define "finops-sentinel.selectorLabels" -}}
app.kubernetes.io/name: {{ include "finops-sentinel.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
