---
id: lesson-15
slug: rolling-updates-and-rollbacks
title: "Rolling Updates and Rollbacks"
level: intermediate
order: 15
duration: 20
tags:
  - rollout
  - rolling-update
  - rollback
  - strategy
  - deployment
summary: "How a Deployment ships a new version without downtime — the RollingUpdate strategy with maxSurge and maxUnavailable, how readiness probes gate progress, the Recreate strategy for versions that cannot coexist, and how to watch, pause, and roll back a rollout when something goes wrong."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain how a **rolling update** replaces Pods gradually with no downtime.
- Tune a rollout with **maxSurge** and **maxUnavailable**.
- Explain how **readiness probes** gate a rollout's progress.
- Choose between the **RollingUpdate** and **Recreate** strategies.
- **Watch, pause, and roll back** a rollout with `kubectl rollout`.

# Why It Matters

Shipping a new version is the riskiest routine thing you do. Do it wrong and you get downtime or a
broken release with no way back. Deployments make updates *safe by default*: they replace Pods
gradually, keep the app available throughout, and let you roll back in one command. Understanding the
knobs — and how readiness probes protect you — is what lets you deploy confidently, many times a day.

# Concept Explanation

### The rolling update

When you change a Deployment's Pod **template** (Lesson 7) — most often the image — the Deployment does
**not** replace everything at once. It creates a **new ReplicaSet** for the new version and shifts
capacity from old to new **gradually**: scale the new one up a little, scale the old one down a little,
repeat, until all Pods are new. Throughout, enough Pods stay up to serve traffic. This is the default
**RollingUpdate** strategy.

Two knobs control the pace:

- **`maxSurge`** — how many **extra** Pods (above the desired count) may exist during the update. Higher
  = faster, more temporary capacity used.
- **`maxUnavailable`** — how many Pods may be **unavailable** during the update. Higher = faster, less
  headroom. (Both default to **25%**.)

```yaml
spec:
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 25%
      maxUnavailable: 25%
```

### Readiness probes gate the rollout

The rollout only counts a new Pod as progress once it is **Ready** (Lesson 12). So if the new version's
Pods never become ready — a bad image, a crash on start, a failing readiness probe — the rollout
**stalls** instead of tearing down the working old Pods. `maxUnavailable` guarantees a floor of
available Pods while this happens. **This is why a readiness probe is your safety net during
deployments:** without one, Kubernetes would consider a just-started (but not actually working) Pod as
"good" and keep going.

### Recreate: when versions cannot coexist

Sometimes the old and new versions **must not run at the same time** (e.g. an incompatible database
schema, or a singleton). The **Recreate** strategy terminates **all** old Pods first, then creates the
new ones. It is simple and avoids version overlap, but it causes **downtime** during the swap. Use it
only when overlap is truly unacceptable.

### Watching, pausing, and rolling back

```bash
kubectl set image deployment/web web=web:2.0   # trigger a rolling update
kubectl rollout status deployment/web          # watch progress; blocks until done or failed
kubectl rollout history deployment/web         # list revisions
kubectl rollout undo deployment/web            # roll back to the previous revision
kubectl rollout undo deployment/web --to-revision=3   # roll back to a specific one
kubectl rollout pause deployment/web           # freeze mid-rollout (e.g. to observe a canary)
kubectl rollout resume deployment/web          # continue
kubectl rollout restart deployment/web         # restart Pods (e.g. to pick up a changed Secret)
```

The Deployment keeps a history of ReplicaSets (bounded by **`revisionHistoryLimit`**, default 10), and
a rollback is really just "scale the previous ReplicaSet back up and the current one down" — the same
rolling mechanism, in reverse. Recording a **`kubernetes.io/change-cause`** annotation makes the history
readable.

### Advanced release patterns

**Canary** (send a little traffic to the new version first) and **blue-green** (stand up the new
version fully, then switch) are not distinct Deployment strategies. You approximate them with multiple
Deployments and label/Service tricks, or with dedicated tools (e.g. Argo Rollouts, Flagger). For most
apps, a plain RollingUpdate with a good readiness probe is enough.

# Key Terminology

- **Rolling update** — replacing Pods gradually (new ReplicaSet up, old down) with no downtime.
- **maxSurge** — extra Pods allowed above desired during an update.
- **maxUnavailable** — Pods allowed to be unavailable during an update.
- **Recreate** — kill all old Pods, then create new ones (causes downtime, no overlap).
- **Revision** — a recorded version of the Deployment (a ReplicaSet) you can roll back to.
- **revisionHistoryLimit** — how many old ReplicaSets to keep for rollback.
- **change-cause** — an annotation recording why a revision was made.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Update strategy | RollingUpdate | Recreate | RollingUpdate for zero-downtime (the default); Recreate only when old and new versions must not run together. |
| Rollout speed | Low maxSurge/maxUnavailable | High maxSurge/maxUnavailable | Higher is faster but uses more temporary capacity or reduces headroom; lower is safer and slower. |
| Bad release recovery | Fix forward | `kubectl rollout undo` | Roll back immediately to restore service, then diagnose; fix-forward only if the fix is trivial and quick. |
| Canary/blue-green | Plain RollingUpdate | Multiple Deployments / a rollout tool | RollingUpdate + readiness for most apps; specialised tooling when you need real traffic-shifted canaries. |

# Worked Example

Ship a version, watch it stall on a bad image, and roll back:

```text
kubectl set image deployment/web web=web:2.0
kubectl rollout status deployment/web
  → new ReplicaSet scales up; but web:2.0 Pods fail their readiness probe
  → rollout STALLS: old Pods stay up (maxUnavailable floor), status shows "waiting"
  → users are unaffected because the working old Pods still serve traffic

kubectl rollout undo deployment/web
  → previous ReplicaSet scales back up, the failed one scales to 0
  → status: successfully rolled back; app fully healthy again
```

