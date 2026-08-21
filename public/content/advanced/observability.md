---
id: lesson-21
slug: observability
title: "Observability: Logs, Metrics, and Events"
level: advanced
order: 21
duration: 20
tags:
  - observability
  - logs
  - metrics
  - events
  - monitoring
summary: "How to see what is happening in a cluster — the three signals: logs (what your app wrote to stdout/stderr), metrics (numeric measurements over time, via metrics-server and Prometheus), and Events (what the control plane did to objects) — why all three are ephemeral by default, and why you aggregate them centrally."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Distinguish the three signals — **logs**, **metrics**, and **events** — and what each answers.
- Read container **logs** with `kubectl logs` and know their limits.
- Explain **metrics-server** (and `kubectl top`) versus **Prometheus**.
- Read Kubernetes **Events** and know they are short-lived.
- Explain why logs, metrics, and events must be **aggregated** to be useful over time.

# Why It Matters

When an app misbehaves in a cluster, "look at the server" no longer works — there are many Pods on
many nodes, appearing and vanishing. **Observability** is how you understand a running system from the
outside: what it *said* (logs), how it is *performing* (metrics), and what the cluster *did to it*
(events). Knowing which signal answers which question — and that all three are ephemeral by default —
is what lets you debug quickly and run reliably.

# Concept Explanation

### Three signals, three questions

- **Logs** — the text your application writes. They answer *"what did the app say/do?"* (a stack trace,
  a request line, an error message).
- **Metrics** — numeric measurements sampled over time (CPU, memory, request rate, latency). They
  answer *"how is it performing, and how is that changing?"*
- **Events** — records the **control plane** emits about objects (scheduled, image pulled, probe
  failed, OOMKilled, evicted). They answer *"what did Kubernetes do to this object?"*

Reaching for the wrong one wastes time: a scheduling failure shows in **events**, a memory trend in
**metrics**, an application exception in **logs**.

### Logs

Containers should write to **stdout/stderr**; the kubelet captures that, and you read it with:

```bash
kubectl logs web                     # current container's logs
kubectl logs web -c sidecar          # a specific container in the Pod
kubectl logs web -f                  # follow (stream) live
kubectl logs web --previous          # the PREVIOUS container, after a crash/restart
```

The catch: these logs are **ephemeral**. They live on the node and are **lost when the Pod is deleted**
or the node is replaced, and `kubectl logs` only reaches currently/recently running containers. For
retention and search across the fleet you need **cluster-level log aggregation**: a **DaemonSet**
(Lesson 16) collector on each node ships logs to a backend (such as Elasticsearch or Loki) where you can
query them later.

### Metrics

Two layers you will meet:

- **metrics-server** — a lightweight source of **resource metrics** (CPU/memory per Pod and node). It
  powers **`kubectl top`** and the **HPA** (Lesson 18). It is for *current* utilization, not history.

  ```bash
  kubectl top nodes        # CPU/memory per node   (requires metrics-server)
  kubectl top pods         # CPU/memory per Pod
  ```

- **Prometheus** — the de facto **monitoring** system in the Kubernetes ecosystem (a CNCF project). It
  **scrapes** metrics from apps and components, stores them as **time series**, and lets you query and
  alert on them; **Grafana** is commonly used for dashboards. This is how you keep and analyse metrics
  *over time*.

### Events

Kubernetes **Events** record what happened to objects. They are invaluable for "why won't this start?"
questions:

```bash
kubectl describe pod web        # the Events section explains scheduling/pull/probe/restart issues
kubectl get events -n shop --sort-by=.lastTimestamp   # recent events in a namespace
```

Like logs, Events are **short-lived** — they are kept for a limited time (about an hour by default) and
then removed. So they are great for *right now*, but you cannot rely on them for a post-mortem days
later unless you export them.

### The common thread: aggregate

All three signals are **ephemeral by default**. `kubectl logs`, `kubectl top`, and `kubectl get events`
answer "what is happening now", but Pods, nodes, and event records come and go. To debug the past,
spot trends, and alert, you **aggregate** each signal into a durable system: centralized logging,
Prometheus (and long-term storage) for metrics, and exported events. Building that pipeline is the
difference between "we can look" and "we can actually operate".

# Key Terminology

- **Logs** — text an app writes to stdout/stderr; read with `kubectl logs`.
- **Metrics** — numeric measurements over time (CPU, latency, request rate).
- **Events** — control-plane records of what happened to objects.
- **metrics-server** — provides current CPU/memory for `kubectl top` and the HPA.
- **Prometheus** — the ecosystem's monitoring system for time-series metrics.
- **Log aggregation** — shipping logs to a central, searchable, durable backend.

# Options and Trade-offs

| Signal / question | Use | Not this | Why |
| ----------------- | --- | -------- | --- |
| "What did the app print?" | Logs (`kubectl logs`, aggregation) | Metrics | Logs carry messages and stack traces; metrics are just numbers. |
| "How is CPU/latency trending?" | Metrics (metrics-server / Prometheus) | Logs | Metrics are sampled over time and cheap to chart; logs are not. |
| "Why is the Pod Pending / restarting?" | Events (`kubectl describe`) | Logs | The control plane's actions (scheduling, pulls, OOMKills) appear as events, not app logs. |
| Keeping data for later | Aggregation (central logging, Prometheus) | `kubectl logs`/`get events` | The built-in commands are ephemeral; aggregation gives retention and search. |

# Worked Example

Diagnose a failing Pod using the right signal at each step:

