---
slug: helm
title: "Helm"
topic: packaging-and-delivery
kind: task
summary: "Install other people's software the packaged way: charts, releases and values, repositories and OCI registries, upgrades, rollbacks and Helm 4."
goal: "Find and install a chart with values, upgrade and roll back a release, inspect its history, use OCI registries, and recognise the Helm 4 changes you'll meet."
requires: [kustomize, horizontal-pod-autoscaler]
api: ["helm upgrade --install", "helm rollback", "oci://"]
tags: [helm, charts, packaging, releases]
related: [helm-charts, kustomize, gitops]
---
## Why you need it

> **Key idea:** most of what runs **beside** the café comes as a Helm chart.

The café's own manifests are under control (lesson 17.1). But the cluster also needs software written by
others: metrics-server (lesson 16.1), maybe a monitoring stack (chapter 18), a database operator (chapter
19). Each consists of many objects, with settings that differ per cluster, and gets new versions regularly.

**Helm** is the package manager for Kubernetes, and most projects publish a Helm **chart**. This lesson uses
Helm 4.3.1, the version the Helm docs currently describe.

## Charts, releases and values

> **Key idea:** a **chart** is installed as a **release**, configured by **values**.

- A **chart** is a package: templates for Kubernetes objects, default settings, and metadata such as its
  version.
- A **release** is one installation of a chart in a cluster, with a name. Install the same chart twice and
  you have two releases.
- **Values** are the settings that fill the templates: defaults in the chart's `values.yaml`, overridden with
  `--set key=value` or your own file with `-f`.
- A **repository** is where charts are published: an HTTP chart repository, or an OCI registry, the same
  kind of registry that stores images.

Helm works from your computer, using your kubeconfig and its current context (lesson 14.1), like kubectl.

## Try it

This walk-through installs metrics-server (lesson 16.1) the Helm way.

**Step 1. Add the repository and search it.** The metrics-server chart's README gives the repository:

```bash
helm repo add metrics-server https://kubernetes-sigs.github.io/metrics-server/
helm search repo metrics-server
```

Helm 4.3.1 listed the chart as `metrics-server/metrics-server`, chart version `3.14.0`, app version `0.9.0`.
The chart and the app have separate version numbers: a chart can be fixed without a new metrics-server.

**Step 2. Install it, with a value.** Lesson 16.1's kind-only flag becomes a value. The chart README's
command, with the value added:

```bash
helm upgrade --install metrics-server metrics-server/metrics-server -n kube-system --set "args={--kubelet-insecure-tls}"
```

`upgrade --install` installs the release if it doesn't exist and upgrades it if it does, so the same command
works the first time and every time after. Rendering the chart locally with `helm template` and this value
showed `--kubelet-insecure-tls` at the end of the container's `args`.

If you installed metrics-server with `kubectl apply` in lesson 16.1, delete that first
(`kubectl delete -f` the same URL): two copies would conflict.

**Step 3. Look at releases.**

```bash
helm list -n kube-system
helm history metrics-server -n kube-system
```

`list` shows releases with their chart and app versions; `history` shows each **revision**: one per install,
upgrade or rollback.

**Step 4. Upgrade and roll back.** Change a value, for example `--set replicas=2`, and run the `upgrade
--install` command again: revision 2. If it goes wrong, the Helm docs' command takes you back:

```bash
helm rollback metrics-server 1 -n kube-system
```

That creates revision 3, a copy of revision 1. `helm uninstall metrics-server -n kube-system` removes the
release and its objects.

## OCI registries

> **Key idea:** charts can live in **image registries**, addressed with `oci://`.

Many projects now publish charts in OCI registries instead of chart repositories. The Helm docs show the
form: no `repo add`, just the full reference with the `oci://` prefix, as in `helm pull
oci://localhost:5000/helm-charts/mychart --version 0.1.0`, and the same for `install`, `upgrade` and `push`.
Private registries need `helm registry login` first.

## Helm 4

> **Key idea:** Helm 4 mostly behaves like Helm 3, with a few changes you **will** notice.

From the Helm 4 overview in the Helm docs:

- **Server-side apply** by default for new releases: Kubernetes, not Helm, merges the changes, like
  `kubectl apply --server-side`. Releases created with Helm 3 keep client-side apply after the switch, and
  `--server-side` overrides it.
- **kstatus** integration: detailed status of what was deployed.
- **Renamed flags**: `--atomic` became `--rollback-on-failure` and `--force` became `--force-replace`; the old
  names still work with a warning.
- **Plugins** were redesigned, with an optional WebAssembly runtime; post-renderers are now plugins, so
  `--post-renderer` takes a plugin name, not a program. Existing plugins keep working.
- `helm registry login` takes a domain name only, not a full URL.

Tutorials written for Helm 3 still work with small changes, and most charts install unchanged.

> **You might think:** Helm and Kustomize do the same thing, so pick one.
>
> **Actually:** they combine well: Helm for software from others, which comes as charts, and Kustomize for
> your own manifests. Lesson 17.3 shows when your own app is worth a chart.

## Common mistakes

- **`helm install` twice with the same name.** The second fails; use `upgrade --install`.
- **Settings only in `--set` on the command line.** They're hard to review; keep values in a file in Git
  and pass it with `-f`.
- **The wrong kube context.** Helm installs wherever the current context points.
- **Mixing Helm and `kubectl apply` on the same objects.** One tool should own each object.

## Recap

- A chart is a package of templates and default values; a release is one installation of it.
- `helm repo add` and `helm search repo` find charts; OCI charts use `oci://` references directly.
- `helm upgrade --install ... --set` or `-f values.yaml` installs or upgrades; every change is a revision.
- `helm history`, `helm rollback <release> <revision>` and `helm uninstall` manage releases.
- Helm 4: server-side apply for new releases, kstatus, renamed flags, redesigned plugins.

**You now know how to install software packaged as charts.** Next, lesson 17.3 writes a chart for the café
itself.