The readiness probe stopped a broken version from taking over, and `undo` restored the last good state
in seconds.

# Real World Analogy

A rolling update is like **replacing every bus on a route without stranding passengers**. You do not
pull the whole fleet off the road at once; you bring one new bus into service, retire one old bus,
and repeat, so there is always a bus at every stop. **`maxSurge`** is how many *extra* buses you allow
on the road during the switch; **`maxUnavailable`** is how many stops you will tolerate briefly
uncovered. A new bus only "counts" once it is actually carrying passengers (the **readiness** check) —
if it breaks down at the depot, you simply keep running the old ones. If the new model turns out
faulty, you **roll back** by putting the trusty old buses back on the road. **Recreate**, by contrast,
is taking every bus off at midnight and rolling out the new fleet — fine only if no one needs a ride
during the gap.

# Examples

## Example 1 — Basic: a zero-downtime image bump

You change `web:1.0` to `web:1.1`. The Deployment brings up new Pods, waits for each to pass readiness,
and retires old ones — all while the site stays up.

**Why this works:** capacity shifts gradually and only advances as new Pods become ready, so there is
always a serving set.

## Example 2 — Real-world: pausing to observe a change

Before a big rollout, an engineer runs `kubectl rollout pause`, lets a couple of new Pods take traffic,
watches metrics, then `resume`s. If the new Pods looked bad, they would `undo` instead.

**Why this works:** pause/resume gives a manual checkpoint mid-rollout — a simple, built-in way to
sanity-check before going all the way.

## Example 3 — Pitfall: no readiness probe on a bad release

A Deployment without a readiness probe rolls out an image that starts but immediately errors. Kubernetes
counts the started Pods as "available" and tears down the old ones — now every Pod is broken and the app
is down.

**Why this bites:** without readiness, "started" is mistaken for "working", so the safety gate is gone.
A readiness probe would have stalled the rollout and kept the old Pods serving.

# Common Mistakes

- **Deploying without a readiness probe**, removing the gate that protects a rollout from a bad version.
- **Using Recreate by habit**, causing downtime when RollingUpdate would have been fine.
- **Setting maxUnavailable too high**, leaving too few Pods to serve during the update.
- **Fixing forward under pressure** when `kubectl rollout undo` would restore service instantly.

# Best Practices

- Keep the default **RollingUpdate** with a solid **readiness probe** on every serving workload.
- Tune **maxSurge/maxUnavailable** to your capacity and availability needs; start conservative.
- Watch every rollout with **`kubectl rollout status`**, and know **`undo`** cold for fast recovery.
- Record a **change-cause** so `rollout history` tells you what each revision was.

# Summary

- A **rolling update** replaces Pods gradually (new ReplicaSet up, old down) for **zero downtime**,
  paced by **maxSurge** and **maxUnavailable** (default 25% each).
- **Readiness probes gate** the rollout: it only advances as new Pods become ready, so a bad version
  **stalls** instead of taking over.
- **Recreate** kills all old Pods first (downtime, no overlap) — for versions that cannot coexist.
- Use `kubectl rollout` to **status/history/undo/pause/resume/restart**; rollback reuses the previous
  ReplicaSet.
- Canary/blue-green are patterns built with extra Deployments or tools, not a single strategy field.

# Flash Cards

Q: How does a rolling update avoid downtime?
A: The Deployment creates a new ReplicaSet and shifts capacity gradually — scaling the new one up and the old one down — while keeping enough Pods available to serve traffic.

Q: What do maxSurge and maxUnavailable control?
A: maxSurge is how many extra Pods (above desired) may exist during an update; maxUnavailable is how many may be unavailable. Together they pace the rollout (both default to 25%).

Q: How do readiness probes protect a rollout?
A: The rollout only counts a new Pod as progress once it is Ready. If new Pods never become ready, the rollout stalls and keeps the old Pods serving instead of tearing them down.

Q: When would you use the Recreate strategy instead of RollingUpdate?
A: When the old and new versions must not run at the same time (e.g. incompatible schema). Recreate kills all old Pods first, then creates new ones — accepting downtime to avoid overlap.

Q: How do you roll back a bad Deployment?
A: kubectl rollout undo deployment/<name> (optionally --to-revision=N). It scales the previous ReplicaSet back up and the current one down — the rolling mechanism in reverse.

Q: What does kubectl rollout pause/resume let you do?
A: Freeze a rollout partway (e.g. after a couple of new Pods take traffic) to observe, then continue — a built-in manual checkpoint, useful for a simple canary-style check.

# Exercises

### Easy
Write a Deployment strategy block for RollingUpdate with maxSurge 1 and maxUnavailable 0. Explain in
one sentence what "maxUnavailable 0" guarantees during an update.

### Medium
Describe, step by step, what happens when you `kubectl set image` to a new tag whose Pods fail their
readiness probe. Explain why users are unaffected and what single command restores the previous version.

### Challenging
Your app cannot run two versions at once because of a database migration. Decide between Recreate and a
more elaborate migration approach, list the trade-offs (downtime vs. complexity), and describe how you
would still make the change reversible.

# Further Reading

- Kubernetes — *Deployments: Updating a Deployment*: <https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#updating-a-deployment>
- Kubernetes — *Deployments: Rolling Back*: <https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-back-a-deployment>
- Kubernetes — *Performing a Rolling Update (tutorial)*: <https://kubernetes.io/docs/tutorials/kubernetes-basics/update/update-intro/>
- Kubernetes — *kubectl rollout*: <https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#rollout>
