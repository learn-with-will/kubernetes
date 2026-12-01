---
slug: kustomize
title: "Kustomize"
topic: packaging-and-delivery
kind: task
summary: "One set of café manifests for every environment: a Kustomize base, dev and prod overlays, generated ConfigMaps with hashed names, and kubectl apply -k."
goal: "Organise manifests into a base and overlays, change namespace, replicas, images and fields per environment, and build or apply them."
requires: [manifests, configmaps, rolling-updates-and-rollbacks]
api: ["kubectl kustomize", "kubectl apply -k", "configMapGenerator"]
tags: [kustomize, configuration, environments, packaging]
related: [helm, gitops, configmaps]
---
## Why you need it

> **Key idea:** environments differ in a **few** values, not in whole files.

The café now wants a development copy in a `cafe-dev` namespace: one API replica, the next version of the
image, no resource requests yet. Copying the `k8s/` folder and editing it works once; after that, every fix
must be made twice, and the copies drift apart.

**Kustomize** keeps one **base** with everything shared, and small **overlays** that describe only what's
different. It's built into kubectl: `kubectl kustomize` shows the result, `kubectl apply -k` applies it. The
kubectl 1.37 client includes Kustomize v5.8.1.

## Base

> **Key idea:** a folder with a **kustomization.yaml** that lists resources.

```text
k8s/
├── base/
│   ├── kustomization.yaml
│   └── api-deployment.yaml
└── overlays/
    ├── dev/
    │   └── kustomization.yaml
    └── prod/
        ├── kustomization.yaml
        └── api-resources.yaml
```

The base's files are ordinary manifests, without a namespace. Its `kustomization.yaml`:

```yaml
# k8s/base/kustomization.yaml
resources:
  - api-deployment.yaml
configMapGenerator:
  - name: cafe-api-config
    literals:
      - PGHOST=cafe-db
      - PGUSER=postgres
      - PGDATABASE=cafe
labels:
  - pairs:
      app.kubernetes.io/part-of: cafe
```

- **`resources`**: the manifests to include, or other kustomization folders.
- **`configMapGenerator`**: builds lesson 8.1's ConfigMap from literals (or from files).
- **`labels`**: adds the recommended label from lesson 5.3 to every object's metadata. The older
  `commonLabels` still works, but Kustomize v5.8.1 warns: `'commonLabels' is deprecated. Please use
  'labels' instead.`

## Overlays

> **Key idea:** an overlay **points at the base** and changes only what differs.

```yaml
# k8s/overlays/dev/kustomization.yaml
resources:
  - ../../base
namespace: cafe-dev
replicas:
  - name: cafe-api
    count: 1
images:
  - name: cafe-api
    newTag: "2.2"
```

`namespace` puts every object in `cafe-dev`; `replicas` and `images` change those fields without touching
the base. For anything else, a **patch**: a partial manifest merged into the matching object. Production
adds resource requests this way:

```yaml
# k8s/overlays/prod/api-resources.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cafe-api
spec:
  template:
    spec:
      containers:
        - name: api
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
```

The prod overlay's `kustomization.yaml` lists `resources: [../../base]`, `namespace: cafe` and
`patches: [{path: api-resources.yaml}]`.

## Generated names

> **Key idea:** a **hash** in the ConfigMap's name makes changes roll out.

Build the dev overlay without applying anything:

```bash
kubectl kustomize k8s/overlays/dev
```

kubectl 1.37 printed both objects. Two lines tell the story:

```text
  name: cafe-api-config-gk4dm44b42
```

```text
            name: cafe-api-config-gk4dm44b42
```

The first is the generated ConfigMap's name; the second is the reference in the Deployment's `envFrom`,
rewritten to match. The docs explain the suffix: it's a hash of the contents, so "a new ConfigMap or Secret
is generated when the contents are changed". Change a setting and the name changes, the Deployment's Pod
template changes with it, and a rolling update starts. That solves lesson 8.1's problem of environment
variables never seeing a changed ConfigMap, the same way as creating a new immutable ConfigMap, automatically.

The dev output also showed `namespace: cafe-dev`, `replicas: 1` and `image: cafe-api:2.2`; the prod output
`namespace: cafe`, `replicas: 3`, `image: cafe-api:2.1` and the CPU request.

## Try it

**Step 1.** Create the folders and files above (with your own Service and other manifests added to the base's
`resources`).

**Step 2.** Compare both builds: `kubectl kustomize k8s/overlays/dev` and `... /prod`.

**Step 3.** Preview and apply one, just like a plain folder (lesson 5.2):

```bash
kubectl diff -k k8s/overlays/dev
kubectl apply -k k8s/overlays/dev
```

(Create the `cafe-dev` namespace and its Secret first, or add a Namespace manifest to the overlay.)

> **You might think:** Kustomize is a template language.
>
> **Actually:** there are no placeholders. The base is valid YAML you could apply as it is; overlays
> describe changes to it. That's the main difference from Helm (lesson 17.2).

## Common mistakes

- **Expecting `labels` to change selectors.** With `pairs` alone it labels metadata only, as the build shows;
  selectors stay as written, which is what you want for existing Deployments.
- **Referring to a generated ConfigMap by its full hashed name.** Use the plain name; Kustomize rewrites the
  references it knows.
- **Copying the base into overlays.** An overlay should only contain differences.
- **Forgetting `-k`.** `kubectl apply -f k8s/overlays/dev` treats `kustomization.yaml` as a manifest; kubectl
  1.37 refused it with `[apiVersion not set, kind not set]`.

## Recap

- A base holds the shared manifests; overlays refer to it and change only what differs.
- `namespace`, `replicas`, `images`, `labels` and `patches` cover most differences.
- `configMapGenerator` adds a content hash to the name, so a change triggers a rollout.
- `kubectl kustomize` builds; `kubectl diff -k` and `apply -k` preview and apply.
- Kustomize v5.8.1 is built into kubectl 1.37; `commonLabels` is deprecated in favour of `labels`.

**You now know how to keep one set of manifests for every environment.** Next, lesson 17.2 introduces Helm,
the package manager for Kubernetes.
