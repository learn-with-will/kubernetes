---
id: lesson-06
slug: yaml-and-manifests
title: "YAML and Manifests"
level: beginner
order: 6
duration: 18
tags:
  - yaml
  - manifests
  - declarative
  - api-version
  - spec
summary: "The language of Kubernetes configuration — YAML: its maps, lists, and indentation rules, the four top-level fields every Kubernetes object has (apiVersion, kind, metadata, spec), how status is filled in by the system, how to combine objects in one file, and the YAML gotchas that trip up beginners."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Read and write basic **YAML**: maps, lists, nesting, and strings.
- Explain the **four top-level fields** of a Kubernetes object and what each is for.
- Choose the right **apiVersion** and **kind** for common objects.
- Combine multiple objects in **one file** and apply them.
- Avoid the classic **YAML pitfalls** (tabs, indentation, unquoted values).

# Why It Matters

Kubernetes is configured almost entirely with **YAML manifests**. Every Pod, Deployment, Service, and
Secret you create is a YAML document you `apply`. Being comfortable with YAML — and knowing the shape
every Kubernetes object shares — means you can read any example, adapt it, and debug it. A single
mis-indented line is one of the most common (and most confusing) beginner errors, so a little
precision here saves a lot of frustration later.

# Concept Explanation

### YAML in five minutes

**YAML** ("YAML Ain't Markup Language") is a human-readable format for structured data. Three building
blocks cover almost everything:

```yaml
# 1. Maps: key–value pairs (a colon and a space)
name: web
replicas: 3

# 2. Lists: items starting with "- "
ports:
  - 80
  - 443

# 3. Nesting: deeper structure by INDENTATION (spaces, never tabs)
metadata:
  name: web
  labels:
    app: web        # this map is nested under labels, under metadata
```

Rules that matter:

- **Indent with spaces, never tabs.** Tabs are invalid YAML and cause cryptic errors. Two spaces per
  level is the convention.
- Strings usually need **no quotes**, but quote a value to keep it a string when it looks like
  something else (see pitfalls) or contains special characters.
- **`#`** starts a comment.

### The four top-level fields

Every Kubernetes object you write shares the same skeleton:

```yaml
apiVersion: apps/v1     # 1. which API group + version this kind lives in
kind: Deployment        # 2. what kind of object this is
metadata:               # 3. identifying data: name, namespace, labels, annotations
  name: web
spec:                   # 4. the DESIRED STATE — what you want (fields depend on the kind)
  replicas: 3
  # ...
```

- **apiVersion** — the API group and version the object belongs to (below).
- **kind** — the type of object (`Pod`, `Deployment`, `Service`, …).
- **metadata** — identity: at minimum a **name**, plus optional **namespace**, **labels**, and
  **annotations** (Lesson 9).
- **spec** — the **desired state**: the fields that describe what you want. Its shape depends on the
  kind.

There is a fifth field, **status**, but **you never write it** — the system fills it in with the
*actual* observed state. The controllers you met in Lesson 1 work to make `status` match your `spec`.

### Choosing apiVersion and kind

The `apiVersion` depends on the object. As of writing, these stable pairings are safe to rely on:

| Object | apiVersion | kind |
| ------ | ---------- | ---- |
| Pod, Service, ConfigMap, Secret, Namespace | `v1` | `Pod` / `Service` / … |
| Deployment, ReplicaSet, StatefulSet, DaemonSet | `apps/v1` | `Deployment` / … |
| Job, CronJob | `batch/v1` | `Job` / `CronJob` |
| Ingress, NetworkPolicy | `networking.k8s.io/v1` | `Ingress` / `NetworkPolicy` |
| HorizontalPodAutoscaler | `autoscaling/v2` | `HorizontalPodAutoscaler` |

Not sure which fields a kind supports? Ask the cluster: `kubectl explain deployment.spec` documents
every field, no web search needed.

### Many objects, one file

You can put several objects in one file, separated by a line with three dashes (`---`). This is handy
for keeping an app's Deployment and Service together:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  # ...
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web
  ports:
    - port: 80
```

`kubectl apply -f app.yaml` applies **both**. `apply` creates what is missing and updates what
changed, and re-running it is safe (idempotent) — the declarative model from Lesson 5.

### YAML pitfalls that bite beginners

- **Tabs.** A single tab makes the file invalid. Configure your editor to insert spaces.
- **The "Norway problem".** Some bare words are read as booleans, so a country code `NO` can become
  `false`. Quote such values: `country: "NO"`.
- **Numbers vs. strings.** An image tag or version like `1.10` should often be quoted (`"1.10"`) so it
  is not treated as the number `1.1`. Kubernetes requires many fields to be strings.
- **Indentation drift.** Misaligning a key by one space silently changes its parent, so a field ends
  up in the wrong place. `kubectl apply --dry-run=server -f file.yaml` validates before you commit.

# Key Terminology

- **YAML** — a human-readable data format used for Kubernetes manifests.
- **Manifest** — a YAML (or JSON) file describing one or more Kubernetes objects.
- **apiVersion** — the API group and version an object belongs to (e.g. `apps/v1`).
- **kind** — the type of object (Pod, Deployment, Service, …).
- **metadata** — identifying fields: name, namespace, labels, annotations.
- **spec** — the desired-state section you write.
- **status** — the observed-state section the system writes; you never set it.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| File format | YAML | JSON | Kubernetes accepts both; humans write YAML (comments, less punctuation), tools often emit JSON. |
| File organisation | One object per file | Many objects per file (`---`) | Group tightly-related objects (Deployment + Service) in one file; split unrelated ones for clarity. |
| Discovering fields | Copy from examples | `kubectl explain` | Examples get you started; `explain` is authoritative and matches your cluster's version. |

# Worked Example

Read this manifest and name each part before applying it:

```yaml
apiVersion: v1          # → core group, version v1
kind: ConfigMap         # → the object type
metadata:               # → identity
  name: app-config      #     its name
  labels:
    app: web            #     a label
