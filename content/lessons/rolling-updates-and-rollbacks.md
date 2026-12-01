---
slug: rolling-updates-and-rollbacks
title: "Rolling updates and rollbacks"
topic: deployment-basics
kind: task
summary: "Ship a new version of the café's API without stopping it: rolling updates step by step, maxSurge and maxUnavailable, a stuck rollout, history and undo."
goal: "Roll the API from 1.0 to 1.1, explain maxSurge and maxUnavailable, follow a rollout, spot a stuck one, read the history and roll back."
requires: [deployments-and-replicasets]
api: ["kubectl rollout status", "kubectl rollout history", "kubectl rollout undo"]
tags: [deployments, rolling-update, rollback, revisions]
related: [deployments-and-replicasets, probes, pod-termination]
---
## Why you need it

> **Key idea:** a new version should **replace** the old one bit by bit, never all at once.

The café adds flat white to the menu. In the Docker course, a new version meant stopping the old
container and starting the new one, with a gap in between where no orders came through. With three
copies of the API on Kubernetes, there's a better way: swap them one at a time, so some copies always
serve customers.

That's a **rolling update**, and it's what a Deployment does by default. And if the new version turns
out to be broken, the same mechanism takes you back.

## Rolling updates

> **Key idea:** a rollout starts when the **Pod template** changes, and only then.

The docs are precise about the trigger: a rollout happens "if and only if the Deployment's Pod template
(that is, `.spec.template`) is changed", for example a new image or new labels. Changing `replicas` is
not a rollout; it just adds or removes Pods.

When the template changes, the Deployment creates a **new ReplicaSet** for the new template (lesson
6.1), then scales it up while scaling the old one down. Two settings control the pace:

- **`maxSurge`**: how many Pods may exist **above** the desired count during the update. Default 25%,
  rounded up.
- **`maxUnavailable`**: how many Pods may be **missing** below the desired count. Default 25%,
  rounded down.

For the café's 3 replicas, 25% surge rounds up to 1 and 25% unavailable rounds down to 0. So there are
always at least 3 Pods available and never more than 4: exactly the docs' example for 3 replicas.

```sequence
@steps
actor old: ReplicaSet | cafe-api 1.0 @neutral
actor dep: Deployment | cafe-api @primary
actor new: ReplicaSet | cafe-api 1.1 @amber
note old: 3 Pods running 1.0
= Before the update: 3 of 3 available.
dep -> new: scale up to 1
= maxSurge allows one extra Pod: 4 in total.
note new: 1 Pod ready
= The new Pod is ready, so the Deployment may now remove an old one.
dep -> old: scale down to 2
= Back to 3 Pods. Never fewer than 3 available, because maxUnavailable is 0.
dep -> new: scale up to 3, one at a time
= The same step repeats: one new up, one old down.
note old: 0 Pods: kept for rollback
= The old ReplicaSet stays, scaled to zero. It is the record that makes a rollback possible.
```

Both values can be numbers or percentages, and they can't both be 0. The other strategy,
**`Recreate`**, deletes all old Pods before creating new ones: a short outage, but never two versions
at once.

## Ready means "started", for now

> **Key idea:** without health checks, a Pod counts as ready as soon as it **starts**.

"The new Pod is ready" carries the whole rolling update. The docs say that if a container has no
readiness check, the kubelet treats the result as success. So right now a café Pod counts as ready the
moment its container is running, even if the API inside needs a few more seconds or is broken. Chapter
9 adds health checks so that "ready" means "really answering orders".

## Try it

**Step 1. Build and load version 1.1.** Add a fourth item to the menu in `server.js`:

```javascript
// cafe-api/server.js (part)
const menu = [
  { id: "latte", name: "Latte", price: 3.5 },
  { id: "scone", name: "Scone", price: 2.8 },
  { id: "tea", name: "Tea", price: 2.2 },
  { id: "flat-white", name: "Flat white", price: 3.6 },
];
```