```text
Symptom: the "web" Pod is not serving.
1. kubectl get pods            → STATUS: CrashLoopBackOff, RESTARTS: 5   (a status hint)
2. kubectl describe pod web    → Events: "Back-off restarting failed container",
                                 "Liveness probe failed"   (EVENTS = what the cluster did)
3. kubectl logs web --previous → the app's stack trace before it crashed   (LOGS = what it said)
4. kubectl top pod web         → near its memory limit just before crashes  (METRICS = performance)
Conclusion: an OOM under load — visible across events (restart), logs (trace), and metrics (memory).
```

Each signal contributed a piece: events framed *what happened*, logs gave the *why*, metrics gave the
*trend*.

# Real World Analogy

Observability is an **aircraft cockpit**. The **metrics** are the **gauges** — altitude, airspeed, fuel,
engine temperature — read continuously so the crew sees trends and rates of change. The **logs** are the
**flight recorder ("black box")** — a detailed narrative of exactly what happened and what the systems
reported, invaluable when reconstructing an incident. The **events** are the **annunciator warning
lights** that flash when the aircraft does something notable — gear deployed, stall warning, an alarm.
A pilot uses all three: gauges to fly by, warning lights to react to, and the recorder to explain the
flight afterward. And because the cockpit only shows *now*, serious operations record everything to the
ground (aggregation) so the flight can be analysed later.

# Examples

## Example 1 — Basic: reading logs after a crash

A Pod restarted. `kubectl logs web --previous` shows the crashed container's final output — the actual
error — which the current (restarted) container's logs would not contain.

**Why this works:** `--previous` reaches the last terminated container, where the failure was recorded.

## Example 2 — Real-world: metrics that outlive a Pod

A team runs Prometheus to scrape app and cluster metrics. When a Pod is replaced, its metrics history
remains in Prometheus, so they can chart last week's latency spike even though those Pods are long gone.

**Why this works:** aggregated time-series storage decouples metric history from the ephemeral Pods that
produced it.

## Example 3 — Pitfall: relying on kubectl logs for the record

An outage is investigated a day later, but the Pods were recreated and `kubectl logs` shows nothing
from the incident — the logs were on nodes that have since been replaced.

**Why this bites:** `kubectl logs` is ephemeral. Without central log aggregation, the evidence is gone.
Ship logs to a durable backend.

# Common Mistakes

- **Using logs for questions events answer** (or vice versa) — scheduling/OOM issues are in events.
- **Relying on `kubectl logs`/`get events` for history** — both are ephemeral; aggregate them.
- **Writing logs to files inside the container** instead of stdout/stderr, so collectors miss them.
- **Assuming `kubectl top` keeps history** — metrics-server shows *current* usage, not trends.

# Best Practices

- Have apps **log to stdout/stderr** and ship logs to a **central, searchable** backend.
- Run **metrics-server** for `kubectl top`/HPA, and a monitoring system (e.g. **Prometheus + Grafana**)
  for metric history and alerts.
- Reach for the **right signal**: events for cluster actions, logs for app messages, metrics for trends.
- Remember `--previous` for crashed containers, and **export events** you may need for post-mortems.

# Summary

- **Logs** (what the app said), **metrics** (performance over time), and **events** (what the control
  plane did) are the three observability signals — each answers a different question.
- Read logs with **`kubectl logs`** (`--previous` for a crashed container); read events with
  **`kubectl describe`**/`get events`.
- **metrics-server** gives current CPU/memory (`kubectl top`, HPA); **Prometheus** keeps time-series
  metrics for trends and alerts.
- All three are **ephemeral by default** — **aggregate** them centrally for retention, search, and
  post-mortems.
- Match the signal to the question to debug fast.

# Flash Cards

Q: What do logs, metrics, and events each tell you?
A: Logs are what the app wrote (messages, stack traces); metrics are numeric measurements over time (CPU, latency); events are what the control plane did to objects (scheduled, pulled, OOMKilled).

Q: Why can kubectl logs fail to show an incident from yesterday?
A: Container logs are ephemeral — they live on the node and are lost when the Pod is deleted or the node is replaced. You need central log aggregation for retention.

Q: What does metrics-server provide, and how does it differ from Prometheus?
A: metrics-server provides current CPU/memory (for kubectl top and the HPA), not history. Prometheus scrapes and stores time-series metrics so you can chart trends and alert over time.

Q: Which command and signal explain why a Pod is stuck Pending or restarting?
A: kubectl describe pod (the Events section) — scheduling failures, image-pull errors, probe failures, and OOMKills appear as Events, not in the app's logs.

Q: How do you read the logs of a container that already crashed and restarted?
A: kubectl logs <pod> --previous — it returns the previous (terminated) container's logs, where the failure was recorded, rather than the fresh one.

Q: Why must observability signals be aggregated?
A: Logs, metrics (via kubectl top), and events are all ephemeral by default. Aggregating them into durable systems gives retention, search, trends, and alerting — the basis for real operations.

# Exercises

### Easy
For each question, name the signal you would use: (a) "what error did the app throw?", (b) "is CPU
trending up over the last hour?", (c) "why is the Pod Pending?". Justify each in a few words.

### Medium
A Pod is in CrashLoopBackOff. Write the exact sequence of kubectl commands you would run to find the
cause, and say what each one reveals (status, events, previous logs, current usage).

### Challenging
Design a minimal observability setup for a small production cluster: how you would collect and retain
logs, metrics, and events, which components you would run, and one failure that each of the three
signals would help you catch.

# Further Reading

- Kubernetes — *Logging Architecture*: <https://kubernetes.io/docs/concepts/cluster-administration/logging/>
- Kubernetes — *Resource Metrics Pipeline*: <https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/>
- Kubernetes — *Events in Debugging*: <https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/>
- Kubernetes — *Tools for Monitoring Resources*: <https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-usage-monitoring/>
