---
id: lesson-13
slug: resource-management
title: "Resource Requests, Limits, and QoS"
level: intermediate
order: 13
duration: 20
tags:
  - resources
  - requests
  - limits
  - qos
  - scheduling
summary: "How Kubernetes shares CPU and memory fairly — resource requests (used to schedule Pods onto nodes with room) versus limits (enforced ceilings), why exceeding a CPU limit throttles while exceeding a memory limit gets you OOMKilled, and the three Quality of Service classes that decide who gets evicted first under pressure."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Distinguish a resource **request** from a **limit** and say what each is used for.
- Read **CPU** (millicores) and **memory** (Mi/Gi) units.
- Explain what happens when a container exceeds its **CPU** vs. **memory** limit.
- Identify a Pod's **QoS class** (Guaranteed, Burstable, BestEffort) and what it implies.
- Use **LimitRange** and **ResourceQuota** to set defaults and caps per namespace.

# Why It Matters

A cluster packs many workloads onto shared machines. Without guidance, one greedy container can starve
its neighbours, and the scheduler cannot make sensible placement decisions. **Requests** and **limits**
are how you tell Kubernetes what each container needs and may use, so the scheduler can place Pods
well and the kubelet can keep them in bounds. Getting them right is the difference between a stable,
efficient cluster and one plagued by evictions, throttling, and OOM kills.

# Concept Explanation

### Requests vs. limits

Each container can declare, for **CPU** and **memory**:

- A **request** — the amount it is **guaranteed**. The **scheduler uses requests to place the Pod**: it
  finds a node whose *unreserved* capacity can fit the sum of the Pod's requests. Requests are a
  **reservation**.
- A **limit** — the **maximum** the container may use. Limits are **enforced at runtime** by the node.

```yaml
    resources:
      requests:          # what the scheduler reserves
        cpu: "250m"
        memory: "256Mi"
      limits:            # the runtime ceiling
        cpu: "500m"
        memory: "512Mi"
```

A key insight: **requests drive scheduling; limits drive enforcement.** A node can be *overcommitted*
on limits (the sum of limits may exceed capacity) but never on requests (the sum of requests must fit).

### CPU vs. memory when you hit the limit

The two resources behave very differently at the ceiling — this is a high-value fact:

- **CPU is compressible.** Exceed the CPU limit and the container is **throttled** — slowed down, but
  **not killed**. Your app just runs slower.
- **Memory is incompressible.** Exceed the memory limit and the container is **OOMKilled** (killed by
  the Out-Of-Memory killer) and then restarted per its restart policy. You cannot "throttle" memory.

So an undersized memory limit causes crashes; an undersized CPU limit causes slowness. Size memory with
real headroom.

### Units

- **CPU** is measured in **cores**, often as **millicores**: `1000m` = `1` CPU = one core's worth of
  time. `500m` is half a core. It is a rate, not a count of dedicated cores.
- **Memory** is measured in bytes, usually with binary suffixes: **`Mi`** (mebibyte, 2^20) and **`Gi`**
  (gibibyte, 2^30). Decimal `M`/`G` also exist. `512Mi` is 512 mebibytes.

### Quality of Service (QoS) classes

Kubernetes assigns each Pod a **QoS class** from its requests/limits, which decides **who gets evicted
first** when a node runs low on memory:

- **Guaranteed** — every container has **memory and CPU limits equal to its requests**. Highest
  priority; evicted last.
- **Burstable** — at least one container has a request or limit, but they are not all set equal.
  Middle priority.
- **BestEffort** — **no** requests or limits at all. Lowest priority; **evicted first** under pressure.

For important workloads, set requests and limits (aim for Guaranteed or a well-sized Burstable); avoid
BestEffort for anything that matters.

### Cluster-wide guardrails

- **LimitRange** — set **default** requests/limits (and min/max) for containers **in a namespace**, so
  Pods that forget to specify them still get sensible values.
- **ResourceQuota** — cap the **total** requests/limits (and object counts) a **namespace** may consume,
  so one team cannot exhaust the cluster.

# Key Terminology

- **Request** — the amount of CPU/memory a container is guaranteed; used for scheduling.
- **Limit** — the maximum CPU/memory a container may use; enforced at runtime.
- **Millicore (m)** — 1000m = 1 CPU; the unit for CPU.
- **Mi / Gi** — mebibytes / gibibytes; the units for memory.
- **Throttling** — slowing a container that exceeds its CPU limit (not killed).
- **OOMKilled** — a container killed for exceeding its memory limit.
- **QoS class** — Guaranteed / Burstable / BestEffort; sets eviction priority.
- **LimitRange / ResourceQuota** — per-namespace defaults / total caps.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Set requests/limits? | Omit them (BestEffort) | Set them | Set them for anything real — omitting makes the Pod first to be evicted and blinds the scheduler. |
| Memory limit sizing | Tight | Generous headroom | Generous — a tight memory limit causes OOMKills; memory cannot be throttled. |
| CPU limit | Set a hard limit | Set a request, loose/no limit | A CPU request guarantees a share; a hard CPU limit can throttle bursty apps. Many set CPU requests and are cautious with tight CPU limits. |
| QoS target for critical app | BestEffort | Guaranteed / sized Burstable | Guaranteed (or well-sized Burstable) so it is evicted last under pressure. |

# Worked Example

See how requests place a Pod and limits bound it:

```text
Node has 2 CPU and 4Gi allocatable. Existing Pods reserve 1.5 CPU / 3Gi (via requests).

New Pod requests 250m CPU / 256Mi, limits 500m CPU / 512Mi:
  • Scheduler check: 250m ≤ 0.5 CPU free and 256Mi ≤ 1Gi free → FITS → placed here.
  • Runtime: if the container tries to use >500m CPU → THROTTLED (slower, alive).
  • Runtime: if it tries to use >512Mi memory → OOMKilled → restarted.

QoS: requests ≠ limits here → this Pod is "Burstable".
```

