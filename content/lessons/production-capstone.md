---
slug: production-capstone
title: "Project: the café in production"
topic: final-project
kind: build
summary: "Everything together: the café as a Kustomize base and prod overlay with Pod Security, RBAC, network policies, autoscaling, HTTPS and a release drill."
goal: "Assemble the café's production setup from Track 3, check it with kubectl kustomize and a server dry run, apply it, and practise a release and rollback."
requires: [project-whole-cafe, kustomize, network-policies, horizontal-pod-autoscaler]
api: ["kubectl apply -k", "kubectl diff -k", "kubectl rollout status"]
tags: [project, production, kustomize, security]
related: [project-whole-cafe, gitops, debugging]
---
## What you'll build

Track 2 ended with the whole café running on Kubernetes. Track 3 added what production needs. This project
puts it together in one folder that a GitOps agent (lesson 17.4) could apply:

- **Structure**: a Kustomize base with every café object, and a `prod` overlay with the namespace and image
  tags (lesson 17.1).
- **Security**: Pod Security labels on the namespace (14.3), a hardened API, the kitchen team's read-only
  RBAC (14.2), default-deny network policies (14.4), and the image-tag admission policy (14.5).
- **Availability**: topology spread for the API (15.2), a PodDisruptionBudget (15.3), an HPA (16.1).
- **Traffic**: the Gateway with HTTPS and an HTTP redirect (13.3).

Built with `kubectl kustomize` and applied to a Kubernetes 1.37 API server, the prod overlay produced 21
objects: a Namespace, two ConfigMaps, a StatefulSet, two Deployments, three Services, a CronJob, an HPA, a
PodDisruptionBudget, four NetworkPolicies, a Role and RoleBinding, a Gateway and two HTTPRoutes.

## Steps

**Step 1. The layout.** Move the café's files into a base, and create the overlay:

```text
k8s/
├── cluster/
│   └── policy-image-tags.yaml
├── base/
│   ├── kustomization.yaml
│   ├── init.sql
│   ├── api-deployment.yaml   api-service.yaml   api-hpa.yaml   api-pdb.yaml
│   ├── web-deployment.yaml   web-service.yaml
│   ├── db-statefulset.yaml   db-service.yaml    report-cronjob.yaml
│   ├── network-policies.yaml kitchen-rbac.yaml
│   └── gateway.yaml          routes.yaml
└── overlays/prod/
    ├── kustomization.yaml
    └── namespace.yaml
```

Remove `namespace:` from the base files (the overlay sets it) and `replicas` from the API Deployment (the HPA
owns it, lesson 16.1). The cluster-wide admission policy lives apart in `cluster/`: it isn't part of any one
namespace.

**Step 2. The base's kustomization**, listing every file and generating both ConfigMaps:

```yaml
# k8s/base/kustomization.yaml (part)
configMapGenerator:
  - name: cafe-api-config
    literals:
      - PGHOST=cafe-db
      - PGUSER=postgres
      - PGDATABASE=cafe
  - name: cafe-db-init
    files:
      - init.sql
labels:
  - pairs:
      app.kubernetes.io/part-of: cafe
```

Its `resources` list names the thirteen manifest files from step 1. In the build, the hashed names (such as
`cafe-db-init-5568gf25fb`) were rewritten everywhere they're used: in the API's `envFrom`, the StatefulSet's
volume, and the CronJob.

**Step 3. The API, hardened.** The API's Pod template combines lessons 9.2 to 15.2: probes, resources, preStop,
the securityContext from 14.3, `automountServiceAccountToken: false` (14.1), and a topology spread constraint
(15.2). Check it against those lessons; every one of those fields is in the version that passed validation.

**Step 4. The namespace, honestly.** Applying the build with `enforce: restricted` showed a gap: the API passed,
but the website (nginx), the database (PostgreSQL) and the report Job each drew a warning, because those official
images run as root by default. The same build applied with `baseline` drew no warnings. So the prod namespace
enforces what everything meets today and warns about the rest:

```yaml
# k8s/overlays/prod/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: cafe
  labels:
    pod-security.kubernetes.io/enforce: baseline
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/audit: restricted
```

Every `kubectl apply` now reminds you which workloads still need hardening. Moving them to `restricted` means
following each image's documentation for running as a non-root user; once they comply, switch `enforce` to
`restricted`.

**Step 5. The overlay.**

```yaml
# k8s/overlays/prod/kustomization.yaml
resources:
  - namespace.yaml
  - ../../base
namespace: cafe
images:
  - name: cafe-api
    newTag: "2.1"
  - name: cafe-web
    newTag: "1.0"
```

**Step 6. Check before applying.**

```bash
kubectl kustomize k8s/overlays/prod
kubectl apply -k k8s/overlays/prod --dry-run=server
kubectl diff -k k8s/overlays/prod
```

The build shows the 21 objects; the server dry run validates them all, including Pod Security warnings; the
diff shows what would change in the running café.

**Step 7. Apply.** Apply `k8s/cluster/` once, create the two Secrets (lessons 8.2 and 13.3), then
`kubectl apply -k k8s/overlays/prod`. Run the migration Job as in lesson 13.4.

**Step 8. The release drill.** Ship version 2.2 of the API the production way:

1. Build and load (or push) `cafe-api:2.2`.
2. Change `newTag` for `cafe-api` in the prod overlay to `"2.2"`; `kubectl diff -k` shows only the image line.
3. Apply, and follow it with `kubectl rollout status deployment/cafe-api -n cafe` while lesson 13.4's order
   loop runs: no failed orders.
4. Roll back by undoing the change in the file (with Git, `git revert`) and applying again, so the files stay
   the truth (lesson 6.2's warning about `rollout undo`).

## Check your work

- **Security**: `kubectl auth can-i delete pods -n cafe --as=anna --as-group=kitchen` says `no`; a throwaway
  Pod can't reach `cafe-db:5432` (14.4); `kubectl create deployment t --image=cafe-api:latest -n cafe` is refused
  by the admission policy.
- **Availability**: `kubectl get pods -n cafe -l app=cafe-api -o wide` shows the API on both workers;
  `kubectl get pdb -n cafe` shows allowed disruptions; draining a worker (15.3) keeps the site up.
- **Scaling**: under lesson 16.1's load, `kubectl get hpa -n cafe` shows replicas growing.
- **Traffic**: `http://cafe.localhost` redirects to HTTPS; the menu loads.
- **Observability**: `kubectl logs -l app=cafe-api -n cafe --prefix` shows every API Pod; `kubectl events -n
  cafe --types=Warning` is quiet.
- **Rebuild**: deleting the namespace (data excepted) and repeating step 7 brings everything back.

## Recap

- One base and one prod overlay describe the café; `kubectl kustomize`, `--dry-run=server` and `diff -k` check
  them before anything changes.
- Security in layers: RBAC, Pod Security (enforce `baseline`, warn and audit `restricted`), network policies and
  an admission policy.
- Availability in layers: spread Pods, a PodDisruptionBudget, probes with graceful shutdown, and an HPA.
- Releases are file changes: diff, apply, watch, and roll back by reverting the file.
- The remaining work is visible: the website, database and report Job still need hardening for `restricted`.

**You now have the Corner Café running on Kubernetes the way production clusters are run.** From here, a
managed cluster (chapter 20) and a GitOps agent (lesson 17.4) are the natural next steps.
