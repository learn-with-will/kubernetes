---
id: lesson-04
slug: pods
title: "Pods: The Smallest Deployable Unit"
level: beginner
order: 4
duration: 18
tags:
  - pods
  - containers
  - sidecar
  - networking
  - lifecycle
summary: "The Pod — the smallest thing you deploy in Kubernetes: a group of one or more containers that share a network identity and storage, why most Pods run a single container, the sidecar and init-container patterns, the Pod lifecycle, and why Pods are ephemeral and managed by controllers rather than created by hand."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Define a **Pod** and explain why it, not the container, is the smallest deployable unit.
- Describe what containers in a Pod **share** (network and storage) and what they do not.
- Explain when a Pod has **multiple containers** (sidecar, init containers) and when it has one.
- Read a **Pod manifest** and the **lifecycle phases** a Pod goes through.
- Explain why Pods are **ephemeral** and why you use a controller instead of bare Pods.

# Why It Matters

Everything you run on Kubernetes runs **inside a Pod** — Deployments, Jobs, StatefulSets all
ultimately create Pods. If you understand Pods deeply, the higher-level objects become easy, because
they are just different ways of managing Pods. Misunderstanding Pods (for example, expecting a
hand-created Pod to heal itself) is one of the most common beginner traps, and this lesson removes it.

# Concept Explanation

### What a Pod is

A **Pod** is the **smallest deployable unit** in Kubernetes: a group of **one or more containers**
that are always **co-located** (on the same node), **co-scheduled**, and run in a **shared context**.
You do not deploy a container directly; you deploy a Pod that wraps it. Most of the time a Pod holds a
**single container**, and it is fine to think "Pod ≈ one running instance of my app" — but the extra
capacity for more containers matters for the patterns below.

### What containers in a Pod share

Containers in the same Pod share:

- **The network namespace** — the Pod has **one IP address**, and its containers reach each other over
  **`localhost`** and share the same port space. (So two containers in one Pod cannot both listen on
  port 8080.)
- **Storage volumes** — volumes defined on the Pod can be **mounted into multiple containers**, letting
  them share files (Lesson 11).

They do **not** share a filesystem root or process space by default — each container still has its own
image and root filesystem. Think "same apartment, separate rooms."

### One container or many?

- **Single-container Pod** — the common case. One app, one container, one Pod.
- **Sidecar container** — a helper that runs **alongside** the main container in the same Pod to extend
  it: shipping logs, proxying network traffic, or syncing files. It shares the Pod's network and
  volumes, which is exactly why it lives in the same Pod.
- **Init container** — a container that runs **to completion before** the app containers start, used
  for setup like waiting for a dependency or preparing a volume. Init containers run **in order**, one
  at a time.

The rule of thumb: put containers in the **same** Pod only when they are **tightly coupled** and must
share network/storage and lifecycle. Otherwise, use **separate** Pods so they can scale and be
scheduled independently.

### A Pod manifest

Here is a minimal Pod, written declaratively as YAML (Lesson 6 covers YAML in depth):

```yaml
apiVersion: v1          # Pods are in the core group, version v1
kind: Pod
metadata:
  name: web
  labels:
    app: web            # labels are how other objects will select this Pod (Lesson 9)
spec:
  containers:
    - name: web
      image: nginx:1.27 # a pinned image (Lesson 2)
      ports:
        - containerPort: 80
```

```bash
kubectl apply -f web-pod.yaml   # create it
kubectl get pods                # list Pods and their status
kubectl describe pod web        # detailed events and state
kubectl logs web                # the container's logs
kubectl delete pod web          # remove it (it will NOT come back on its own)
```

### The Pod lifecycle

A Pod moves through **phases**:

- **Pending** — accepted by the cluster but not yet running (e.g. waiting to be scheduled or for an
  image to pull).
- **Running** — bound to a node with at least one container running.
- **Succeeded** — all containers finished successfully and will not restart.
- **Failed** — all containers terminated and at least one failed.
- **Unknown** — the Pod's state could not be obtained (often a node problem).

