---
id: lesson-16
slug: statefulsets-and-daemonsets
title: "StatefulSets and DaemonSets"
level: intermediate
order: 16
duration: 20
tags:
  - statefulset
  - daemonset
  - stable-identity
  - storage
  - workloads
summary: "Two workload controllers beyond the Deployment — the StatefulSet, which gives each Pod a stable name, stable per-Pod storage, and ordered rollout for stateful apps like databases; and the DaemonSet, which runs exactly one Pod on every node for node-level agents like log collectors and monitoring."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain when a **Deployment** is not enough and a **StatefulSet** is needed.
- Describe the three guarantees a StatefulSet adds: **stable identity**, **stable storage**, **ordered
  operations**.
- Explain the role of a **headless Service** for a StatefulSet.
- Explain what a **DaemonSet** does and when to use one.
- Pick the right controller for a given workload.

# Why It Matters

The Deployment is perfect for **stateless** apps where every Pod is interchangeable. But databases,
queues, and clustered systems need each replica to keep a **stable identity and its own data**, and
some workloads — log shippers, monitoring agents, networking daemons — need to run **on every node**.
A Deployment cannot express either requirement. Knowing StatefulSets and DaemonSets lets you run the
other half of real systems correctly.

# Concept Explanation

### Why a Deployment is not always enough

A Deployment's Pods are **interchangeable**: random names, no stable identity, and (if they share a
volume at all) the same storage. That is ideal for stateless web servers. But a database cluster needs
each member to be *individually* addressable and to keep *its own* data across restarts and
reschedules. That is what a **StatefulSet** provides.

### StatefulSet: three guarantees

A **StatefulSet** manages Pods that each need a durable identity. It adds three things over a
Deployment:

1. **Stable, unique network identity.** Pods are named by **ordinal**: `db-0`, `db-1`, `db-2`. A Pod
   keeps its name across rescheduling — `db-1` is always `db-1`, not a random string.
2. **Stable per-Pod storage.** A **`volumeClaimTemplates`** block gives **each Pod its own PVC**
   (`data-db-0`, `data-db-1`, …). When a Pod is rescheduled, **its** PVC re-attaches to **its** ordinal,
   so `db-1` always gets `db-1`'s data.
3. **Ordered, graceful operations.** Pods are created and scaled up **in order** (0, then 1, then 2),
   and terminated in **reverse** order — important when members must join a cluster in sequence.

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: db
spec:
  serviceName: db                 # the headless Service (below) that gives stable DNS
  replicas: 3
  selector:
    matchLabels: { app: db }
  template:
    metadata:
      labels: { app: db }
    spec:
      containers:
        - name: db
          image: postgres:16
          volumeMounts:
            - name: data
              mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:           # each Pod gets its OWN PVC from this template
    - metadata: { name: data }
      spec:
        accessModes: ["ReadWriteOnce"]
        resources: { requests: { storage: 10Gi } }
```

### The headless Service

A StatefulSet needs a **headless Service** (`clusterIP: None`) to give each Pod a **stable DNS name**.
Instead of load-balancing across Pods, a headless Service returns the individual Pod addresses, so you
can reach a specific member:

```yaml
apiVersion: v1
kind: Service
metadata: { name: db }
spec:
  clusterIP: None                 # headless: no single virtual IP; per-Pod DNS instead
  selector: { app: db }
  ports: [{ port: 5432 }]
```

Each Pod then gets a name like `db-0.db.default.svc.cluster.local` — perfect for a client that must
talk to a particular replica (e.g. the primary of a database).

### DaemonSet: one Pod per node

A **DaemonSet** ensures a copy of a Pod runs on **every node** (or a subset selected by
`nodeSelector`/affinity). As nodes **join** the cluster, the DaemonSet automatically adds a Pod; as
nodes **leave**, their Pods go with them. You do not set `replicas` — the count follows the number of
matching nodes.

DaemonSets are for **node-level agents**: log collectors, metrics exporters, security agents, storage
daemons, and networking plugins. In fact, `kube-proxy` (Lesson 3) is often run as a DaemonSet.

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata: { name: node-agent }
spec:
  selector:
    matchLabels: { app: node-agent }
  template:
    metadata:
      labels: { app: node-agent }
    spec:
      containers:
        - name: agent
          image: example/node-agent:1.0   # a log/metrics agent (pin a real tag)
```

