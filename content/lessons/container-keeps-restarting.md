---
slug: container-keeps-restarting
title: "A container that keeps restarting"
topic: compute-resources
kind: troubleshoot
summary: "The café's API restarts every few minutes at lunchtime. Tell an OOM kill from a failing liveness probe from a crash, using Last State, events and logs."
goal: "Find why a container keeps restarting from its Last State, exit code, events and previous logs, and fix OOM kills, impatient liveness probes and crashes."
requires: [requests-and-limits, probe-design, pod-wont-start]
api: ["kubectl describe pod", "kubectl logs --previous", "kubectl get events"]
tags: [troubleshooting, oomkilled, liveness, restarts]
related: [requests-and-limits, qos-and-eviction, probes]
---
## What you see

Lunch rush at the café. Orders work, but now and then one fails, and the team notices the API Pods'
`RESTARTS` column climbing:

```bash
kubectl get pods -n cafe -l app=cafe-api
```

Each API Pod shows a few restarts, and sometimes `STATUS` briefly reads `CrashLoopBackOff`. Outside
lunchtime, the counts stop growing. The Pods themselves are not replaced; their **containers** are
restarted in place (lesson 4.2).

## Why it happens

> **Key idea:** a restart always has a **reason**, and Kubernetes records it.

Three things restart a container that has started successfully: the kernel kills it for using too much
memory, the kubelet kills it because its liveness probe failed, or the program exits by itself. They
leave different traces. Start with:

```bash
kubectl describe pod <one API Pod> -n cafe
```

### OOM kill: Last State says OOMKilled

Look under the container for `Last State`, the previous run. The docs' example of a container that went
over its memory limit shows:

```text
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
```

The docs explain the reason: "the container tried to use more memory than its limit". Exit code 137
means the process was killed (128 + signal 9, SIGKILL). At lunchtime the café's API holds more requests
at once, and its memory use climbs past the 256Mi limit from lesson 10.1.

### Liveness probe: events say "will be restarted"

If `Last State` shows another reason, look at the events at the bottom. A failing liveness probe looks
like the docs' example: `Unhealthy` events with a message starting `Liveness probe failed:`, then a
`Killing` event saying the container "failed liveness probe, will be restarted".

Under load, the café's `/health` route may simply answer slower than the probe's default 1-second
`timeoutSeconds` (lesson 9.1). The API isn't stuck, only busy, and the restart makes things worse: a
cascading failure in miniature.

### Crash: the previous logs show an error

If the reason is `Error` with an exit code such as 1, the program ended by itself. Its last words are in
the previous container's log:

```bash
kubectl logs <one API Pod> -n cafe --previous
```

An unhandled error in a rarely used code path, which only lunchtime traffic reaches, is a typical cause.

## How to fix it

> **Key idea:** fix the **cause**; restarting is the symptom.

- **OOMKilled.** First decide whether the API really needs more memory or leaks it. Watch its usage
  over time (`kubectl top pods` from chapter 16). If the need is real, raise the memory limit, and the
  request with it, in the Deployment and roll it out. If usage keeps climbing until it's killed, it's a
  leak: raising the limit only delays the restart; the code needs fixing.
- **Liveness probe too strict.** Give it room: a longer `timeoutSeconds` (for example 3) and the higher
  `failureThreshold` from lesson 9.2. Make sure `/health` does no slow work. Never point liveness at
  anything that depends on load or on the database.
- **Crash.** Fix the code, build a new tag, load it and roll it out. Until then, a readiness probe at
  least keeps a crashing Pod out of the Service between restarts.

Watch it settle:

```bash
kubectl get pods -n cafe -l app=cafe-api --watch
```

`RESTARTS` stops growing. Remember that the back-off (lesson 4.2) is only reset after a container has
run for 10 minutes without problems.

To see the history of the whole namespace in time order:

```bash
kubectl get events -n cafe --sort-by=.metadata.creationTimestamp
```

> **You might think:** a restart count above zero means something is broken right now.
>
> **Actually:** it counts all restarts since the Pod was created. What matters is whether it is still
> growing, and the reason of the last one.

## Recap

- Restarts stay inside the Pod; `describe` shows `Last State` with a reason and exit code.
- `OOMKilled`, exit code 137: the container went over its memory limit. Raise the limit or fix the leak.
- `Liveness probe failed` and `Killing` events: the probe is too strict or checks the wrong thing.
- `Error` with another exit code: the program crashed; read `kubectl logs --previous`.
- Judge by whether `RESTARTS` keeps growing, not by the number itself.

**You now know how to find why a container keeps restarting.** Next, chapter 11 gives the café's database
storage that survives Pods, starting with lesson 11.1: volumes.
