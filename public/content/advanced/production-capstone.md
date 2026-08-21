---
id: lesson-24
slug: production-capstone
title: "Capstone: Deploying a Production-Ready Application"
level: advanced
order: 24
duration: 24
tags:
  - capstone
  - production
  - best-practices
  - deployment
  - review
summary: "Bringing the whole course together — deploying a realistic three-tier application (web, API, database) to production and applying every practice learned: namespaces and labels, Deployments and a StatefulSet with requests, limits, and probes, ConfigMaps and Secrets, Services and an Ingress with TLS, autoscaling, RBAC, NetworkPolicies, and Pod security — ending with a production-readiness checklist."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Combine the course's objects into a coherent **three-tier application**.
- Apply **reliability** practices: probes, requests/limits, rolling updates, autoscaling.
- Apply **security** practices: RBAC, NetworkPolicies, Pod security, Secrets.
- Choose the right **workload controller** for each tier.
- Run through a **production-readiness checklist** before shipping.

# Why It Matters

You have learned the pieces; production is where they must work **together**. A real deployment is not
one clever object but many correct ones cooperating: the right controller per tier, config and secrets
externalised, health gated by probes, capacity bounded by requests and limits, traffic shaped by
Services and an Ingress, and the whole thing locked down and observable. This capstone assembles them
into one system and gives you a checklist you can reuse for every app you ship.

# Concept Explanation

### The application

A common shape: a **web** frontend, an **api** backend, and a **database**. Each tier maps to what you
have learned:

```text
   Internet
      │  HTTPS
   ┌──▼─────────── Ingress (host/path routing, TLS)  ── Lesson 14 ──┐
   │        │                                                        │
   │   Service web (ClusterIP)              Service api (ClusterIP)  │
   │        │                                     │                  │
   │   Deployment web  ── HPA                 Deployment api ── HPA   │  ── Lessons 7, 8, 18
   │   (stateless, probes, requests/limits)   (probes, ConfigMap/Secret)
   │                                              │                  │
   │                                    headless Service db          │
   │                                              │                  │
   │                                    StatefulSet db + PVCs         │  ── Lessons 11, 16
   └── namespace "shop" · RBAC · NetworkPolicies · Pod security ─────┘  ── Lessons 9, 17, 22
```

- **web** and **api** are **stateless** → **Deployments** (Lesson 7), each behind a **ClusterIP
  Service** (Lesson 8), scaled by an **HPA** (Lesson 18).
- The **database** needs stable identity and storage → a **StatefulSet** with **volumeClaimTemplates**
  and a **headless Service** (Lessons 11, 16).
- External traffic enters through **one Ingress** with **TLS** (Lesson 14).

### Reliability practices on every workload

- **Health**: a **readiness** probe so traffic only reaches ready Pods, and a **liveness** probe to
  recover hung containers (a **startup** probe for slow starters) — Lesson 12.
- **Resources**: **requests** so the scheduler places Pods, and **limits** so none runs away; aim for a
  well-sized QoS — Lesson 13.
- **Updates**: keep the default **RollingUpdate** with a readiness gate; know **`rollout undo`** —
  Lesson 15.
- **Scaling**: an **HPA** (with metrics-server and CPU requests) for the stateless tiers — Lesson 18.

### Configuration and data

- Externalise settings in a **ConfigMap** and credentials in a **Secret** — and remember a Secret is
  only base64 unless you add **encryption at rest** and **RBAC** (Lesson 10).
- Give the database durable storage via **PVCs** from the StatefulSet's `volumeClaimTemplates`
  (Lesson 11).

### Security practices

- **Organise** with a dedicated **namespace** and consistent **labels** (Lesson 9).
- **RBAC**: a **dedicated ServiceAccount** per app with a **least-privilege Role** (Lesson 17).
- **Network**: **default-deny**, then allow only `web → api` and `api → db` (Lesson 22).
- **Pod security**: enforce a **Restricted** standard and set a hardened **securityContext** (non-root,
  no privilege escalation, drop capabilities) — Lesson 22.

### Observability

Ensure apps **log to stdout/stderr** and are aggregated, run **metrics-server** (plus a monitoring
system), and know how to read **events** — so you can operate the app after it ships (Lesson 21).

# Key Terminology

- **Three-tier app** — web (frontend), api (backend), and database, each a distinct workload.
- **Production-ready** — reliable, secure, observable, and operable, not just "running".
- **Least privilege** — minimal RBAC, network, and Pod permissions per component.
- **Readiness gate** — traffic and rollouts wait for Pods to be Ready.
- **Right-sizing** — requests/limits set so scheduling and enforcement are sane.

# Options and Trade-offs