### Picking the right controller

| Workload | Controller |
| -------- | ---------- |
| Stateless app, N interchangeable replicas | **Deployment** |
| Stateful app needing stable identity + per-Pod storage | **StatefulSet** |
| One agent on every node | **DaemonSet** |
| Run-to-completion / scheduled task | **Job / CronJob** (Lesson 19) |

# Key Terminology

- **StatefulSet** — a controller for stateful apps giving stable identity, storage, and ordering.
- **Ordinal identity** — Pods named `name-0`, `name-1`, … that persist across rescheduling.
- **volumeClaimTemplates** — a StatefulSet field that gives each Pod its own PVC.
- **Headless Service** — a Service with `clusterIP: None` that returns per-Pod DNS instead of one IP.
- **DaemonSet** — a controller that runs one Pod per (matching) node.
- **Node-level agent** — a per-node helper (logs, metrics, networking) suited to a DaemonSet.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Stateless vs. stateful | Deployment | StatefulSet | Deployment for interchangeable Pods; StatefulSet only when each Pod needs a stable name and its own data. |
| Reaching a specific replica | Regular Service | Headless Service | Regular (load-balanced) Service for stateless; headless Service to address individual StatefulSet Pods. |
| Run something on every node | DaemonSet | Deployment with many replicas | DaemonSet — it tracks nodes automatically (new nodes get a Pod); a Deployment does not guarantee one-per-node. |
| Scaling a StatefulSet | Freely, any order | Ordered, one at a time | StatefulSets scale in order by design; respect it for clustered systems that need sequential membership. |

# Worked Example

Compare how a Deployment Pod and a StatefulSet Pod behave when rescheduled:

```text
Deployment "web" Pod:
  web-7d9f-a1  (random name)  → node dies → replacement is web-7d9f-e5 (NEW name, NEW/no data)

StatefulSet "db" Pod:
  db-1  with PVC data-db-1    → node dies → replacement is STILL db-1
                                          → re-attaches data-db-1 (SAME data)
                                          → reachable at db-1.db.<ns>.svc.cluster.local
```

The Deployment Pod is disposable and anonymous; the StatefulSet Pod keeps its **name**, its **storage**,
and its **DNS identity** — exactly what a database member needs.

# Real World Analogy

Picture three kinds of staffing. A **Deployment** is a pool of **interchangeable temps**: you need
three on shift, and any three warm bodies will do — names do not matter, and they bring nothing
personal. A **StatefulSet** is a **numbered relay team**: runner 1, runner 2, runner 3 each have an
assigned leg, their own baton, and their own locker (stable identity and per-Pod storage), and they
must be sent out in order. If runner 2 is swapped, the replacement is *still* "runner 2" and gets
runner 2's baton and locker. A **DaemonSet** is a **fire extinguisher on every floor**: exactly one per
floor, no more, no fewer — and the moment a new floor is added to the building (a node joins), an
extinguisher is installed there too.

# Examples

## Example 1 — Basic: a database on a StatefulSet

A three-node database runs as a StatefulSet. Each member is `db-0`, `db-1`, `db-2`, each with its own
PVC. Rescheduling `db-1` keeps its name and re-attaches its data.

**Why this works:** databases need stable identity and per-member storage, which is exactly what a
StatefulSet guarantees.

## Example 2 — Real-world: log collection with a DaemonSet

To collect logs from every node, a team runs a log agent as a DaemonSet. Every node runs one agent Pod;
when the cluster autoscales and adds nodes, each new node automatically gets an agent.

**Why this works:** a DaemonSet ties Pod count to node count, so node-level coverage is automatic and
complete.

## Example 3 — Pitfall: running a database as a Deployment

A team runs a database as a Deployment with a shared PVC and `replicas: 3`. The Pods get random names,
fight over the same volume (which supports only one writer), and corrupt data.

