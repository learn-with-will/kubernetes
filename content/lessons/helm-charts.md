---
slug: helm-charts
title: "Helm charts"
topic: packaging-and-delivery
kind: task
summary: "Package the café's API as a Helm chart: Chart.yaml, values.yaml and templates, helm template and helm lint, and when Kustomize is enough."
goal: "Write a small chart with templates and values, render and lint it, install it as a release, and decide between a chart and a Kustomize overlay for your own app."
requires: [helm, kustomize, labels-and-selectors]
api: ["helm create", "helm template", "helm lint"]
tags: [helm, charts, templates, packaging]
related: [helm, kustomize, gitops]
---
## Why you need it

> **Key idea:** a chart turns your manifests into a **reusable package** with settings.

Another café, a franchise partner, wants to run the same ordering API in its own cluster, with its own
database host and its own number of replicas. Sending them the `k8s/` folder means they edit YAML and you
can't ship updates cleanly. A **chart** packages the API with a short list of settings (values) they're
meant to change, and a version they can upgrade to.

This lesson writes that chart, runs it through Helm 4.3.1's own checks, and ends with when *not* to bother.

## The chart's files

> **Key idea:** **Chart.yaml** describes it, **values.yaml** configures it, **templates/** produce objects.

`helm create cafe-api` generates a full example chart; Helm 4.3.1's version even includes templates for an
HPA, an Ingress and an HTTPRoute. For learning, a smaller one is clearer:

```text
cafe-api/
├── Chart.yaml
├── values.yaml
└── templates/
    ├── deployment.yaml
    └── service.yaml
```

```yaml
# cafe-api/Chart.yaml
apiVersion: v2
name: cafe-api
description: The Corner Café's order API
type: application
version: 0.1.0
appVersion: "2.1"
```

`version` is the **chart's** version, raised whenever the chart changes; `appVersion` is the version of the
app inside, here the image tag `2.1`.

```yaml
# cafe-api/values.yaml
replicaCount: 3
image:
  repository: cafe-api
  tag: ""
database:
  host: cafe-db
  name: cafe
  passwordSecret: cafe-db-credentials
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    memory: 256Mi
```

These are the defaults, and the settings a user may override with `--set` or `-f`.

## Templates

> **Key idea:** templates are manifests with **`{{ }}`** placeholders.

```yaml
# cafe-api/templates/deployment.yaml (part 1 of 2)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}
  labels:
    app.kubernetes.io/name: {{ .Chart.Name }}
    app.kubernetes.io/instance: {{ .Release.Name }}
    app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
    app.kubernetes.io/managed-by: {{ .Release.Service }}
spec:
  replicas: {{ .Values.replicaCount }}
  selector:
    matchLabels:
      app.kubernetes.io/name: {{ .Chart.Name }}
      app.kubernetes.io/instance: {{ .Release.Name }}
  template:
    metadata:
      labels:
        app.kubernetes.io/name: {{ .Chart.Name }}
        app.kubernetes.io/instance: {{ .Release.Name }}
    spec:
      containers:
        - name: api
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
```

- **`.Values`** reads `values.yaml` (and overrides); **`.Chart`** reads `Chart.yaml`; **`.Release`** knows
  the release's name.
- **`| quote`** and **`| default`** are template functions: quote a value (lesson 5.1's trap), or fall back
  when the tag is empty.
- The labels are lesson 5.3's recommended ones, using the release name, so two releases in one namespace
  don't select each other's Pods.

```yaml
# cafe-api/templates/deployment.yaml (part 2 of 2)
          ports:
            - name: http
              containerPort: 3000
          env:
            - name: PGHOST
              value: {{ .Values.database.host | quote }}
            - name: PGDATABASE
              value: {{ .Values.database.name | quote }}
            - name: PGUSER
              value: postgres
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: {{ .Values.database.passwordSecret }}
                  key: password
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
```

`toYaml ... | nindent 12` copies the whole `resources` block from the values, indented to fit. The Service
template follows the same pattern, with the same selector labels.

## Try it

**Step 1. Render without installing.**

```bash
helm template cafe-api ./cafe-api -n cafe --set replicaCount=1
```

Helm 4.3.1 printed both objects, each headed by `# Source: cafe-api/templates/...`, with `replicas: 1`,
`image: "cafe-api:2.1"` (the tag fell back to `appVersion`) and `app.kubernetes.io/managed-by: Helm`.

**Step 2. Lint it.** `helm lint cafe-api` reported `1 chart(s) linted, 0 chart(s) failed`, with an
`[INFO]` that an icon is recommended. With a missing `}}` on line 12, it failed with `parse error at
(cafe-api/templates/deployment.yaml:12): function "selector" not defined`: template errors point at the
line, but the wording can be confusing. Look at the braces near that line first.

**Step 3. Check against the cluster.** `helm template ... | kubectl apply --dry-run=server -f -` sends the
result to the API server for full validation. On a cluster that already had the café's API from earlier
chapters, a 1.37 API server refused the Deployment: `spec.selector: ... field is immutable`. The chart's
selector uses different labels than the existing Deployment (lesson 6.1). Install the chart under another
release name, or delete the old Deployment first.

**Step 4. Install.** `helm upgrade --install cafe-api ./cafe-api -n cafe`, then `helm list -n cafe`. To ship
it, `helm package cafe-api` creates `cafe-api-0.1.0.tgz`, which you can push to an OCI registry (lesson
17.2).

## Chart or Kustomize?

> **Key idea:** a chart pays off when **others** install your app with **their** settings.

- **A chart** when the app is installed by other people or teams, needs a clear list of settings, and should
  be versioned and upgraded as a package.
- **Kustomize** when you run the app yourself in a few environments: the files stay plain manifests that
  anyone can read, with no template language to learn.

The café runs itself with Kustomize, and would give the franchise partner the chart.

> **You might think:** templates make manifests simpler.
>
> **Actually:** they add a language on top of YAML. Every placeholder is a setting someone may change, so
> expose only the values users really need.

## Common mistakes

- **Not bumping `version`.** Users can't tell a changed chart from the old one.
- **Hard-coded names.** Two releases in one namespace collide; use `.Release.Name`.
- **Unquoted string values.** With `"1.10"` in the values, `{{ .Values.x }}` renders a bare `1.10`, which YAML
  reads as a number (lesson 5.1); `| quote` renders `"1.10"`.
- **Switching an existing app to a chart in place.** Different selector labels mean immutable-field errors.

## Recap

- A chart has `Chart.yaml` (name, `version`, `appVersion`), `values.yaml` (defaults) and `templates/`.
- Templates use `.Values`, `.Chart`, `.Release` and functions like `quote`, `default`, `toYaml`, `nindent`.
- `helm template` renders, `helm lint` checks, `--dry-run=server` validates against the cluster.
- `helm package` builds a versioned archive to publish.
- Use a chart for apps others install; Kustomize for your own environments.

**You now know how to package the café as a chart.** Next, lesson 17.4 lets Git, not people, apply all these
files to the cluster: GitOps.
