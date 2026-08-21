---
id: lesson-18
slug: autoscaling
title: "Autoscaling: HPA, VPA, and Cluster Autoscaler"
level: advanced
order: 18
duration: 20
tags:
  - autoscaling
  - hpa
  - vpa
  - cluster-autoscaler
  - metrics
summary: "How Kubernetes scales to match load automatically — the HorizontalPodAutoscaler that adds and removes Pod replicas based on metrics, the VerticalPodAutoscaler that right-sizes each Pod's requests, and the Cluster Autoscaler that adds and removes nodes — plus why the HPA needs a metrics source and resource requests to work."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain the three kinds of autoscaling and what each one changes.
- Describe how the **HorizontalPodAutoscaler (HPA)** scales replicas from metrics.
- Explain why the HPA needs a **metrics source** and **resource requests**.
- Say what the **VerticalPodAutoscaler (VPA)** and **Cluster Autoscaler** do.
- Avoid the common conflict between HPA and VPA.

# Why It Matters

Traffic is rarely constant. Provision for the peak and you waste money off-peak; provision for the
average and you fall over under load. **Autoscaling** lets the cluster adjust capacity to demand
automatically — more Pods when busy, fewer when quiet, and more nodes when there is nowhere to put the
Pods. Knowing which autoscaler does what (and what each one needs) is essential to running efficient,
resilient production systems.

# Concept Explanation

### Three kinds of autoscaling

They operate at different levels — keep them straight:

- **HorizontalPodAutoscaler (HPA)** — changes the **number of Pod replicas** (scale *out/in*).
- **VerticalPodAutoscaler (VPA)** — changes each Pod's **requests/limits** (scale *up/down* per Pod).
- **Cluster Autoscaler** — changes the **number of nodes** in the cluster.

```text
   HPA:  1 Pod  →  ▢ ▢ ▢ ▢   (more copies of the same size)
   VPA:  ▢       →  ▮        (same count, bigger requests/limits)
   CA:   node    →  node node (more machines when Pods can't be placed)
```

### HorizontalPodAutoscaler

The HPA watches a metric (commonly average **CPU utilization**, but also memory or custom metrics) and
adjusts a Deployment/StatefulSet's **replica count** to keep the metric near a target:

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: web
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: web
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 60     # keep average CPU near 60% of requests
```

The core formula is roughly:

```text
desiredReplicas = ceil( currentReplicas × currentMetricValue / targetMetricValue )
```

Two requirements are easy to miss:

1. **A metrics source must be running.** For CPU/memory that means **metrics-server** (which also
   powers `kubectl top`); for custom metrics, a custom metrics API. Without it, the HPA has no data and
   cannot scale.
2. **Containers must set resource requests.** Utilization is measured **relative to the request**
   (60% of *what*?), so if there is no CPU request, CPU-based HPA cannot compute a percentage.

The HPA also uses **stabilization windows** so it does not thrash — scaling up quickly but down more
cautiously.

### VerticalPodAutoscaler

The **VPA** observes actual usage and adjusts a Pod's **requests/limits** to right-size it — helpful
when you do not know the correct values. It is an **add-on** (not part of core Kubernetes) and applying
changes usually requires **recreating** the Pod. Importantly, **do not run VPA and HPA on the same
resource metric** (e.g. both on CPU): they fight — HPA adds replicas to lower per-Pod CPU while VPA
raises the CPU request, and they oscillate.

### Cluster Autoscaler

When Pods cannot be scheduled because **no node has room** (they sit `Pending`), the **Cluster
Autoscaler** asks the cloud provider to **add nodes**; when nodes sit **underused**, it **removes**
them. It complements the HPA: the HPA makes more Pods, and if those Pods do not fit, the Cluster
Autoscaler makes more nodes for them. (A related newer approach provisions nodes to fit pending Pods
directly; the concept is the same — scale the machines.)

# Key Terminology

- **HorizontalPodAutoscaler (HPA)** — scales the number of Pod replicas from metrics.
- **VerticalPodAutoscaler (VPA)** — right-sizes a Pod's requests/limits.
- **Cluster Autoscaler** — adds/removes nodes based on scheduling pressure.
- **metrics-server** — the source of CPU/memory metrics for HPA and `kubectl top`.
- **Utilization target** — the metric level (e.g. 60% of CPU request) the HPA aims to hold.
- **Stabilization window** — a delay that prevents the HPA from thrashing.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Handle variable load | Fixed replica count | HPA | HPA to match demand automatically; fixed count only for steady, predictable load. |
| Right-size requests | Guess and adjust by hand | VPA | VPA to learn good requests automatically; but not together with HPA on the same metric. |
| Not enough room for Pods | Manually add nodes | Cluster Autoscaler | Cluster Autoscaler adds/removes nodes automatically as scheduling pressure changes. |
| HPA + VPA together | Same metric (e.g. both CPU) | Different concerns | Never the same metric — they conflict. Use HPA for replicas on one signal, VPA on another (or not at all). |

# Worked Example

See the autoscalers cooperate under a traffic spike:

```text
Load rises → average CPU across web Pods climbs to 90% (target 60%).
  HPA:  desiredReplicas = ceil(2 × 0.90 / 0.60) = ceil(3.0) = 3 → scales web 2 → 3 → ... → up to maxReplicas 10
New Pods are Pending because existing nodes are full.
  Cluster Autoscaler:  sees Pending Pods → adds a node → the Pods schedule and start.