| Tier / concern | Choice | Why |
| -------------- | ------ | --- |
| web / api | **Deployment** + Service + HPA | Stateless, interchangeable Pods that scale horizontally. |
| database | **StatefulSet** + headless Service + PVCs | Needs stable identity and per-Pod durable storage. |
| external access | **One Ingress** + TLS | Single entry point, host/path routing, centralized certs — over many LoadBalancers. |
| config vs. secret | **ConfigMap** vs. **Secret** (+ encryption at rest, RBAC) | Separate non-confidential settings from credentials; protect the latter. |
| network | **Default-deny + allow** | Least privilege; the default allow-all protects nothing. |

# Worked Example

A condensed, ordered deployment of the whole stack:

```yaml
# 0. Namespace + Pod Security (Lessons 9, 22)
apiVersion: v1
kind: Namespace
metadata:
  name: shop
  labels:
    pod-security.kubernetes.io/enforce: restricted
---
# 1. Config + Secret (Lesson 10) — Secret needs encryption at rest + RBAC to be safe
apiVersion: v1
kind: ConfigMap
metadata: { name: api-config, namespace: shop }
data: { LOG_LEVEL: "info" }
---
# 2. Database: StatefulSet + headless Service + per-Pod PVC (Lessons 11, 16)  [abridged]
apiVersion: v1
kind: Service
metadata: { name: db, namespace: shop }
spec: { clusterIP: None, selector: { app: db }, ports: [{ port: 5432 }] }
---
# 3. API: Deployment with probes, resources, securityContext, ServiceAccount (Lessons 7,12,13,17,22) [abridged]
apiVersion: apps/v1
kind: Deployment
metadata: { name: api, namespace: shop }
spec:
  replicas: 3
  selector: { matchLabels: { app: api } }
  template:
    metadata: { labels: { app: api } }
    spec:
      serviceAccountName: api           # least-privilege RBAC (Lesson 17)
      containers:
        - name: api
          image: shop/api:1.4.2         # pinned (Lesson 2)
          readinessProbe: { httpGet: { path: /ready, port: 8080 } }
          livenessProbe:  { httpGet: { path: /healthz, port: 8080 } }
          resources:
            requests: { cpu: "250m", memory: "256Mi" }
            limits:   { cpu: "500m", memory: "512Mi" }
          securityContext:
            runAsNonRoot: true
            allowPrivilegeEscalation: false
            capabilities: { drop: ["ALL"] }
```

```text
Then, in order:
  Service api / Service web (ClusterIP)        (Lesson 8)
  Deployment web (like api)                    (Lesson 7)
  Ingress shop  (TLS, / → web, /api → api)     (Lesson 14)
  HPA for web and api (min/max, CPU target)    (Lesson 18)
  NetworkPolicies: default-deny, allow web→api, allow api→db   (Lesson 22)
  RBAC: ServiceAccount + Role + RoleBinding for api            (Lesson 17)
```

Every earlier lesson shows up exactly once, in its proper place.

### Production-readiness checklist

Before you call it production-ready, confirm:

- **Images** pinned to a tag/digest, not `latest`.
- **Requests and limits** set on every container; sensible **QoS**.
- **Readiness + liveness** probes on serving workloads (startup where needed).
- **Config** in ConfigMaps, **secrets** in Secrets — with **encryption at rest** and tight **RBAC**.
- **Database** on a StatefulSet with **PVCs** and backups (a CronJob or an Operator).
- **One Ingress** with **TLS**; backends are ClusterIP.
- **Autoscaling** (HPA) wired with metrics-server and requests.
- **NetworkPolicies**: default-deny plus explicit allows (enforcing CNI present).
- **Pod security** enforced; containers non-root with dropped capabilities.
- **Observability**: logs aggregated, metrics collected, events reviewed.
- **Rollouts** gated by readiness; rollback path known.

# Real World Analogy

Shipping to production is **opening day for a finished building**. Over the course you installed each
system separately: the **structure** (Pods, Deployments), the **plumbing** (storage), the **wiring and
signage** (Services, Ingress), the **thermostat** (autoscaling), the **smoke detectors and gauges**
(probes, observability), and the **locks, keycards, and safety code** (RBAC, NetworkPolicies, Pod
security). Opening day is when they must all work **together**: guests enter through the front doors
(Ingress), reach only the rooms they should (NetworkPolicies), the heating scales with the crowd
(HPA), alarms catch trouble early (probes), and nothing is left running as the building superintendent
(non-root). The checklist is your **final walk-through** before you unlock the doors.

# Examples

## Example 1 — Basic: the stateless web tier done right

The `web` Deployment pins its image, sets requests/limits, has readiness/liveness probes, runs as a
dedicated non-root ServiceAccount, sits behind a ClusterIP Service, and scales with an HPA.

**Why this works:** every reliability and security practice is applied to the simplest tier, making it
resilient and safe on its own.