```bash
docker build -t cafe-api:1.1 cafe-api
kind load docker-image cafe-api:1.1 --name cafe
```

**Step 2. Change the file and record why.** In `k8s/api-deployment.yaml`, set the image to
`cafe-api:1.1`, and add an annotation to the Deployment's `metadata`. The docs explain that the
`kubernetes.io/change-cause` annotation is copied to the revision as its `CHANGE-CAUSE`:

```yaml
# k8s/api-deployment.yaml (part)
metadata:
  name: cafe-api
  namespace: cafe
  annotations:
    kubernetes.io/change-cause: "flat white on the menu"
```

**Step 3. Apply and follow the rollout.**

```bash
kubectl apply -f k8s/api-deployment.yaml
kubectl rollout status deployment/cafe-api -n cafe
```

`rollout status` waits and reports progress, something like the docs' example:

```text
Waiting for rollout to finish: 2 out of 3 new replicas have been updated...
deployment "cafe-api" successfully rolled out
```

`kubectl get rs -n cafe` now shows two ReplicaSets: the new one with 3 Pods, the old one with 0.

**Step 4. Break it.** Set the image to `cafe-api:1.2`, a tag that was never loaded, and apply. The
docs show what happens with a typo like this: the rollout gets stuck at `Waiting for rollout to
finish: 1 out of 3 new replicas have been updated...`. One new Pod is in `ImagePullBackOff` (lesson
4.3), and the three old Pods keep serving. The Deployment controller stops scaling up the new
ReplicaSet on its own, because taking an old Pod away would break `maxUnavailable`. Press Ctrl+C to stop
watching.

After `progressDeadlineSeconds` (600 by default), the Deployment reports the rollout as failed, with
the reason `ProgressDeadlineExceeded`, but it doesn't undo anything by itself.

**Step 5. Look at the history and go back.**

```bash
kubectl rollout history deployment/cafe-api -n cafe
kubectl rollout undo deployment/cafe-api -n cafe
```

`history` lists the **revisions**, one per Pod template the Deployment has had, with their
`CHANGE-CAUSE`. `undo` returns to the previous revision and prints `deployment.apps/cafe-api rolled
back`; `--to-revision=N` picks a specific one. Then fix the file too: set the image back to
`cafe-api:1.1`, so the next `apply` doesn't repeat the mistake.

## Revisions

> **Key idea:** a rollback restores only the **Pod template**.

A revision is created only when the Pod template changes, so the docs point out that rolling back
restores just the template, not the number of replicas. The history lives in the old ReplicaSets:
`revisionHistoryLimit` (default 10) decides how many are kept. Delete an old ReplicaSet and that
revision can no longer be rolled back to.

> **You might think:** `kubectl rollout undo` also puts back the old file.
>
> **Actually:** it changes only the live Deployment. Your file in Git still says the broken version,
> and the next `apply` would bring it back. Always fix the file as well.

## Common mistakes

- **Changing the tag without loading the image.** The rollout stalls in `ImagePullBackOff`. Old Pods
  keep serving, so it's safe, but it never finishes.
- **Reusing a tag for new code.** If `1.1` already exists on the nodes, the default pull policy keeps
  the old image. Every build gets a new tag.
- **Expecting scaling to create a revision.** Only template changes do.
- **Undoing without fixing the file.** The next `apply` re-applies the bad version.

## Recap

- Changing `.spec.template` starts a rolling update: a new ReplicaSet scales up as the old scales down.
- `maxSurge` (default 25%, rounded up) and `maxUnavailable` (25%, rounded down) set the pace.
- `Recreate` stops everything first; `RollingUpdate` is the default.
- `kubectl rollout status` follows a rollout; a bad image stalls it while old Pods keep running.
- `rollout history` lists revisions; `rollout undo` restores the previous Pod template.

**You now know how to update the café's API without stopping it, and how to back out.** Next,
chapter 7 gives the API a stable address with a Service, starting with lesson 7.1.