The scheduler only ever looked at **requests**; the kubelet enforces the **limits** once running.

# Real World Analogy

Requests and limits are like booking a **venue**. The **request** is your **reservation** — you book a
room for 30 people, and the venue guarantees that space and won't double-book it (the scheduler
reserves capacity and won't overfill a node's requests). The **limit** is the **fire-code maximum** for
the room: you may squeeze in extra guests up to that cap. Exceed the cap on **noise** (CPU) and staff
turn the music down — annoying but you stay (throttling); exceed the cap on **people** (memory) and the
fire marshal **clears the room** (OOMKilled). And when the whole building is overcrowded, the guests
with **no reservation** (BestEffort) are asked to leave first.

# Examples

## Example 1 — Basic: right-sizing a web app

A service is given `requests: 250m/256Mi` and `limits: 500m/512Mi`. The scheduler reserves the
requests; under a spike the app can burst toward the limits. It is a Burstable Pod with room to grow.

**Why this works:** requests guarantee a baseline for scheduling; limits let it use more when available
without unbounded growth.

## Example 2 — Real-world: fair sharing with a ResourceQuota

A platform team gives each app namespace a ResourceQuota and a LimitRange. Teams that forget to set
resources still get defaults, and no single namespace can consume the whole cluster.

**Why this works:** LimitRange fills in sane defaults; ResourceQuota caps totals — together they keep a
shared cluster fair.

## Example 3 — Pitfall: memory limit set too low

A container is capped at `256Mi`, but under real load it needs `400Mi`. It is repeatedly **OOMKilled**
and lands in `CrashLoopBackOff`. The team wrongly suspects a memory leak.

**Why this bites:** memory is incompressible — exceeding the limit kills the container. The fix is a
correctly sized memory limit (with headroom), not a code change.

# Common Mistakes

- **Omitting requests/limits** for real workloads — the Pod becomes BestEffort (first evicted) and the
  scheduler is blind to its needs.
- **Setting memory limits too tight**, causing OOMKills mistaken for leaks.
- **Confusing throttling with killing** — CPU over-limit throttles; memory over-limit kills.
- **Ignoring QoS** — leaving a critical app BestEffort so it is evicted first under pressure.

# Best Practices

- Set **requests** (so the scheduler can place Pods) and **limits** (so no container runs away) on real
  workloads.
- Give **memory** headroom; be more careful with tight **CPU** limits on bursty apps.
- Aim for **Guaranteed** or a well-sized **Burstable** QoS for important services.
- Use **LimitRange** for per-namespace defaults and **ResourceQuota** to cap namespace totals.

# Summary

- A **request** is a guaranteed reservation used by the **scheduler**; a **limit** is a runtime
  **ceiling** the node enforces.
- Exceeding a **CPU** limit **throttles** (slows) the container; exceeding a **memory** limit
  **OOMKills** it.
- CPU is in **millicores** (1000m = 1 CPU); memory in **Mi/Gi**.
- **QoS** — **Guaranteed** (requests = limits), **Burstable** (some set), **BestEffort** (none) —
  decides eviction order; BestEffort is evicted first.
- **LimitRange** sets per-namespace defaults; **ResourceQuota** caps namespace totals.

# Flash Cards

Q: What is the difference between a resource request and a limit?
A: A request is the amount guaranteed and is used by the scheduler to place the Pod; a limit is the maximum the container may use and is enforced at runtime.

Q: What happens when a container exceeds its CPU limit versus its memory limit?
A: Exceeding the CPU limit throttles the container (slows it, but it keeps running); exceeding the memory limit gets it OOMKilled (killed and restarted). CPU is compressible, memory is not.

Q: What do 500m CPU and 512Mi memory mean?
A: 500m is half a CPU core's worth of time (1000m = 1 CPU); 512Mi is 512 mebibytes of memory (Mi = 2^20 bytes).

Q: What are the three QoS classes and which is evicted first under memory pressure?
A: Guaranteed (requests = limits for all resources), Burstable (some requests/limits set), and BestEffort (none set). BestEffort is evicted first; Guaranteed last.

Q: What do the scheduler and the kubelet each look at — requests or limits?
A: The scheduler uses requests to find a node with enough unreserved capacity; the kubelet enforces limits at runtime. Requests drive scheduling; limits drive enforcement.

Q: What do LimitRange and ResourceQuota do?
A: LimitRange sets default (and min/max) requests/limits for containers in a namespace; ResourceQuota caps the total requests/limits (and object counts) a namespace may use.

# Exercises

### Easy
Write a container `resources` block with CPU request 250m / limit 500m and memory request 256Mi /
limit 512Mi. State which two values the scheduler uses to place the Pod.

### Medium
Given a Pod where every container sets memory and CPU requests equal to its limits, determine its QoS
class and explain what that means for eviction. Then change one value so it becomes Burstable.

### Challenging
A container is repeatedly OOMKilled under load. Walk through how you would confirm the cause (which
signal to look for), decide between raising the limit versus fixing the app, and how QoS would change
if you removed the limits entirely.

# Further Reading

- Kubernetes — *Resource Management for Pods and Containers*: <https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/>
- Kubernetes — *Quality of Service for Pods*: <https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/>
- Kubernetes — *Resource Quotas*: <https://kubernetes.io/docs/concepts/policy/resource-quotas/>
- Kubernetes — *Limit Ranges*: <https://kubernetes.io/docs/concepts/policy/limit-range/>
