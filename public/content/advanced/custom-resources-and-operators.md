---
id: lesson-23
slug: custom-resources-and-operators
title: "Custom Resources and Operators"
level: advanced
order: 23
duration: 20
tags:
  - crd
  - custom-resources
  - operators
  - controllers
  - extensibility
summary: "How to extend Kubernetes with your own object types — CustomResourceDefinitions that teach the API a new kind, the Custom Resources you then create like built-in objects, and the Operator pattern that pairs a CRD with a custom controller so a reconcile loop actually manages your application's day-to-day operations."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain how a **CustomResourceDefinition (CRD)** adds a new kind to the API.
- Distinguish a **CRD** from a **Custom Resource (CR)** instance.
- Explain why a CR alone does nothing without a **controller**.
- Define the **Operator pattern** and what it automates.
- Recognise well-known Operators and when to build vs. adopt one.

# Why It Matters

Kubernetes' built-in objects (Pods, Deployments, Services…) cover generic workloads, but real platforms
need to manage *specific* things — a database cluster, a certificate, a message broker — with their own
fields and their own operational logic. Rather than bolting on external tools, Kubernetes lets you
**extend the API itself** and reuse its reconcile-loop machinery. This is how the ecosystem's most
powerful tools (cert-manager, database operators, Prometheus Operator) work, and understanding it lets
you read, use, and even build them.

# Concept Explanation

### Extending the API with a CRD

A **CustomResourceDefinition (CRD)** teaches the Kubernetes API a **new kind** of object. Once you apply
a CRD, the API server accepts objects of that kind, stores them in etcd, validates them against a
schema, and serves them through the normal API — so `kubectl get`, `apply`, `describe`, and RBAC all
work on your new type exactly like built-in ones.

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: widgets.example.com        # <plural>.<group>
spec:
  group: example.com
  names:
    kind: Widget
    plural: widgets
  scope: Namespaced
  versions:
    - name: v1
      served: true
      storage: true
      schema:                       # validate the fields users may set
        openAPIV3Schema:
          type: object
          properties:
            spec:
              type: object
              properties:
                size: { type: integer }
```

### A Custom Resource (CR)

With that CRD applied, you can create **Custom Resources** — instances of the new kind — just like any
object:

```yaml
apiVersion: example.com/v1
kind: Widget
metadata:
  name: my-widget
spec:
  size: 3
```

```bash
kubectl apply -f widget.yaml
kubectl get widgets          # works like get pods — it's a first-class API object now
```

### A CR alone does nothing

Here is the key insight: **a Custom Resource is just data**. Creating a `Widget` stores a `Widget`
object in etcd — and **nothing happens**, because no built-in controller knows what a `Widget` is. To
make a CR *do* something, you need a **controller** watching for that kind and taking action. The CRD
adds the *noun*; a controller supplies the *verb*.

### The Operator pattern

An **Operator** is a **custom controller** (usually packaged with its CRDs) that encodes the
**operational knowledge** for managing a specific application — using the **same reconcile loop** you
met in Lesson 1: it **watches** its Custom Resources, compares desired to actual state, and **acts** to
close the gap.

The point of an Operator is to automate the **day-2 operations** a human expert would otherwise do by
hand: provisioning, configuration, upgrades, backups, failover, scaling. You declare *what* you want
("a 3-node Postgres cluster with nightly backups") as a Custom Resource, and the Operator does the
*how*.

```text
   You:  kubectl apply -f postgres-cluster.yaml   (a Custom Resource: kind PostgresCluster)
          │
   Operator (custom controller) watches PostgresCluster objects:
          reconcile → create StatefulSet + Services + Secrets + backup CronJob → observe → repeat
          on failover/upgrade → take the expert action automatically
```

### Adopt or build?

Most teams **adopt** existing Operators rather than build them. Well-known examples:

- **cert-manager** — a `Certificate` CRD; issues and auto-renews TLS certificates.
- **Prometheus Operator** — `Prometheus`/`ServiceMonitor` CRDs; manages monitoring.
- **Database operators** — manage clustered databases (provisioning, failover, backups).

Building your own is worth it when you have genuinely custom operational logic to automate; otherwise a
mature community Operator saves enormous effort. (CRDs + controllers are the common path; Kubernetes
also supports other extension points like admission webhooks and API aggregation, beyond this lesson.)

# Key Terminology

- **CustomResourceDefinition (CRD)** — defines a new kind of object in the API.
- **Custom Resource (CR)** — an instance of a CRD's kind; behaves like a built-in object.
- **Controller** — a program running a reconcile loop for a kind; supplies the behaviour.
- **Operator** — a custom controller (+ CRDs) encoding an app's operational knowledge.
- **Reconcile loop** — watch → compare desired vs. actual → act, the same pattern as built-in
  controllers.
- **Day-2 operations** — ongoing tasks (upgrades, backups, failover) an Operator automates.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Managing a complex app | Manual manifests + runbooks | An Operator | An Operator automates day-2 ops for complex stateful apps; manual is fine for simple, static ones. |
| Getting an Operator | Adopt a community one | Build your own | Adopt a mature Operator when one exists; build only for genuinely custom operational logic. |
| Extending the API | CRD + controller | Admission webhook / API aggregation | CRD + controller for new declarative objects; webhooks for validation/mutation; aggregation for advanced APIs. |
| A CR with no controller | Fine (just config) | Add a controller | If you only need data storage/validation, a CRD alone works; to make it *act*, you need a controller. |

# Worked Example

Trace how an Operator turns a simple Custom Resource into real infrastructure:

```text
1. Install the database Operator (its CRDs + controller Deployment).
2. Apply a Custom Resource:
     kind: PostgresCluster, spec: { replicas: 3, backups: nightly }