Whether a stopped container restarts is governed by the Pod's **`restartPolicy`** (`Always`,
`OnFailure`, or `Never`). Restarting happens **in place**, on the same node, by the kubelet.

### Pods are ephemeral

This is the crucial point: **Pods are mortal**. A Pod is never *moved* or *resurrected*. If a Pod is
deleted, or the node it runs on dies, that Pod is **gone** — and if you created it by hand, nothing
brings it back. A replacement is a **brand-new Pod with a new name and a new IP**.

Because of this, you almost never create bare Pods for real workloads. You create a **controller**
(most often a **Deployment**, Lesson 7) that *manages* Pods for you — recreating them when they die
and keeping the number you asked for. A bare Pod is fine for a quick test, not for something that must
stay up.

# Key Terminology

- **Pod** — the smallest deployable unit: one or more co-located, co-scheduled containers sharing
  network and storage.
- **Sidecar** — a helper container in the same Pod that extends the main container.
- **Init container** — a container that runs to completion before the app containers start.
- **restartPolicy** — the rule (`Always`/`OnFailure`/`Never`) for restarting a Pod's containers.
- **Phase** — the high-level Pod state: Pending, Running, Succeeded, Failed, Unknown.
- **Ephemeral** — Pods are not moved or resurrected; a replacement is a new Pod with a new identity.
- **Controller** — an object (like a Deployment) that manages Pods so they self-heal.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| How many containers per Pod | One | Multiple (sidecar/init) | One by default; use multiple only when they are tightly coupled and must share network/storage/lifecycle. |
| How to run a workload | Bare Pod | Deployment (or other controller) | Bare Pods do not self-heal — use a controller for anything real; a bare Pod is only for quick experiments. |
| Coupling two services | Same Pod | Separate Pods | Same Pod only if truly inseparable; separate Pods let each scale and schedule on its own. |

# Worked Example

You deploy a bare Pod and learn the hard way why controllers exist:

```text
kubectl apply -f web-pod.yaml       →  Pod "web" is Running on node-1  (IP 10.1.2.3)
# node-1 is drained for maintenance
                                    →  Pod "web" is deleted with the node
kubectl get pods                    →  no Pods!  Nothing recreated it.

# Now do it the right way, with a Deployment (Lesson 7):
kubectl apply -f web-deploy.yaml    →  Deployment keeps 1 Pod running
# node-1 drained again
                                    →  a NEW Pod "web-xyz" appears on node-2 (new name, new IP)
```

The bare Pod vanished; the Deployment's controller noticed the gap and created a replacement — with a
new identity, which is why we need Services (Lesson 8) to provide a stable address.

# Real World Analogy