Load falls → CPU drops well below target.
  HPA:  scales replicas back down (respecting the stabilization window and minReplicas 2).
  Cluster Autoscaler:  drains and removes the now-underused node.
```

The HPA scaled the **Pods**; the Cluster Autoscaler scaled the **nodes** to fit them — and both reversed
when load subsided.

# Real World Analogy

Picture a **supermarket at checkout**. The **HPA** is **opening more staffed lanes** when queues get
long and closing them when it quietens — more *copies* of the same checkout. The **VPA** is **upgrading
each cashier's till** to a faster model so each one handles more per minute — same number of lanes,
bigger capacity each. The **Cluster Autoscaler** is **building more floor space** when there is
physically nowhere to put another lane — and mothballing space when the store is empty. And you would
never simultaneously *open more lanes* and *keep upsizing each till* based on the *same* queue length —
the two policies would fight over the same signal, which is exactly why you don't point HPA and VPA at
the same metric.

# Examples

## Example 1 — Basic: CPU-based HPA

A web Deployment gets an HPA targeting 60% CPU, min 2 / max 10. Under load, average CPU rises and the
HPA adds replicas; when it falls, replicas drop back toward 2.

**Why this works:** the HPA continuously nudges the replica count to keep CPU near the target — as long
as metrics-server is running and the container has a CPU request.

## Example 2 — Real-world: HPA plus Cluster Autoscaler

During a sale, the HPA scales an app to 10 replicas, but the nodes are full so some Pods are Pending.
The Cluster Autoscaler adds nodes; the Pods schedule. After the sale, both scale back down.

**Why this works:** the two autoscalers address different limits — Pods vs. nodes — and together handle
the full path from demand to capacity.

## Example 3 — Pitfall: HPA with no resource requests

A team adds a CPU-based HPA but forgot to set CPU **requests** on the container. The HPA cannot compute
utilization (percent of nothing) and never scales; the app struggles under load.

**Why this bites:** CPU utilization is measured relative to the **request**. No request (or no
metrics-server) means the HPA has no basis to act.

# Common Mistakes

- **No metrics-server**, so the HPA has no data and does nothing.
- **No resource requests**, so CPU-utilization HPA cannot compute a percentage.
- **Running HPA and VPA on the same metric**, causing them to oscillate against each other.
- **Setting minReplicas too low or maxReplicas too high**, risking cold starts or runaway cost.

# Best Practices

- Install **metrics-server** and set **resource requests** before using a CPU/memory HPA.
- Choose sensible **min/max** replicas and a realistic **utilization target**; test under load.
- Pair the **HPA** with the **Cluster Autoscaler** so scaled-out Pods have somewhere to run.
- Use **VPA** to right-size requests, but **not** on the same metric the HPA scales on.

# Summary

- **HPA** scales the **number of replicas**, **VPA** scales each Pod's **requests/limits**, and the
  **Cluster Autoscaler** scales the **number of nodes**.
- The HPA keeps a metric (often CPU utilization) near a **target**, using
  `ceil(current × currentMetric / targetMetric)`.
- The HPA **requires a metrics source** (metrics-server) and **resource requests** to compute
  utilization.
- Pair HPA with the **Cluster Autoscaler** so new Pods have nodes to run on.
- **Never** run HPA and VPA on the **same metric** — they conflict.

# Flash Cards

Q: What do the HPA, VPA, and Cluster Autoscaler each scale?
A: The HPA scales the number of Pod replicas; the VPA scales each Pod's requests/limits; the Cluster Autoscaler scales the number of nodes.

Q: What two things does a CPU-based HorizontalPodAutoscaler need to work?
A: A metrics source (metrics-server) to read CPU usage, and resource requests on the container so utilization can be computed as a percentage of the request.

Q: What is the HPA's rough scaling formula?
A: desiredReplicas = ceil(currentReplicas × currentMetricValue / targetMetricValue) — it adjusts replicas to bring the metric back toward the target.

Q: Why should you not run the HPA and VPA on the same metric?
A: They conflict: the HPA adds replicas to lower per-Pod usage while the VPA raises the per-Pod request, so they oscillate against each other.

Q: How do the HPA and Cluster Autoscaler complement each other?
A: The HPA creates more Pods; if those Pods cannot be scheduled because nodes are full, the Cluster Autoscaler adds nodes so they can run. Both scale back down when load falls.

Q: An HPA never scales even under heavy load. What are two likely causes?
A: metrics-server is not installed (no metrics), or the container has no CPU request (so CPU utilization cannot be computed as a percentage).

# Exercises

### Easy
Write an HPA targeting 70% CPU utilization for a Deployment named `api`, with min 3 and max 12
replicas. Note the two prerequisites the target Deployment's Pods must satisfy.

### Medium
Compute the HPA's desired replicas when currentReplicas = 4, current average CPU = 80%, and the target
is 50%. Show the formula and round correctly.

### Challenging
Design an autoscaling setup for a spiky web app on a cloud cluster: which autoscalers you would use,
what each handles, the metrics/prerequisites needed, and one misconfiguration that would silently stop
it from scaling.

# Further Reading

- Kubernetes — *Horizontal Pod Autoscaling*: <https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/>
- Kubernetes — *HorizontalPodAutoscaler Walkthrough*: <https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/>
- Kubernetes — *Resource Metrics Pipeline (metrics-server)*: <https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/>
- Kubernetes — *Cluster Autoscaling*: <https://kubernetes.io/docs/concepts/cluster-administration/cluster-autoscaling/>
