---
slug: operators
title: "Operators"
topic: extending-kubernetes
kind: concept
summary: "Software that runs an app the way an expert would: the operator pattern, its reconcile loop, what a database operator does, and how to judge one."
goal: "Explain the operator pattern, trace one reconcile loop, list what a database operator automates, and evaluate an operator before installing it."
requires: [custom-resources, statefulsets, container-orchestration]
api: ["operator pattern", "reconcile loop", "OperatorHub.io"]
tags: [operators, controllers, databases, automation]
related: [custom-resources, statefulsets, metrics]
---
## Why you need it

> **Key idea:** some apps need **expertise**, not just "keep N copies running".

Lesson 11.4 ended with an honest list of what a StatefulSet doesn't do for the café's PostgreSQL: no
replication, no backups, no safe version upgrades. A database administrator knows how to do those. Kubernetes
doesn't.

The **operator pattern** puts that knowledge into software that runs in the cluster. The docs describe its aim
as capturing "the key aim of a human operator who is managing a service or set of services", someone with
"deep knowledge of how the system ought to behave, how to deploy it, and how to react if there are problems".

## The operator pattern

> **Key idea:** operator = **custom resource** + **controller** that knows the app.

The docs: operators "are clients of the Kubernetes API that act as controllers for a Custom Resource". You've
seen both halves:

- the **custom resource** (lesson 19.1) holds the desired state in the app's own terms: "a PostgreSQL cluster
  with three instances and nightly backups";
- the **controller** (lesson 1.1) watches those objects and makes reality match, using ordinary Kubernetes
  objects: StatefulSets, Services, Secrets, Jobs.

No changes to Kubernetes itself: the docs stress that operators extend the cluster's behaviour "without
modifying the code of Kubernetes itself". An operator usually runs as a Deployment in its own namespace.

## The reconcile loop

> **Key idea:** the same loop as every controller, with **app knowledge** inside.

```sequence
@steps
actor user: You | the café's team @amber
actor api: API server | stores objects @neutral
actor op: Operator | a controller in a Pod @primary
user -> api: apply: database cafe-db, 3 instances, nightly backups
= A custom object describes the result, in the database's own terms.
op -> api: watch: a database object changed
= The operator notices the new desired state.
note op: compare with what exists; plan the steps an expert would take
= For example: create a primary, then replicas that copy from it, in the right order.
op -> api: create StatefulSet, Services, Secrets, a CronJob for backups
= It acts only through the API server, with ordinary Kubernetes objects.
op -> api: update the object's status: 3 instances ready
= And reports back, so kubectl get shows the real state.
```

Then it keeps watching. If a Pod dies, a node is drained, or you change the object, the loop runs again: the
same reconciliation as lesson 1.1, with a database expert's decisions inside.

## What a database operator does

> **Key idea:** the hard **day-2** tasks become fields in a manifest.

The docs' example is an imaginary "SampleDB" operator. Adapted to the café, an operator would:

- **deploy** it on demand: claims for storage, a StatefulSet, a Job for initial setup;
- **take backups** on a schedule, using a Pod with the connection details from a Secret;
- **upgrade** it, including related changes such as schema migrations;
- **clean up**: on deletion, take a final snapshot, then remove the StatefulSet and volumes;
- and, for real database operators, run **replication and failover**: promote a replica when the primary is
  lost.

For PostgreSQL, several open-source operators exist (CloudNativePG is one widely used example). For the café,
the alternative is a **managed database** from a cloud provider (chapter 20), which does the same jobs outside
the cluster.

## Building and choosing operators

> **Key idea:** **install** an operator far more often than you **write** one.

The docs point to frameworks for writing operators, such as **kubebuilder** and the **Operator Framework**,
and to **OperatorHub.io** for ready-made ones. Writing one means programming a controller, usually in Go; it
pays off when you run the same complex app many times.

Before installing someone else's, check what you're trusting it with:

- **Maintenance**: recent releases, support for your Kubernetes version (chapter 20).
- **Permissions**: an operator usually asks for a ClusterRole (lesson 14.2). Read what it may do.
- **Day-2 coverage**: backups, restores, upgrades, failover, documented and tested.
- **Observability**: does it expose metrics and conditions you can alert on (chapter 18)?
- **An exit**: can you get your data out if you stop using it?

> **You might think:** an operator makes running a database on Kubernetes easy.
>
> **Actually:** it automates the steps; it doesn't remove the need to understand them. When it fails at 3 a.m.,
> someone still has to know how PostgreSQL recovers.

## Common mistakes

- **Writing an operator for one app installed once.** A Helm chart or Kustomize overlay is enough.
- **Installing without reading its permissions.** Operators often get wide access to the cluster.
- **Changing what the operator manages by hand.** It reconciles your changes away; change its custom object.
- **Never testing a restore.** A backup feature only counts once you've restored from it.

## Recap

- The operator pattern encodes an expert's knowledge of an app in software running in the cluster.
- An operator is a controller for custom resources; it acts through ordinary Kubernetes objects.
- Its reconcile loop compares desired and current state and takes app-specific steps.
- Database operators automate deployment, backups, upgrades, cleanup, replication and failover.
- Frameworks: kubebuilder, Operator Framework; catalogue: OperatorHub.io. Judge before you install.

**You now know how Kubernetes learns to run complex apps.** Next, chapter 20 looks at running clusters
themselves, starting with lesson 20.1: managed Kubernetes.