A Pod is like a **shared apartment**. The apartment has **one street address** (the Pod's IP), a
**shared kitchen and utilities** (shared volumes and network), and one or more **roommates**, each in
their own room (the containers). Roommates can shout to each other across the apartment (`localhost`)
and use the same fridge (a shared volume). But if the building is demolished (the Pod is deleted), the
roommates do not teleport to a new building — a **property manager** (a Deployment) has to lease a
*new* apartment, at a *new* address, and move new roommates in. That is why a hand-placed Pod, with no
manager, simply disappears.

# Examples

## Example 1 — Basic: a single-container Pod

You run one `nginx` container in a Pod. `kubectl get pods` shows it `Running`. This is the everyday
case: one app equals one container equals one Pod.

**Why this works:** the Pod is a thin wrapper around your container that gives it an identity, an IP,
and a place in the cluster.

## Example 2 — Real-world: a logging sidecar

A web app writes logs to a file. You add a **sidecar** container in the same Pod that reads that file
(from a shared volume) and ships the logs elsewhere. Both containers share the Pod's volume and
network, so the sidecar can read the files and reach the app on `localhost`.

**Why this works:** the two containers are tightly coupled and must share storage and lifecycle, which
is exactly what a single Pod provides.

## Example 3 — Pitfall: expecting a bare Pod to heal

An engineer creates a bare Pod for a service. A node reboots, the Pod is gone, and the service is
down — nothing recreates it. They assumed Pods self-heal.

**Why this bites:** self-healing comes from **controllers**, not from Pods. A bare Pod has no manager,
so when it dies it stays dead.

# Common Mistakes

- **Creating bare Pods for real workloads.** Use a Deployment (or other controller) so Pods self-heal.
- **Expecting a Pod to keep its IP or name.** A replacement is a new Pod with a new identity — never
  hard-code a Pod IP.
- **Cramming unrelated containers into one Pod.** They should share a Pod only if tightly coupled;
  otherwise use separate Pods.
- **Two containers in a Pod fighting over a port.** They share the network namespace, so they cannot
  both bind the same port.

# Best Practices

- Run real workloads through a **controller** (Deployment/StatefulSet/Job), not bare Pods.
- Keep Pods **single-container** unless a sidecar/init container is genuinely needed.
- Give Pods **labels** so Services and controllers can select them (Lesson 9).
- Treat a Pod as **cattle, not a pet**: assume it can be replaced at any moment, and store nothing
  important only inside it.

# Summary

- A **Pod** is the smallest deployable unit: one or more **co-located, co-scheduled** containers that
  **share one IP/network and storage volumes**.
- Most Pods run **one container**; extra containers are **sidecars** (helpers) or **init containers**
  (run-before-start setup).
- A Pod moves through phases (**Pending → Running → Succeeded/Failed**) and restarts containers per its
  **restartPolicy**.
- Pods are **ephemeral**: deleted or lost Pods are **not** resurrected, and replacements have **new
  identities**.
- Use a **controller** (usually a Deployment) so Pods self-heal — bare Pods are for quick tests only.

# Flash Cards

Q: What is a Pod, and why is it the smallest deployable unit rather than a container?
A: A Pod is a group of one or more co-located, co-scheduled containers sharing a network identity and storage. You deploy Pods, not containers directly, so the Pod is the smallest unit.

Q: What do containers in the same Pod share?
A: The network namespace (one IP, reachable on localhost, shared port space) and any storage volumes defined on the Pod. They keep separate root filesystems.

Q: What is a sidecar container?
A: A helper container that runs alongside the main container in the same Pod to extend it (e.g. shipping logs or proxying traffic), sharing the Pod's network and volumes.

Q: What is an init container?
A: A container that runs to completion, in order, before the app containers start — used for setup like waiting on a dependency or preparing a volume.

Q: Why are Pods called ephemeral?
A: A Pod is never moved or resurrected; if it is deleted or its node dies, it is gone. A replacement is a brand-new Pod with a new name and IP.

Q: Why use a Deployment instead of creating a bare Pod?
A: A bare Pod does not self-heal — if it dies, nothing recreates it. A Deployment's controller keeps the desired number of Pods running, recreating them as needed.

# Exercises

### Easy
Write a minimal Pod manifest for an image of your choice, giving it a name, one label, and one
container port. Then list the four `kubectl` commands you would use to create it, see its status, read
its logs, and delete it.

### Medium
Describe a realistic case for a two-container Pod (one main + one sidecar). State what the sidecar
does and exactly what it needs to share with the main container (network, a volume, or both), and why
that forces them into the same Pod.

### Challenging
Explain, with a concrete failure scenario, why hard-coding a Pod's IP address in another service is a
bug. Then describe what Kubernetes object you would use instead to get a stable address (foreshadowing
Lesson 8).

# Further Reading

- Kubernetes — *Pods*: <https://kubernetes.io/docs/concepts/workloads/pods/>
- Kubernetes — *Pod Lifecycle*: <https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/>
- Kubernetes — *Init Containers*: <https://kubernetes.io/docs/concepts/workloads/pods/init-containers/>
- Kubernetes — *Sidecar Containers*: <https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/>