## Example 2 — Real-world: the full stack cooperating

A request flows: HTTPS → Ingress (TLS) → Service web → web Pod → Service api → api Pod → headless
Service db → database. NetworkPolicies permit only those hops; HPAs scale web and api under load; the
database keeps its data on PVCs.

**Why this works:** each object plays its role, and least-privilege networking plus autoscaling make the
whole system both contained and elastic.

## Example 3 — Pitfall: one skipped practice breaks the whole

The team ships everything but forgets **resource requests**. Under load the HPA cannot compute CPU
utilization and never scales, Pods land as BestEffort and are evicted first, and the app falls over —
despite everything else being correct.

**Why this bites:** production readiness is a *chain*; a single missing link (here, requests) undermines
reliability elsewhere (autoscaling, QoS). The checklist exists to catch exactly this.

# Common Mistakes

- **Treating "it runs" as "it's production-ready"** — skipping probes, limits, security, or backups.
- **A stateful database on a Deployment** instead of a StatefulSet with PVCs.
- **Secrets committed to Git or left unencrypted at rest**, and over-broad RBAC.
- **No NetworkPolicies or Pod security**, leaving the default allow-all and root-capable containers.

# Best Practices

- Match the **controller to the tier** (Deployments for stateless, StatefulSet for the database).
- Apply **reliability** (probes, requests/limits, rolling updates, HPA) to every workload.
- Apply **least privilege** everywhere: RBAC, NetworkPolicies, and Pod security.
- Run the **production-readiness checklist** for every app, every release.
- Keep everything **declarative** and in **version control** (consider packaging as a Helm chart).

# Summary

- A production app combines the course's objects: **Deployments + Services + HPA** for stateless tiers,
  a **StatefulSet + PVCs + headless Service** for the database, and **one Ingress with TLS** at the edge.
- **Reliability**: readiness/liveness probes, requests/limits, rolling updates, autoscaling.
- **Security**: dedicated namespace and labels, least-privilege **RBAC**, **default-deny NetworkPolicies**
  with explicit allows, and enforced **Pod security** (non-root, dropped capabilities).
- **Config/data**: ConfigMaps and Secrets (with encryption at rest + RBAC), durable storage for the
  database.
- Run the **production-readiness checklist** before shipping — readiness is a chain, and one missing link
  undermines the rest.

# Flash Cards

Q: Which controller fits each tier of a web/api/database app, and why?
A: Deployments for the stateless web and api tiers (interchangeable Pods that scale horizontally), and a StatefulSet for the database (stable identity and per-Pod durable storage via PVCs).

Q: What reliability practices should every serving workload have?
A: Readiness and liveness probes (startup where needed), resource requests and limits, the default RollingUpdate with a readiness gate, and autoscaling via an HPA for stateless tiers.

Q: What security controls make an app production-ready?
A: A dedicated namespace and labels, a least-privilege ServiceAccount/Role (RBAC), default-deny NetworkPolicies with explicit allows, enforced Pod Security, and hardened securityContext (non-root, drop capabilities).

Q: Why can forgetting resource requests break autoscaling?
A: A CPU-based HPA computes utilization as a percentage of the request; with no request it cannot compute a percentage and never scales — and the Pods become BestEffort, first to be evicted.

Q: How should external HTTPS traffic reach the app, and how are backends exposed?
A: Through a single Ingress that terminates TLS and routes by host/path; the backend web and api Services stay ClusterIP behind the Ingress rather than each being externally exposed.

Q: Why is a production-readiness checklist worth running every time?
A: Production readiness is a chain of practices; one missing link (a probe, a limit, a NetworkPolicy) can undermine the others. A checklist catches the gap before it causes an incident.

# Exercises

### Easy
List which Kubernetes object you would create for each part of a web/api/database app (frontend,
backend, database, external access, autoscaling) and the lesson each comes from.

### Medium
Take the api Deployment from the Worked Example and add the missing production touches: a dedicated
ServiceAccount + Role, an HPA, and the NetworkPolicies allowing web→api and api→db. Describe each
addition in one line.

### Challenging
Perform a "production-readiness review" of an app you imagine or manage: walk the full checklist, find
two gaps, and for each explain the failure it could cause and the exact object/setting that fixes it.

# Further Reading

- Kubernetes — *Configuration Best Practices*: <https://kubernetes.io/docs/concepts/configuration/overview/>
- Kubernetes — *Production environment*: <https://kubernetes.io/docs/setup/production-environment/>
- Kubernetes — *Security overview / Cloud Native security*: <https://kubernetes.io/docs/concepts/security/>
- Kubernetes — *Example: Deploying WordPress and MySQL with Persistent Volumes*: <https://kubernetes.io/docs/tutorials/stateful-application/mysql-wordpress-persistent-volume/>
