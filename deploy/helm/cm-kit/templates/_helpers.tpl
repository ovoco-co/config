{{/* The image every job runs: the repository, and the tag, or else the chart's appVersion. */}}
{{- define "cm-kit.image" -}}
{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}
{{- end -}}

{{/* The labels every object of the chart carries. */}}
{{- define "cm-kit.labels" -}}
app.kubernetes.io/name: cm-kit
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}

{{/*
The pod every job runs: the cm-kit image as a non-root user assigned by OpenShift, on a read-only root, with the
workspace's settings files from their ConfigMap, the share for its output and the ATC
evidence, and the secrets as variables. It takes the root context as .root, and the
container's command or args as .command or .args.
*/}}
{{- define "cm-kit.pod" -}}
restartPolicy: Never
securityContext:
  runAsNonRoot: true
  seccompProfile:
    type: RuntimeDefault
containers:
  - name: cm
    image: {{ include "cm-kit.image" .root }}
    imagePullPolicy: {{ .root.Values.image.pullPolicy }}
    {{- with .command }}
    command: {{ toJson . }}
    {{- end }}
    {{- with .args }}
    args: {{ toJson . }}
    {{- end }}
    env:
      - name: CM_WORKSPACE
        value: /workspace
    envFrom:
      - secretRef:
          name: {{ .root.Values.secrets.name }}
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: [ALL]
    volumeMounts:
      - {name: workspace, mountPath: /workspace}
      - {name: tmp, mountPath: /tmp}
      - {name: settings, mountPath: /workspace/settings.toml, subPath: settings.toml}
      - {name: settings, mountPath: /workspace/cm-local.toml, subPath: cm-local.toml}
      - {name: share, mountPath: /workspace/output, subPath: output}
      - {name: share, mountPath: /share/atc-evidence, subPath: atc-evidence}
volumes:
  - {name: workspace, emptyDir: {}}
  - {name: tmp, emptyDir: {}}
  - name: settings
    configMap:
      name: {{ .root.Values.settings.configMap }}
  - name: share
    persistentVolumeClaim:
      claimName: {{ .root.Values.share.claim }}
{{- end -}}
