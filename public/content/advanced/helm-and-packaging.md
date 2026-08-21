---
id: lesson-20
slug: helm-and-packaging
title: "Helm: Packaging and Releasing Apps"
level: advanced
order: 20
duration: 20
tags:
  - helm
  - charts
  - templates
  - releases
  - values
summary: "The package manager for Kubernetes — Helm: how a chart bundles templated manifests, default values, and metadata; how installing a chart with your values creates a named release; and how upgrade and rollback manage that release's life, so one parameterised package deploys to many environments."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain what **Helm** is and the problem it solves.
- Describe a **chart**: templates, **values.yaml**, and **Chart.yaml**.
- Explain how **values** parameterise a chart for different environments.
- Define a **release** and use **install**, **upgrade**, **rollback**, **uninstall**.
- Explain how Helm turns a chart plus values into manifests it applies.

# Why It Matters

A real application is not one manifest — it is a Deployment, a Service, a ConfigMap, maybe an Ingress,
an HPA, and RBAC, all of which must agree on names and labels and differ slightly between dev, staging,
and production. Copy-pasting and hand-editing that YAML per environment is error-prone. **Helm**
packages the whole app into one reusable, versioned, parameterised unit — a **chart** — so installing,
upgrading, and rolling back an application becomes a single command. It is the de facto way to
distribute and deploy Kubernetes apps.

# Concept Explanation

### What Helm is

**Helm** is the **package manager for Kubernetes** — think `apt`, `npm`, or Homebrew, but for clusters.
It lets you **package** a set of Kubernetes resources, **configure** them, **install** them, and manage
their **upgrades and rollbacks** as a unit.

### Charts: the package

A **chart** is a Helm package: a directory bundling templated manifests, default configuration, and
metadata.

```text
mychart/
  Chart.yaml        # metadata: chart name, version, description
  values.yaml       # DEFAULT configuration values
  templates/        # Kubernetes manifests with {{ }} placeholders
    deployment.yaml
    service.yaml
    ingress.yaml
```

