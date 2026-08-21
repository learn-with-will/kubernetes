---
id: lesson-09
slug: labels-selectors-namespaces
title: "Labels, Selectors, and Namespaces"
level: intermediate
order: 9
duration: 18
tags:
  - labels
  - selectors
  - namespaces
  - annotations
  - organization
summary: "How Kubernetes organises and connects objects — labels (key/value tags used to identify and select objects), selectors (the queries that Deployments and Services use to find their Pods), annotations (non-identifying metadata), and namespaces (virtual clusters that scope names) — plus the crucial caveat that a namespace is not a security boundary by default."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Attach **labels** to objects and explain what they are for.
- Write **selectors** (equality- and set-based) to pick out objects.
- Tell **labels** apart from **annotations** and know when to use each.
- Use **namespaces** to organise objects and avoid name clashes.
- Explain why a namespace is **not** a security or network boundary by itself.

# Why It Matters

Labels and selectors are the glue of Kubernetes: they are how a Service finds its Pods, how a
Deployment owns its Pods, and how you filter anything with `kubectl get -l`. Namespaces are how teams
share one cluster without stepping on each other. Together they are the organising system you will use
in every lesson from here on — and a couple of common misunderstandings (namespaces as security,
labels vs. annotations) cause real problems, so it is worth getting them straight now.

# Concept Explanation

### Labels

A **label** is a **key/value pair** attached to an object's `metadata`, used to **identify** and
**group** it. Labels are for information you will **select on** — the app it belongs to, its tier, its
environment:

```yaml
metadata:
  name: web-7d9f
  labels:
    app: web
    tier: frontend
    environment: production
```

An object can have many labels, and many objects can share a label. That is the point: a label
defines a *set* of objects.

### Selectors

A **selector** is a query over labels — it picks the objects whose labels match. There are two styles:

- **Equality-based**: `app=web`, `tier!=backend`.
- **Set-based**: `environment in (staging, production)`, `tier notin (cache)`, `app` (has the key at
  all).

```bash
kubectl get pods -l app=web                       # equality
kubectl get pods -l 'environment in (staging,production)'   # set-based
kubectl get pods -l app=web,tier=frontend         # comma = AND
```

Selectors are not just for `kubectl`. A **Service** uses a selector to find its Pods (Lesson 8), and a
**Deployment** uses one to own its Pods (Lesson 7). Change or mistype a label and those relationships
silently break.

### Labels vs. annotations

Both live in `metadata`, but they serve opposite purposes:

- **Labels** — small, identifying, and **selectable**. Keep them short; you query on them.
- **Annotations** — arbitrary, **non-identifying** metadata that you do **not** select on: a build
  commit hash, a change-cause note, a URL, tool configuration. They can be large.

Rule of thumb: if you will ever *filter* by it, it is a **label**; if it is just information *attached*
to the object, it is an **annotation**.

### Namespaces

A **namespace** is a virtual cluster inside a cluster: a scope that **partitions object names**. Two
objects can have the same name if they are in different namespaces (`web` in `shop` and `web` in
`blog` are different objects). Namespaces let multiple teams or environments share one cluster tidily.

Every cluster starts with a few:

- **default** — where your objects go if you do not specify a namespace.
- **kube-system** — the cluster's own components (CoreDNS, etc.). Leave it alone.
- **kube-public**, **kube-node-lease** — internal/system use.

```bash
kubectl get pods -n shop                # objects in the "shop" namespace
kubectl get pods -A                     # across all namespaces
kubectl create namespace shop           # make one
```

Two important caveats:

- **Not everything is namespaced.** Some objects are **cluster-scoped** and belong to no namespace:
  **Nodes**, **PersistentVolumes**, **Namespaces** themselves, and **ClusterRoles** (Lesson 17).
- **A namespace is not a security or network boundary by default.** It scopes *names*, not *traffic*
  or *permissions*. Pods in different namespaces can still reach each other unless a **NetworkPolicy**
  (Lesson 22) stops them, and access is controlled by **RBAC** (Lesson 17), not by the namespace alone.
  You can, however, attach **ResourceQuotas** and **RBAC roles** *per namespace* to add those controls.

# Key Terminology

- **Label** — a key/value pair on an object used to identify and group it; selectable.
- **Selector** — a query over labels (equality- or set-based) that picks matching objects.
- **Annotation** — non-identifying metadata attached to an object; not used for selection.
- **Namespace** — a scope that partitions object names within a cluster.
- **Cluster-scoped** — objects (Nodes, PVs, Namespaces, ClusterRoles) that live outside any namespace.
- **ResourceQuota** — a per-namespace cap on resource usage.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Where does metadata go | Label | Annotation | Label if you will select/filter on it; annotation for everything else (notes, hashes, tool config). |
| Organising a shared cluster | One namespace for all | A namespace per team/env | Separate namespaces avoid name clashes and enable per-namespace quotas and RBAC; one namespace is simpler for a solo project. |
| Isolating traffic between teams | Rely on namespaces | Add NetworkPolicies | Namespaces alone do not isolate traffic — add NetworkPolicies (Lesson 22) for real isolation. |

# Worked Example

Use labels to select, and namespaces to separate two copies of the same app:

```bash
# Same app name in two namespaces — no clash, because names are namespace-scoped.
kubectl create namespace staging
kubectl create namespace production
kubectl label pods --all tier=frontend -n staging   # bulk-label everything in staging

# Select across environments with a set-based selector:
kubectl get pods -A -l 'app=web,environment in (staging,production)'

# A Service in "production" only finds Pods in ITS namespace that match its selector:
#   selector: {app: web}  →  targets app=web Pods in "production", not "staging"
```

