---
id: lesson-03
slug: kubernetes-architecture
title: "Kubernetes Architecture"
level: beginner
order: 3
duration: 20
tags:
  - architecture
  - control-plane
  - nodes
  - etcd
  - kubelet
summary: "How a Kubernetes cluster is built — the control-plane components (API server, etcd, scheduler, controller manager) that make decisions and store state, and the node components (kubelet, kube-proxy, container runtime) that run your workloads — and how they cooperate through the API server."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Name the **control-plane** components and say what each one does.
- Name the **node** components and say what each one does.
- Explain why the **API server** is the hub that everything talks through.
- Explain the role of **etcd** as the cluster's source of truth.
- Trace what happens, component by component, when you create a workload.

# Why It Matters

When something goes wrong — a Pod stuck "Pending", a node that will not accept work, a command that
hangs — you debug far faster if you know *which component* is responsible. Architecture is not
trivia: it is the mental model that turns confusing symptoms into obvious causes. It also cements the
desired-state idea from Lesson 1 by showing the parts that actually do the reconciling.

# Concept Explanation

### The two planes

A cluster is split into a **control plane** (the brain — makes global decisions and stores state) and
a set of **worker nodes** (the muscle — run your containers). In production the control plane usually
runs on its own dedicated machines for reliability; on a laptop cluster it all runs together.

```text
        CONTROL PLANE (the brain)                     WORKER NODES (run your Pods)
  ┌───────────────────────────────────┐        ┌────────────────┐  ┌────────────────┐
  │  kube-apiserver  ◀── everything    │        │ kubelet        │  │ kubelet        │
  │       │           talks here       │◀──────▶│ kube-proxy     │  │ kube-proxy     │
  │       ▼                            │        │ runtime → Pods │  │ runtime → Pods │
  │     etcd (state)                   │        └────────────────┘  └────────────────┘
  │  kube-scheduler                    │                 ▲                   ▲
  │  kube-controller-manager           │                 └── run the work ───┘
  └───────────────────────────────────┘
        ▲
        │  kubectl / you
```

### Control-plane components

- **kube-apiserver** — the **front door** of the control plane. It exposes the Kubernetes **API** over
  HTTPS, validates requests, and is the **only** component that reads and writes **etcd**. Everything
  else — `kubectl`, controllers, the scheduler, kubelets — talks to the cluster **through the API
  server**. It is the hub of the wheel.
- **etcd** — a consistent, highly available **key-value store** that is the cluster's **source of
  truth**: every object (desired state *and* recorded status) lives here. If etcd is lost and not
  backed up, the cluster's memory is gone — which is why etcd backups matter.
- **kube-scheduler** — watches for **newly created Pods that have no node assigned** and picks a node
  for each, based on resource **requests**, constraints, affinity/anti-affinity, and taints
  (Lessons 9 and 13). It decides *where*; it does not start the container itself.
- **kube-controller-manager** — runs the **controllers**: the reconciliation loops from Lesson 1 (the
  Node controller, the ReplicaSet controller, the Job controller, and many more), bundled into one
  process.
- **cloud-controller-manager** (only on cloud clusters) — integrates with a cloud provider's API for
  things like load balancers and node lifecycle, keeping cloud-specific code out of the core.

### Node components

Every worker node runs:

- **kubelet** — the node's **agent**. It watches the API server for Pods assigned to its node, then
  tells the **container runtime** to pull images and run containers, and reports their health back. If
  a container in a Pod dies, the kubelet restarts it according to the Pod's restart policy.
- **kube-proxy** — maintains the **network rules** on the node that make **Services** work (Lesson 8),
  so traffic to a Service's virtual IP reaches the right Pods. (Some networking plugins take over this
  role.)
- **container runtime** — the software that actually runs containers (containerd, CRI-O), via the CRI
  (Lesson 2).

Clusters also run **add-ons**, most importantly **DNS** (usually CoreDNS), which lets Pods find
Services by name.

### How they cooperate

Notice the pattern: components do not call each other directly; they **watch the API server** and
react. The scheduler watches for unscheduled Pods; the kubelet watches for Pods on its node; the
controllers watch for gaps to close. This "hub and spokes through the API server" design is what makes
Kubernetes extensible and resilient.

# Key Terminology

- **Control plane** — the components that make global decisions and store cluster state.
- **Node (worker node)** — a machine that runs your Pods.
- **kube-apiserver** — the API front end; the hub all components talk through.
- **etcd** — the key-value store holding all cluster state; the source of truth.
- **kube-scheduler** — assigns Pods to nodes.
- **kube-controller-manager** — runs the controllers (reconciliation loops).
- **kubelet** — the per-node agent that runs and monitors Pods.
- **kube-proxy** — maintains node network rules for Services.
- **CoreDNS** — the in-cluster DNS add-on for service discovery.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Who runs the control plane | Self-managed | Managed (e.g. cloud "Kubernetes service") | Managed hides control-plane ops (etcd backups, upgrades); self-managed gives full control and responsibility. |
| Control-plane machines | Single node (dev) | Multiple, highly available | One node is fine for learning; production runs multiple control-plane nodes and etcd members so one failure is survivable. |
| Talking to the cluster | `kubectl` (through the API server) | Editing etcd directly | Never edit etcd directly — always go through the API server so validation and controllers work. |

# Worked Example

Trace what happens when you run `kubectl apply -f deployment.yaml` for a 3-replica app:

```text
1. kubectl  → sends the request to the kube-apiserver
2. apiserver → validates it and writes the desired state to etcd
3. controller-manager → sees "want 3 Pods, have 0", creates 3 Pod objects (via the apiserver)
4. scheduler → sees 3 unscheduled Pods, picks a node for each, records the choice (via the apiserver)
5. kubelet (on each chosen node) → sees a Pod assigned to it, tells the runtime to pull + run it
6. kubelet → reports status back to the apiserver, which stores it in etcd
```