- **Chart.yaml** — the chart's identity and version.
- **templates/** — Kubernetes manifests written with **Go template** placeholders, so values can be
  substituted in.
- **values.yaml** — the **default** values those placeholders read.

A template looks like an ordinary manifest with `{{ }}` holes:

```text
# templates/deployment.yaml (a Helm template — YAML with Go templating)
spec:
  replicas: {{ .Values.replicaCount }}
  template:
    spec:
      containers:
        - name: {{ .Chart.Name }}
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
```

### Values: one chart, many environments

The power of Helm is **values**. `values.yaml` supplies defaults; you override them at install time to
fit each environment — no editing of templates required:

```bash
# Use defaults:
helm install web ./mychart
# Override for production, from a file and/or on the command line:
helm install web ./mychart -f prod-values.yaml --set replicaCount=5
```

So the **same chart** deploys to dev (`replicaCount: 1`) and production (`replicaCount: 5`) purely by
changing values. This is how you avoid maintaining separate copies of manifests per environment.

### Releases: an installed instance

A **release** is a specific **installed instance** of a chart in a cluster, identified by a name. You
can install the **same chart multiple times** as **different releases** (e.g. two independent copies of
an app), each with its own values:

```bash
helm install web ./mychart          # release "web"
helm install web-staging ./mychart -f staging-values.yaml   # a second, separate release
helm list                            # show releases and their revisions
helm upgrade web ./mychart --set replicaCount=8   # change the release; bumps its revision
helm rollback web 1                  # roll the release back to revision 1
helm uninstall web                   # remove the release and its resources
```

Note **`helm rollback`** operates on a **release's revisions** — this is Helm's own history, distinct
from a Deployment's `kubectl rollout undo` (Lesson 15).

### How Helm works

Helm is a **client-side** tool (as of writing, Helm 3 has no in-cluster server component). On
`install`/`upgrade`, it **renders** the templates with the merged values into complete manifests, then
sends them to the **API server** — much like `kubectl apply`, but for the whole packaged set at once.
It records each release's state in the cluster so it can diff, upgrade, and roll back.

Charts are shared through **repositories** (an index of charts) or **OCI registries** (the same
registries that store container images):

```bash
helm repo add <name> <url>     # add a chart repository
helm search repo <keyword>     # find charts
helm install myapp <repo>/<chart>
```

# Key Terminology

- **Helm** — the package manager for Kubernetes.
- **Chart** — a Helm package: templates + values.yaml + Chart.yaml.
- **Template** — a manifest with `{{ }}` placeholders filled from values.
- **Values** — configuration (defaults in values.yaml, overridable at install).
- **Release** — a named installed instance of a chart in a cluster.
- **Repository** — a source of charts (a chart repo or OCI registry).
- **helm rollback** — revert a release to a previous revision.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Managing app manifests | Raw YAML per environment | A Helm chart with values | A chart for anything non-trivial or multi-environment; raw YAML is fine for one simple, static app. |
| Configuring per environment | Separate manifest copies | One chart, different values | One chart + per-environment values files avoids drift and duplication. |
| Getting a common app (e.g. a database) | Write your own manifests | Install a community chart | A well-maintained chart saves effort; your own manifests give full control. |
| Reverting a bad release | kubectl rollout undo (per Deployment) | helm rollback (whole release) | helm rollback reverts the entire release atomically; rollout undo is per-Deployment. |

# Worked Example

Install one chart into two environments and roll back a bad upgrade:

```bash
helm install web ./mychart                          # dev: uses values.yaml defaults (replicaCount 1)
helm install web ./mychart -f prod-values.yaml \
     --set image.tag=2.0                             # (in the prod cluster) replicaCount 5, image 2.0
helm list                                            # REVISION 1 for each release
helm upgrade web ./mychart --set image.tag=2.1       # REVISION 2 — but 2.1 is broken
helm rollback web 1                                  # back to REVISION 1's rendered state
helm history web                                     # see the revision trail
```

One chart, two environments differing only by values; and a bad upgrade undone in one command because
Helm tracks each release's revisions.

# Real World Analogy

Helm is an **app store / package manager** for your cluster. A **chart** is an **installable app
package** with a settings screen — it knows all the pieces the app needs and exposes knobs. **Values**
are the **settings you choose** at install ("region: EU, size: large"). A **release** is a specific
**installation** of that app: just as you can install the same app on two phones with different
settings, you can install one chart as two releases (`web` and `web-staging`), each configured its own
way. And like an app store that lets you **update** an app and **revert** to the previous version if the
update misbehaves, `helm upgrade` and `helm rollback` move a release forward and back through its
revisions.

# Examples

## Example 1 — Basic: install a chart with default values

`helm install web ./mychart` renders the chart's templates with `values.yaml` and creates the release
`web` — Deployment, Service, and the rest — in one command.

**Why this works:** the chart bundles every resource and its defaults, so one install stands up the
whole app.

## Example 2 — Real-world: same chart, dev vs. production

A team keeps one chart and two values files. Dev installs with defaults (1 replica, debug logging);
production installs with `prod-values.yaml` (5 replicas, real domain, TLS). No template is edited.

**Why this works:** values separate configuration from packaging, so one versioned chart serves every
environment without divergent copies.

## Example 3 — Pitfall: hand-editing live resources under Helm

Someone `kubectl edit`s a Deployment that Helm manages. The next `helm upgrade` re-renders from the
chart and **overwrites** the manual change, which vanishes — and now the cluster state and the chart
disagree.

**Why this bites:** Helm treats the chart+values as the source of truth for a release. Change the
values/chart and upgrade, rather than editing the rendered resources directly.

# Common Mistakes

- **Copy-pasting manifests per environment** instead of one chart parameterised by values.
- **Hand-editing Helm-managed resources**, which the next `helm upgrade` overwrites.
- **Confusing a chart with a release** — the chart is the package; a release is one installed instance.
- **Mixing up `helm rollback`** (whole release) with `kubectl rollout undo` (one Deployment).

# Best Practices

- Package non-trivial apps as a **chart**; keep **environment differences in values**, not templates.
- Version your charts (**Chart.yaml**) and store them in a **repository/OCI registry**.
- Change a release by editing **values and `helm upgrade`**, never by editing rendered resources.
- Keep **release history** and know **`helm rollback`** for fast recovery of a whole release.

# Summary

- **Helm** is the **package manager for Kubernetes**: package, configure, install, upgrade, and roll
  back applications as a unit.
- A **chart** bundles **templates**, **values.yaml** (defaults), and **Chart.yaml** (metadata).
- **Values** parameterise a chart, so **one chart** deploys to **many environments** by overriding them.
- A **release** is a **named installed instance** of a chart; the same chart can be installed as several
  releases.
- Helm **renders templates + values into manifests** and applies them, tracking each release's revisions
  for **upgrade** and **rollback**.

# Flash Cards

Q: What is Helm?
A: The package manager for Kubernetes — like apt or npm but for clusters. It packages, configures, installs, upgrades, and rolls back applications as a unit.

Q: What is a Helm chart made of?
A: A chart bundles templated Kubernetes manifests (templates/), default configuration (values.yaml), and metadata (Chart.yaml) into one versioned package.

Q: How do values let one chart serve many environments?
A: values.yaml holds defaults, and you override them at install (-f file or --set) — so the same chart deploys to dev, staging, and production purely by changing values, without editing templates.

Q: What is a Helm release?
A: A named installed instance of a chart in a cluster. The same chart can be installed multiple times as different releases, each with its own values.

Q: What does Helm do on helm install, mechanically?
A: It renders the chart's templates with the merged values into complete manifests, then sends them to the API server (like kubectl apply for the whole set), recording the release's state.

Q: How does helm rollback differ from kubectl rollout undo?
A: helm rollback reverts an entire Helm release to a previous revision (all its resources); kubectl rollout undo reverts a single Deployment's rollout.

# Exercises

### Easy
List the three parts of a chart (Chart.yaml, values.yaml, templates/) and say in one line what each is
for. Then write the command to install a chart `./mychart` as a release named `shop`.

### Medium
Explain how you would deploy the same chart to dev and production so they differ only in replica count
and image tag, without editing any template. Show the two install/upgrade commands.

### Challenging
A teammate ran `kubectl edit` on a Deployment that Helm manages, and their change disappeared after the
next deploy. Explain why, and describe the correct workflow to make and keep that change through Helm.

# Further Reading

- Helm — *Docs home*: <https://helm.sh/docs/>
- Helm — *Using Helm (Quickstart)*: <https://helm.sh/docs/intro/using_helm/>
- Helm — *Charts*: <https://helm.sh/docs/topics/charts/>
- Helm — *Values Files*: <https://helm.sh/docs/chart_template_guide/values_files/>
