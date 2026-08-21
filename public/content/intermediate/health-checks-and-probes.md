---
id: lesson-12
slug: health-checks-and-probes
title: "Health Checks: Liveness, Readiness, and Startup Probes"
level: intermediate
order: 12
duration: 20
tags:
  - probes
  - liveness
  - readiness
  - startup
  - health
summary: "How Kubernetes knows whether your container is healthy and ready — the three probe types: liveness (restart if it fails), readiness (remove from Service traffic if it fails), and startup (protect slow starters) — the ways probes check (HTTP, TCP, exec, gRPC), and how to tune them without causing restart loops."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain what **liveness**, **readiness**, and **startup** probes each do — and how they differ.
- Choose a probe **mechanism**: HTTP, TCP, exec command, or gRPC.
- Tune probe **timing** (`initialDelaySeconds`, `periodSeconds`, `failureThreshold`).
- Use a **startup probe** to protect slow-starting apps.
- Avoid the classic pitfalls: aggressive liveness probes and dependency-coupled checks.

# Why It Matters

Kubernetes self-heals, but it needs to know *what "healthy" means* for your app. Without probes, a
hung process keeps receiving traffic and never restarts, and a Pod gets traffic before it is ready to
serve. Probes are how you tell the cluster "restart me if I'm broken" and "don't send me traffic until
I'm ready" — turning generic self-healing into behaviour tuned to your application. Get them subtly
wrong, though, and you can cause restart loops or drop traffic, so precision matters.

# Concept Explanation

### The three probes

A **probe** is a periodic check the **kubelet** runs against a container. There are three kinds, each
with a different consequence when it fails:

- **Liveness probe** — "Is the container still working?" If it **fails**, the kubelet **restarts the
  container**. Use it to recover from unrecoverable states like a deadlock, where the process is up but
  wedged.
- **Readiness probe** — "Is the container ready to serve requests?" If it **fails**, the Pod is
  **removed from its Service's endpoints** (it stops receiving traffic) — but it is **not restarted**.
  Use it for temporary "not ready" states: warming a cache, waiting on a dependency, or shedding load.
- **Startup probe** — "Has the application finished starting?" Until it **succeeds**, the liveness and
  readiness probes are **held off**. Use it for slow starters so a long boot is not mistaken for a
  failure and killed.

The crucial contrast: **liveness failing restarts; readiness failing only stops traffic.** Confusing
the two is the most common probe mistake.

```text
   Liveness  fails ──▶ kubelet RESTARTS the container
   Readiness fails ──▶ Pod removed from Service endpoints (no traffic), NOT restarted
   Startup   fails ──▶ keep waiting; liveness/readiness stay disabled until it passes
```

### How a probe checks

Each probe uses one mechanism:

- **`httpGet`** — an HTTP GET to a path/port; a 2xx/3xx response is healthy. The most common for web
  apps.
- **`tcpSocket`** — can a TCP connection be opened on a port? Good for non-HTTP servers.
- **`exec`** — run a command in the container; exit code 0 is healthy. Flexible but heavier.
- **`grpc`** — a gRPC health check, for gRPC services.

### Tuning the timing

Probes share timing fields:

- **`initialDelaySeconds`** — wait this long after the container starts before probing.
- **`periodSeconds`** — how often to probe.
- **`timeoutSeconds`** — how long to wait for a response.
- **`failureThreshold`** — consecutive failures before acting (restart / remove from endpoints).
- **`successThreshold`** — consecutive successes before considering it healthy again.

```yaml
    livenessProbe:
      httpGet: { path: /healthz, port: 8080 }
      initialDelaySeconds: 10
      periodSeconds: 10
      failureThreshold: 3          # ~30s of failures before a restart
    readinessProbe:
      httpGet: { path: /ready, port: 8080 }
      periodSeconds: 5
    startupProbe:
      httpGet: { path: /healthz, port: 8080 }
      failureThreshold: 30
      periodSeconds: 10            # allows up to ~300s to start before liveness kicks in
```

### Getting probes right

- **Liveness should test only the app itself**, not its dependencies. If your liveness probe fails when
  the *database* is down, Kubernetes will restart your healthy app pointlessly — and repeatedly. Check
  downstream dependencies in **readiness** (stop taking traffic) instead of **liveness** (restart).
- **Do not make liveness too aggressive.** A short timeout or low failure threshold on a busy app can
  trigger restart loops (`CrashLoopBackOff`). Give it headroom.
- **Use a startup probe for slow boots** rather than a huge `initialDelaySeconds` on liveness — it is
  the purpose-built tool and keeps liveness responsive once the app is up.

# Key Terminology

- **Probe** — a periodic health check the kubelet runs against a container.
- **Liveness probe** — if it fails, the container is **restarted**.
- **Readiness probe** — if it fails, the Pod is **removed from Service endpoints** (no traffic).
- **Startup probe** — holds off liveness/readiness until the app has started.
- **failureThreshold / periodSeconds** — how many failures, how often, before acting.
- **CrashLoopBackOff** — the state of a container repeatedly failing and restarting.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Which probe for "database is down" | Liveness | Readiness | Readiness — stop taking traffic without restarting. Liveness would restart a healthy app repeatedly. |
| Probe mechanism | httpGet | exec | httpGet for web apps (cheap, standard); exec when there is no HTTP endpoint but a command can judge health (heavier). |
| Slow-starting app | Big initialDelaySeconds on liveness | Startup probe | Startup probe — it protects the boot without dulling liveness afterwards. |
| Liveness timing | Aggressive (short, low threshold) | Generous headroom | Generous — aggressive liveness causes restart loops on busy apps. |

# Worked Example

Trace how the three probes behave for a slow app whose database briefly goes away:

```text
t=0    container starts; startupProbe begins; liveness & readiness are DISABLED
t=40s  startupProbe succeeds → liveness & readiness now active
t=41s  readinessProbe passes → Pod added to Service endpoints, gets traffic
t=90s  database goes down; app's /ready returns 503
       → readinessProbe FAILS → Pod removed from endpoints (no traffic), NOT restarted
t=150s database recovers; /ready returns 200 again
       → readinessProbe passes → Pod back in endpoints, serving again
       (liveness /healthz stayed green the whole time, so no restart happened)
```

Because the dependency check was in **readiness**, the app kept its place and simply stopped taking
traffic while the database was down — no needless restarts.

# Real World Analogy

Think of a **shop**. The **readiness** probe is the **"Open / Closed" sign**: when the shop is not
ready — still restocking, or the supplier truck hasn't arrived — it flips to "Closed" and customers
(traffic) are turned away, but the shop is not demolished. The **liveness** probe is the **safety
inspector** who checks whether the shop is fundamentally broken (lights off, nobody responding); if so,
they shut it down and a fresh one is opened in its place (a restart). The **startup** probe is the
**"Opening soon — setting up" sign** during fit-out: while it is up, neither customers nor the
inspector bother the shop, so a long setup is not mistaken for a failure.

# Examples

## Example 1 — Basic: a readiness probe gates traffic

A web app exposes `/ready`. Its readiness probe hits that path; only when it returns 200 does the Pod
join the Service's endpoints. During a rollout, new Pods take traffic only once ready.

**Why this works:** readiness ties "in the load balancer" to "actually able to serve", so users never
hit a Pod that is not ready.

## Example 2 — Real-world: a startup probe for a slow JVM app

An app takes ~2 minutes to warm up. Without protection, an aggressive liveness probe would restart it
mid-boot forever. A startup probe with a high `failureThreshold` gives it time; once it passes, liveness
takes over normally.

**Why this works:** the startup probe covers the boot window, then hands off to a responsive liveness
probe.

## Example 3 — Pitfall: liveness that checks the database

A team points the **liveness** probe at an endpoint that also checks the database. The database has a
brief blip, every replica's liveness fails, and Kubernetes restarts all of them at once — turning a
minor dependency hiccup into a full outage.

**Why this bites:** liveness failing means *restart*. Dependency health belongs in **readiness** (stop
traffic), not liveness (restart). Liveness should test only the app itself.

# Common Mistakes

- **Checking dependencies in the liveness probe**, causing mass restarts when a downstream blips.
- **Making liveness too aggressive** (short timeouts, low thresholds), triggering restart loops.
- **Using a giant `initialDelaySeconds`** instead of a startup probe for slow boots.
- **Omitting a readiness probe**, so Pods receive traffic before they can serve (especially during
  rollouts).

# Best Practices

- Add a **readiness** probe to every serving workload so traffic only reaches ready Pods.
- Keep **liveness** simple and self-contained — test the app, not its dependencies — with generous
  timing.
- Use a **startup** probe for slow starters instead of inflating liveness delays.
- Give probes lightweight, dedicated endpoints (e.g. `/healthz`, `/ready`) that reflect real health.

# Summary

- Probes tell Kubernetes what "healthy" and "ready" mean for your container.
- **Liveness** fail → **restart**; **readiness** fail → **removed from Service traffic** (no restart);
  **startup** holds off the other two until the app has started.
- Probes check via **httpGet**, **tcpSocket**, **exec**, or **grpc**, tuned with `initialDelaySeconds`,
  `periodSeconds`, and `failureThreshold`.
- Put **dependency checks in readiness**, not liveness, and keep liveness un-aggressive to avoid restart
  loops.
- Use a **startup probe** for slow-starting apps rather than a large liveness delay.

# Flash Cards

Q: What happens when a liveness probe fails versus a readiness probe?
A: A failing liveness probe makes the kubelet restart the container; a failing readiness probe removes the Pod from its Service's endpoints (stops traffic) but does not restart it.

Q: What is a startup probe for?
A: To protect slow-starting apps: until it succeeds, the liveness and readiness probes are disabled, so a long boot is not mistaken for a failure and killed.

Q: Why should dependency checks (like "is the database up?") go in readiness, not liveness?
A: A failing liveness probe restarts the container. If liveness fails because a dependency is down, Kubernetes restarts a healthy app repeatedly. Readiness just stops traffic instead.

Q: Name the four ways a probe can check a container.
A: httpGet (HTTP request), tcpSocket (open a TCP connection), exec (run a command, exit 0 = healthy), and grpc (gRPC health check).

Q: Which probe should every serving workload have, and why?
A: A readiness probe — so a Pod only receives traffic once it can actually serve, which is especially important during rollouts.

Q: How can an aggressive liveness probe cause harm?
A: With short timeouts or a low failure threshold on a busy app, it can repeatedly restart a working container, causing CrashLoopBackOff instead of stability.

# Exercises

### Easy
Write a readiness probe and a liveness probe for a web app using httpGet on `/ready` and `/healthz`
respectively. State in one sentence each what happens when each one fails.

### Medium
An app takes 90 seconds to start. Add a startup probe that allows for that, and explain why this is
better than setting `initialDelaySeconds: 120` on the liveness probe.

### Challenging
A team reports that whenever their database has a brief outage, all app replicas restart at once,
turning a small blip into a big outage. Diagnose the likely probe misconfiguration and describe the
exact fix (which probe, checking what).

# Further Reading

- Kubernetes — *Configure Liveness, Readiness and Startup Probes*: <https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/>
- Kubernetes — *Pod Lifecycle: Container probes*: <https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#container-probes>
- Kubernetes — *Configure Probes (API fields)*: <https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#lifecycle>
