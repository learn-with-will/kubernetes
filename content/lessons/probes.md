---
slug: probes
title: "Probes"
topic: health-checks
kind: concept
summary: "How Kubernetes checks a container: liveness, readiness and startup probes, what a failure of each one does, the four ways to check, and the timing fields."
goal: "Tell liveness, readiness and startup probes apart by what their failure does, choose a check mechanism, and work out a probe's timing from its fields."
requires: [pod-lifecycle, services, rolling-updates-and-rollbacks]
api: ["livenessProbe", "readinessProbe", "startupProbe"]
tags: [probes, health-checks, liveness, readiness, startup]
related: [probe-design, pod-termination, container-keeps-restarting]
---
## Why you need it

> **Key idea:** "running" doesn't mean "**working**".

So far Kubernetes has known one thing about the café's API: whether its process is running. That's
not enough. The process can be up while the database is unreachable, so every order fails. It can
hang and answer nothing, while `kubectl get pods` cheerfully shows `Running`. And during a rolling
update (lesson 6.2), a new Pod counts as ready the moment it starts, before the API inside has
finished starting.

**Probes** let Kubernetes ask the app itself. The docs describe a probe as a diagnostic that the
kubelet performs periodically on a container, and based on its results, "Kubernetes can restart
unhealthy containers or stop sending traffic to containers that are not ready".

## Three kinds of probe

> **Key idea:** each probe answers a **different question**, and its failure does a different thing.

| Probe | Question | On failure |
|---|---|---|
| Liveness | is it still working at all? | the kubelet restarts the container |
| Readiness | can it take requests right now? | the Pod is taken out of its Services |
| Startup | has it finished starting? | the kubelet restarts the container |

**Liveness** is for an app that is stuck but not dead. The docs' example is a deadlock: the app runs
but can't make progress, and a restart helps. If the process simply crashes on its own when something
goes wrong, the docs point out you don't necessarily need a liveness probe: the restart policy (lesson
4.2) already handles it.

**Readiness** is about traffic, not life. When it fails, the docs say the controller "removes the Pod's
IP address from the EndpointSlices of all Services that match the Pod". The container keeps running
and keeps being probed; as soon as the probe succeeds again, the Pod gets traffic again. It runs for the
container's whole life, not just at start.

**Startup** protects slow starters. While a startup probe is defined and hasn't succeeded yet,
Kubernetes doesn't run the liveness and readiness probes at all. It runs only during start-up.

What if a container has no probe of a kind? The docs: the kubelet "always considers the result as
`Success`". That is why, until now, a café Pod was "ready" the moment its container started.

> **You might think:** a failed readiness probe restarts the container.
>
> **Actually:** readiness never restarts anything. It only decides whether the Pod receives traffic.
> Restarts come from liveness and startup probes.

## Check mechanisms

> **Key idea:** a probe checks in **one** of four ways.

The docs list four mechanisms, and each probe uses exactly one:

- **`httpGet`**: an HTTP GET to the Pod's IP on a port and path. Any status code from 200 up to (but not
  including) 400 counts as success. The natural choice for the café's API.
- **`tcpSocket`**: success if the port accepts a connection. Useful for programs that don't speak HTTP.
- **`exec`**: runs a command inside the container; exit code 0 is success. The docs warn that it
  starts new processes every time, which costs CPU on busy nodes.
- **`grpc`**: a gRPC health check, for apps that implement that standard.

## Timing

> **Key idea:** a probe acts after **several** failures in a row, never after one.

Five fields control timing. Their defaults, from the docs:

| Field | Default | Meaning |
|---|---|---|
| `initialDelaySeconds` | 0 | wait this long after the container starts |
| `periodSeconds` | 10 | probe this often |
| `timeoutSeconds` | 1 | a probe slower than this has failed |
| `failureThreshold` | 3 | failures in a row before acting |
| `successThreshold` | 1 | successes in a row to count as recovered |

So with the defaults, a container that stops answering is acted on after about `3 × 10` = 30 seconds,
not instantly. For liveness and startup probes, `successThreshold` must be 1.

For slow starters, the docs give a rule: if your container usually takes longer to start than
`initialDelaySeconds + failureThreshold × periodSeconds`, add a startup probe on the same endpoint as
the liveness probe, with a `failureThreshold` high enough for the start. For example, `failureThreshold:
30` with `periodSeconds: 10` allows up to 300 seconds, while the liveness probe keeps its quick
defaults afterwards.

## What it looks like

> **Key idea:** probe failures show up as **events** on the Pod.

The kubelet reports failures as events with the reason `Unhealthy`, visible in `kubectl describe pod`.
The docs' liveness example shows a failure message like `Liveness probe failed: ...` with the reason,
followed by a `Killing` event saying the container "failed liveness probe, will be restarted". The
`RESTARTS` column of `kubectl get pods` counts each restart.

A readiness failure looks different: no restarts, but `READY` shows `0/1` and the Pod's address
disappears from the Service's EndpointSlice (lesson 7.1).

## Common mistakes

- **Using liveness where readiness is meant.** If the problem is "can't serve right now", restarting
  doesn't help; it only adds load.
- **An `initialDelaySeconds` guess instead of a startup probe.** Too short and the container is killed
  while starting; too long and real hangs go unnoticed. Use a startup probe.
- **Expensive probes.** A probe runs every 10 seconds on every Pod; keep it cheap.
- **Forgetting the timeout.** The default is 1 second; a check slower than that counts as failed.

## Recap

- Liveness failure restarts the container; readiness failure removes the Pod from Services; startup
  failure restarts it and holds the other probes back until it succeeds.
- A missing probe counts as success.
- Mechanisms: `httpGet` (200–399 is success), `tcpSocket`, `exec`, `grpc`.
- Defaults: no initial delay, every 10 s, 1 s timeout, 3 failures to act, 1 success to recover.
- Failures appear as `Unhealthy` events; readiness failures show as `READY 0/1`.

**You now know what each probe is for.** Next, lesson 9.2 chooses the right probes for the café's API,
and shows why liveness must never check the database.