Names did not collide across namespaces, and the selector picked exactly the intended set — the two
mechanisms doing their jobs.

# Real World Analogy

Think of a large **library system**. **Labels** are the coloured tags and subject stickers on each
book — "fiction", "children's", "reference" — and a **selector** is a search request: "show me every
children's fiction book". **Annotations** are the librarian's pencil notes inside the cover (a
donation date, a repair record) — useful information you would never *search* the catalogue by.
**Namespaces** are the separate **branch libraries**: the branches can each hold a book titled *Atlas*
without confusion, because a title is scoped to its branch. But a shared library card system (RBAC)
and the walls between branches (NetworkPolicies) are what actually control who may enter and borrow —
being in a different branch does not, by itself, keep anyone out.

# Examples

## Example 1 — Basic: filtering with a label

You label all frontend Pods `tier=frontend` and run `kubectl get pods -l tier=frontend`. Only the
frontend Pods appear. One tag turns a long list into exactly the set you care about.

**Why this works:** a label defines a set, and a selector queries that set.

## Example 2 — Real-world: two environments in one cluster

A team runs `staging` and `production` namespaces in the same cluster. Each has a Deployment named
`web` and a Service named `web` — same names, no conflict — and per-namespace ResourceQuotas keep
staging from starving production.

**Why this works:** namespaces scope names and provide a boundary for quotas and RBAC, so environments
coexist cleanly.

## Example 3 — Pitfall: trusting a namespace to isolate traffic

An engineer puts a sensitive internal service in its own namespace, assuming other teams' Pods cannot
reach it. They can — a namespace does not block traffic. The service is exposed until a **NetworkPolicy**
is added.

**Why this bites:** namespaces partition *names*, not *network traffic*. Real isolation needs
NetworkPolicies (and access needs RBAC).

# Common Mistakes

- **Putting selectable info in annotations** (so you cannot filter it) or **huge blobs in labels**
  (labels should be small and identifying).
- **Mismatched labels and selectors**, silently breaking a Service or Deployment relationship.
- **Assuming a namespace isolates traffic or grants security** — it does neither on its own.
- **Forgetting `-n`/`-A`** and being confused when objects "disappear" (they are in another namespace).

# Best Practices

- Adopt a consistent **label scheme** (e.g. `app`, `tier`, `environment`) across all objects; the
  recommended `app.kubernetes.io/*` labels are a good standard.
- Use **annotations** for non-identifying metadata (commit SHAs, change notes, tool config).
- Give each **team/environment its own namespace**, and add **ResourceQuotas** and **RBAC** there.
- For isolation between namespaces, add **NetworkPolicies** — do not rely on the namespace boundary.

# Summary

- **Labels** are selectable key/value tags that define sets of objects; **selectors** (equality- or
  set-based) query them and are how Services and Deployments find their Pods.
- **Annotations** hold non-identifying metadata you never select on.
- **Namespaces** scope object **names**, letting teams/environments share a cluster without clashes.
- Some objects are **cluster-scoped** (Nodes, PVs, Namespaces, ClusterRoles) and belong to no namespace.
- A namespace is **not** a security or network boundary by itself — add **RBAC** and **NetworkPolicies**
  for that.

# Flash Cards

Q: What is the difference between a label and an annotation?
A: A label is small, identifying metadata you can select/filter on; an annotation is non-identifying metadata (notes, hashes, config) that you never select on.

Q: What is a selector, and name one thing that uses one besides kubectl?
A: A selector is a query over labels (equality- or set-based) that picks matching objects. A Service uses a selector to find its Pods (so does a Deployment to own its Pods).

Q: What does a namespace do?
A: It partitions object names within a cluster, so the same name can exist in different namespaces. It groups objects for teams/environments and enables per-namespace quotas and RBAC.

Q: Is a namespace a security or network boundary?
A: No — by default it only scopes names. Pods in different namespaces can still reach each other; you need NetworkPolicies for traffic isolation and RBAC for access control.

Q: Name two objects that are cluster-scoped (not in any namespace).
A: Nodes and PersistentVolumes (also Namespaces themselves and ClusterRoles). Most workload objects like Pods and Deployments are namespaced.

Q: How do you list Pods in one namespace, and across all namespaces?
A: `kubectl get pods -n <namespace>` for one; `kubectl get pods -A` (or --all-namespaces) for all of them.

# Exercises

### Easy
Give an object three labels and two annotations, choosing which piece of information belongs in each.
Justify one label (something you would filter on) and one annotation (something you would not).

### Medium
Create two namespaces and a Deployment named `web` in each. Confirm they do not clash, then write a
single `kubectl get` command using a set-based selector to list matching Pods across both.

### Challenging
A teammate says "we put the payments service in its own namespace, so it is isolated." Explain what is
and is not true about that statement, and list the two objects you would add to actually control
access and traffic.

# Further Reading

- Kubernetes — *Labels and Selectors*: <https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/>
- Kubernetes — *Annotations*: <https://kubernetes.io/docs/concepts/overview/working-with-objects/annotations/>
- Kubernetes — *Namespaces*: <https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/>
- Kubernetes — *Recommended Labels*: <https://kubernetes.io/docs/concepts/overview/working-with-objects/common-labels/>