**Why this bites:** a Deployment gives interchangeable Pods with no stable identity or per-Pod storage.
Stateful clustered systems need a StatefulSet.

# Common Mistakes

- **Running a stateful, clustered app as a Deployment** — no stable identity or per-Pod storage.
- **Forgetting the headless Service** a StatefulSet needs for stable per-Pod DNS.
- **Expecting a DaemonSet to use `replicas`** — its count follows the number of matching nodes.
- **Assuming StatefulSet Pods scale in any order** — they are created/deleted in ordinal order by design.

# Best Practices

- Use a **Deployment** by default; reach for a **StatefulSet** only when identity and per-Pod storage
  truly matter.
- Pair a StatefulSet with a **headless Service** and use **`volumeClaimTemplates`** for per-Pod PVCs.
- Use a **DaemonSet** for anything that must run once per node (logs, metrics, networking).
- Respect StatefulSet **ordering** for clustered systems (bootstrapping members in sequence).

# Summary

- A **Deployment** runs interchangeable stateless Pods; a **StatefulSet** runs Pods that need a stable
  **identity**, **per-Pod storage**, and **ordered** operations.
- StatefulSet Pods have **ordinal names** (`db-0`, `db-1`), keep **their own PVC** via
  **`volumeClaimTemplates`**, and use a **headless Service** for per-Pod DNS.
- A **DaemonSet** runs **one Pod per node** (count follows nodes, no `replicas`) — ideal for node-level
  agents like log collectors and monitoring.
- Choose by need: **Deployment** (stateless), **StatefulSet** (stateful identity/storage), **DaemonSet**
  (per node), **Job/CronJob** (run-to-completion).

# Flash Cards

Q: What three guarantees does a StatefulSet add over a Deployment?
A: Stable, unique network identity (ordinal names like db-0), stable per-Pod storage (each Pod keeps its own PVC), and ordered, graceful deployment/scaling.

Q: Why does a StatefulSet need a headless Service?
A: A headless Service (clusterIP: None) returns individual Pod addresses instead of load-balancing, giving each Pod a stable DNS name like db-0.db.namespace.svc.cluster.local so clients can reach a specific member.

Q: What does volumeClaimTemplates do in a StatefulSet?
A: It gives each Pod its own PersistentVolumeClaim (data-db-0, data-db-1, ...), and that PVC re-attaches to the same ordinal Pod across rescheduling — so each member keeps its own data.

Q: What does a DaemonSet do, and how is its Pod count decided?
A: It runs one Pod on every matching node (for node-level agents). You do not set replicas; the count follows the number of matching nodes, and new nodes automatically get a Pod.

Q: Why is running a clustered database as a Deployment a mistake?
A: A Deployment's Pods are interchangeable with random names and no per-Pod storage; database members fighting over one volume corrupt data. Stateful clustered apps need a StatefulSet.

Q: Which controller fits: (a) a stateless API, (b) a per-node metrics agent, (c) a database?
A: (a) Deployment, (b) DaemonSet, (c) StatefulSet. Run-to-completion tasks would use a Job/CronJob instead.

# Exercises

### Easy
Write down which controller you would use for each: a stateless REST API, a log-collection agent on
every node, and a three-node message queue that needs stable identities. Justify each in one line.

### Medium
Explain what `volumeClaimTemplates` produces for a StatefulSet with `replicas: 3`, and what happens to
`db-1`'s storage when its Pod is rescheduled to a different node.

### Challenging
A team wants to run a clustered database with three members that must bootstrap in order and each keep
their own data. Describe the objects you would create (StatefulSet, headless Service, per-Pod PVCs),
and one thing that would go wrong if you used a Deployment instead.

# Further Reading

- Kubernetes — *StatefulSets*: <https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/>
- Kubernetes — *DaemonSet*: <https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/>
- Kubernetes — *Headless Services*: <https://kubernetes.io/docs/concepts/services-networking/service/#headless-services>
- Kubernetes — *StatefulSet Basics (tutorial)*: <https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/>