Every arrow that touches state goes **through the API server**, which is the only writer of etcd.

# Real World Analogy

A cluster is like a busy **airport**. The **control tower** (kube-apiserver) is where every request
goes and where all coordination happens. The **flight and gate records** (etcd) are the authoritative
log of what is planned and where everything is. **Gate assignment** (kube-scheduler) decides which
plane goes to which gate based on size and availability. **Operations controllers** (controller
manager) keep watching for problems and dispatch fixes. At each terminal, the **ground crew**
(kubelet) does the physical work of turning a gate assignment into a boarded, fuelled plane. No pilot
radios another pilot directly — everything is coordinated **through the tower**, exactly as every
component talks through the API server.

# Examples

## Example 1 — Basic: which component assigns a Pod to a node?

You create a Pod and it sits in `Pending`. The component responsible for placing it is the
**kube-scheduler**. If no node has enough free resources, the scheduler cannot place it, so it stays
Pending.

**Why this works:** scheduling is a distinct job — deciding *where* — separate from running, which is
the kubelet's job.

## Example 2 — Real-world: why etcd backups are non-negotiable

An operator restores a failed control-plane machine but forgot to back up **etcd**. Even though the
worker nodes and their containers are fine, the cluster has lost its record of *what should exist* —
Deployments, Services, Secrets are gone. The lesson: etcd is the source of truth, so it must be backed
up.

**Why this works:** all cluster state lives in etcd; losing it (without a backup) loses the cluster's
memory.

## Example 3 — Pitfall: blaming the wrong component

A Pod is running but unreachable through its Service. An engineer spends an hour on the scheduler and
kubelet, when the real culprit is **kube-proxy**/networking on the node handling Service routing.
Knowing which component owns which job would have saved the hour.

**Why this bites:** symptoms map to components. "Won't schedule" → scheduler/resources; "won't start"
→ kubelet/runtime/image; "runs but unreachable" → Service/kube-proxy/DNS.

# Common Mistakes

- **Editing etcd directly.** Always go through the API server so requests are validated and controllers
  react.
- **Forgetting etcd backups.** Worker nodes surviving does not save you if etcd is lost.
- **Thinking the scheduler runs containers.** It only *chooses a node*; the **kubelet** runs the
  container.
- **Assuming components call each other.** They coordinate by watching the **API server**, not by
  direct calls.

# Best Practices

- Run the control plane and **etcd** with **high availability** (multiple members) in production, and
  back up etcd.
- Reach the cluster only through the **API server** (via `kubectl` or the API) so validation and RBAC
  apply.
- Map problems to components: **Pending** → scheduler; **won't start** → kubelet/runtime; **unreachable**
  → kube-proxy/DNS.
- On a laptop, use a **single-node** cluster (kind/minikube) to explore the same components safely.

# Summary

- A cluster = **control plane** (brain) + **worker nodes** (muscle).
- Control plane: **kube-apiserver** (the hub and only etcd writer), **etcd** (source of truth),
  **kube-scheduler** (places Pods), **kube-controller-manager** (runs controllers), and on clouds a
  **cloud-controller-manager**.
- Each node runs the **kubelet** (runs/monitors Pods), **kube-proxy** (Service networking), and a
  **container runtime**; **CoreDNS** provides service discovery.
- Components cooperate by **watching the API server**, not by calling each other.
- Symptoms map to components, which is why this model speeds up debugging.

# Flash Cards

Q: Which component is the hub that everything talks through, and the only writer of etcd?
A: The kube-apiserver. All components (kubectl, scheduler, controllers, kubelets) talk through it, and it is the only component that reads/writes etcd.

Q: What is etcd's role in a cluster?
A: It is a consistent key-value store that holds all cluster state (desired state and status) — the cluster's source of truth, which is why it must be backed up.

Q: What does the kube-scheduler do?
A: It watches for newly created Pods with no node assigned and picks a node for each, based on resource requests and constraints. It chooses where; it does not run the container.

Q: What does the kubelet do?
A: It is the per-node agent: it watches the API server for Pods assigned to its node and tells the container runtime to run and monitor them, reporting status back.

Q: What does kube-proxy do?
A: It maintains the network rules on each node that make Services work, so traffic to a Service's virtual IP reaches the correct Pods.

Q: If a Pod is stuck in Pending, which component is most likely involved?
A: The kube-scheduler — the Pod has not been assigned a node, often because no node has enough free resources to satisfy its requests.

# Exercises

### Easy
Draw the cluster from memory: put the five control-plane components on one side and the three node
components on the other, and draw arrows showing that everything talks through the API server.

### Medium
For each symptom, name the most likely component: (a) a Pod stays Pending forever; (b) a Pod's
container keeps failing to start; (c) a running Pod is unreachable through its Service. Explain each
in one sentence.

### Challenging
Explain why "just edit etcd to fix it" is dangerous. Describe what protections you lose by bypassing
the API server (validation, RBAC, controllers reacting) and what could go wrong.

# Further Reading

- Kubernetes — *Kubernetes Components*: <https://kubernetes.io/docs/concepts/overview/components/>
- Kubernetes — *Nodes*: <https://kubernetes.io/docs/concepts/architecture/nodes/>
- Kubernetes — *The Kubernetes API*: <https://kubernetes.io/docs/concepts/overview/kubernetes-api/>
- Kubernetes — *Operating etcd clusters for Kubernetes*: <https://kubernetes.io/docs/tasks/administer-cluster/configure-upgrade-etcd/>