data:                   # → this kind's spec-like body (a map of config keys)
  GREETING: "hello"
  LOG_LEVEL: "info"
```

```bash
kubectl apply -f app-config.yaml     # create/update it
kubectl get configmap app-config -o yaml   # read it back (note the added status/metadata)
```

When you read it back, the cluster has added fields (like `metadata.uid` and timestamps) — proof that
you write the *spec* and the system manages the rest.

# Real World Analogy

A manifest is a **building permit application**. The **apiVersion** and **kind** say *which form* you
are filing ("Form apps/v1: Deployment"). The **metadata** is the applicant block — the name and labels
that identify the request. The **spec** is where you fill in *what you want built* — three storeys,
this footprint, these materials. You never fill in the **status** box: that is stamped by the city
office as work progresses ("approved", "under construction", "complete"). And just as a form rejected
for a stray mark in the wrong box, a manifest with one mis-indented line lands its field in the wrong
place — which is why precision matters.

# Examples

## Example 1 — Basic: the shared skeleton

Whether it is a Pod, a Service, or a Secret, the top of the file always has `apiVersion`, `kind`, and
`metadata`. Once you recognise this skeleton, every example on the internet becomes readable.

**Why this works:** Kubernetes objects share a common shape, so learning it once unlocks all of them.

## Example 2 — Real-world: Deployment and Service in one file

A team keeps each app's Deployment and Service in a single `app.yaml` separated by `---`. One
`kubectl apply -f app.yaml` sets up both, and the file lives in Git as the reviewable source of truth.

**Why this works:** the `---` separator lets related objects travel together, and `apply` handles them
as a set.

## Example 3 — Pitfall: the unquoted version tag

A manifest sets `image: myapp:1.10`. YAML parses the fragment fine here, but a field written as a bare
`version: 1.10` elsewhere becomes the number `1.1`, and the object is rejected or behaves oddly. The
fix is `version: "1.10"`.

**Why this bites:** YAML infers types from bare values, so numbers-that-should-be-strings silently
change meaning. Quote them.

# Common Mistakes

- **Using tabs** for indentation — always spaces.
- **Forgetting `apiVersion` or `kind`** — the object cannot be identified without both.
- **Writing a `status` block** — that section is managed by the system, not you.
- **Leaving risky values unquoted** — quote things like `"NO"`, `"1.10"`, or values with special
  characters.

# Best Practices

- Indent with **two spaces**; let your editor show whitespace and reject tabs.
- Keep manifests in **version control** and change the cluster by editing the file, then `apply`.
- Use **`kubectl explain`** to find fields and **`--dry-run=server`** to validate before applying.
- Group **tightly-related** objects in one file with `---`; split unrelated ones.

# Summary

- **YAML** uses **maps**, **lists**, and **indentation** (spaces, never tabs) to describe structured
  data.
- Every Kubernetes object has **apiVersion**, **kind**, **metadata**, and **spec** (the desired state);
  **status** is written by the system, not you.
- Pick the right **apiVersion/kind** (e.g. `apps/v1`/`Deployment`); use **`kubectl explain`** to
  discover fields.
- Combine objects in one file with **`---`**, and apply the set with **`kubectl apply -f`**.
- Watch for YAML gotchas: **tabs**, **indentation drift**, and **unquoted values** that change type.

# Flash Cards

Q: What are the four top-level fields of a Kubernetes object, and which one do you not write?
A: apiVersion, kind, metadata, and spec — you write these. status is the fifth field, but the system writes it (the observed state); you never set it.

Q: What do apiVersion and kind together tell Kubernetes?
A: Which API group and version the object belongs to, and what type of object it is — for example apps/v1 + Deployment.

Q: Why must you indent YAML with spaces and never tabs?
A: Tabs are invalid in YAML and cause cryptic parse errors. Two spaces per nesting level is the convention.

Q: How do you put multiple objects in a single manifest file?
A: Separate them with a line containing three dashes (---). kubectl apply -f then applies all of them.

Q: What is the "Norway problem" in YAML?
A: Some bare words are parsed as booleans, so a value like NO becomes false. Quote such values ("NO") to keep them as strings.

Q: How can you discover which fields a given kind supports?
A: Run kubectl explain, e.g. `kubectl explain deployment.spec` — it documents every field and matches your cluster's version.

# Exercises

### Easy
Write a valid YAML map with a nested map and a list (for example, a person with a name and a list of
hobbies). Then rewrite one line using a tab instead of spaces and note that it would be rejected.

### Medium
Take the ConfigMap from the Worked Example and add a second data key and a label. Apply it (or
validate with `--dry-run=server`) and then read it back with `-o yaml`; list two fields the system
added that you did not write.

### Challenging
Find any Deployment example online. Identify its apiVersion, kind, metadata, and spec, then use
`kubectl explain deployment.spec.replicas` (and one other field) to confirm what each does — without
searching the web.

# Further Reading

- Kubernetes — *Managing Objects (Understanding Kubernetes Objects)*: <https://kubernetes.io/docs/concepts/overview/working-with-objects/>
- Kubernetes — *Declarative Management of Objects Using Configuration Files*: <https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/>
- Kubernetes — *kubectl explain*: <https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#explain>
- Kubernetes — *API Overview / API groups*: <https://kubernetes.io/docs/reference/using-api/>