3. The Operator's controller reconciles:
     • creates a StatefulSet (3 members) + headless Service   (Lesson 16)
     • creates Secrets for credentials                        (Lesson 10)
     • creates a CronJob for nightly backups                  (Lesson 19)
4. A member fails → the Operator detects it and performs failover automatically.
5. You edit the CR to replicas: 5 → the Operator scales the cluster and reconfigures it.

You declared WHAT (a 3-then-5-node backed-up cluster); the Operator did the HOW.
```

Without the Operator, the `PostgresCluster` object would just sit in etcd, inert — the controller is
what makes it real.

# Real World Analogy

A CRD is like **teaching your team a new word**. Add "*PostgresCluster*" to the vocabulary and now
anyone can write it on a request form (a Custom Resource) and the front office will accept and file it.
But a word on a form builds nothing by itself. An **Operator** is the **specialist you hire who knows
that word's runbook** — a database expert who watches for "*PostgresCluster*" requests and actually
provisions the servers, sets up replication, takes nightly backups, and handles a failover at 3 a.m.
The CRD gives you the *noun* to ask for the thing; the Operator is the *expert* who reliably delivers
and maintains it, following the exact routine a seasoned engineer would.

# Examples

## Example 1 — Basic: a CRD makes a new kind first-class

You apply a `Widget` CRD, then `kubectl get widgets`, `kubectl apply` a Widget, and set RBAC on
`widgets` — all the standard tooling works because the API now knows the kind.

**Why this works:** a CRD registers the kind with the API server, so Custom Resources get the same
storage, validation, and tooling as built-in objects.

## Example 2 — Real-world: cert-manager as an Operator

A team installs cert-manager. They create a `Certificate` Custom Resource; cert-manager's controller
obtains the TLS cert, stores it in a Secret, and renews it before expiry — automatically.

**Why this works:** the Operator pattern encodes the certificate-management runbook into a controller
that reconciles `Certificate` CRs, turning a manual chore into declarative automation.

## Example 3 — Pitfall: a CRD with no controller

A team defines a CRD and creates Custom Resources expecting things to happen — but they never deployed
a controller. The CRs sit in etcd doing nothing, and they cannot understand why.

**Why this bites:** a CRD adds a data type, not behaviour. Something must *watch and act* on the CRs; a
CRD alone is inert.

# Common Mistakes

- **Expecting a Custom Resource to act on its own** — it is just data until a controller reconciles it.
- **Building an Operator when a mature one exists** — adopt community Operators for common systems.
- **Skipping the CRD schema**, allowing invalid Custom Resources the controller cannot handle.
- **Confusing a CRD with a CR** — the CRD defines the kind; the CR is an instance of it.

# Best Practices

- Use CRDs to model **declarative** custom objects; give them a **validation schema**.
- Pair a CRD with a **controller/Operator** when the object should *do* something.
- **Adopt** proven Operators (cert-manager, database operators, Prometheus Operator) before building.
- Apply the same reconcile mindset: declare **desired state** in the CR and let the Operator converge.

# Summary

- A **CRD** teaches the API a **new kind**; **Custom Resources** are instances that behave like built-in
  objects (get/apply/RBAC all work).
- A **CR alone is just data** — it does nothing until a **controller** watches and acts on it.
- An **Operator** is a **custom controller (+ CRDs)** that encodes an app's operational knowledge, using
  the standard **reconcile loop** to automate day-2 operations (provisioning, backups, upgrades,
  failover).
- You declare **what** you want in a CR; the Operator does the **how**.
- Most teams **adopt** mature Operators (cert-manager, database/Prometheus Operators) rather than build
  their own.

# Flash Cards

Q: What does a CustomResourceDefinition (CRD) do?
A: It teaches the Kubernetes API a new kind of object. Once applied, the API accepts, stores, and serves Custom Resources of that kind, and kubectl and RBAC treat them like built-in objects.

Q: What is the difference between a CRD and a Custom Resource?
A: The CRD defines the new kind (the type); a Custom Resource is an instance of that kind, like a Deployment object is an instance of the Deployment kind.

Q: Why does creating a Custom Resource often do nothing?
A: A CR is just data stored in etcd. Nothing acts on it until a controller watches that kind and reconciles it. The CRD adds the noun; a controller supplies the verb.

Q: What is an Operator?
A: A custom controller (usually with its own CRDs) that encodes an application's operational knowledge, using the reconcile loop to automate day-2 tasks like provisioning, upgrades, backups, and failover.

Q: Give an example of a well-known Operator and what it manages.
A: cert-manager manages TLS certificates via a Certificate CRD (issuing and auto-renewing them). Others include the Prometheus Operator and various database operators.

Q: When should you build your own Operator versus adopt one?
A: Adopt a mature community Operator when one exists for your system; build your own only when you have genuinely custom operational logic to automate.

# Exercises

### Easy
Write a minimal Custom Resource for a hypothetical `Widget` kind in group `example.com/v1` with a
`spec.size`. Explain in one sentence why applying it might have no effect.

### Medium
Explain the division of labour between a CRD and a controller for a `Backup` custom resource: what the
CRD provides, and what the controller must do when a `Backup` is created.

### Challenging
You need to run a clustered database with automated failover and nightly backups. Argue for using an
existing Operator over hand-written manifests: what the Operator automates, which built-in objects it
would create for you, and one risk of building your own instead.

# Further Reading

- Kubernetes — *Custom Resources*: <https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/>
- Kubernetes — *Operator pattern*: <https://kubernetes.io/docs/concepts/extend-kubernetes/operator/>
- Kubernetes — *Extend the Kubernetes API with CustomResourceDefinitions*: <https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/>
- Kubernetes — *Extending Kubernetes*: <https://kubernetes.io/docs/concepts/extend-kubernetes/>
