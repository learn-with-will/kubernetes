---
slug: quotas-and-defaults
title: "Quotas and defaults"
topic: compute-resources
kind: task
summary: "Set resource rules for a whole namespace: a LimitRange that fills in defaults and caps containers, and a ResourceQuota that caps the team's total."
goal: "Write a LimitRange with defaults and a maximum, write a ResourceQuota for the cafe namespace, and recognise the errors when a Pod or Deployment breaks either."
requires: [requests-and-limits, qos-and-eviction, namespaces]
api: ["kind: LimitRange", "kind: ResourceQuota", "kubectl describe quota"]
tags: [limitrange, resourcequota, namespaces, resources]
related: [requests-and-limits, qos-and-eviction, rbac]
---
## Why you need it

> **Key idea:** rules for **every** Pod in a namespace, not one manifest at a time.

The café's own manifests now carry requests and limits (lesson 10.1). But the kitchen team is about to
get its own namespace on the same cluster, with its own Pods. One forgotten `resources` block there
means a BestEffort Pod (lesson 10.2); one enormous request means the café's Pods can't be scheduled.

Two namespace-level objects handle this: a **LimitRange** sets per-container defaults and bounds, and a
**ResourceQuota** caps the namespace's total. Both are checked by the API server when objects are
created, so mistakes are refused before anything runs.

## LimitRange

> **Key idea:** a LimitRange **fills in** missing values and **refuses** extreme ones.

```yaml
# k8s/limits.yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: cafe-defaults
  namespace: cafe
spec:
  limits:
    - type: Container
      defaultRequest:
        cpu: 100m
        memory: 128Mi
      default:
        cpu: 500m
        memory: 256Mi
      max:
        memory: 1Gi
```

- **`defaultRequest`**: the request a container gets if it sets none.
- **`default`**: the limit a container gets if it sets none.
- **`max`** (and `min`): bounds every container must stay within.

The docs describe the two steps: first, defaults are applied to Pods that don't set them; then the
constraints are checked, and a Pod that violates them is refused with `403 Forbidden` and an
explanation. With this LimitRange on a Kubernetes 1.37 API server:

- A Pod with no `resources` at all was created with `requests` of `100m`/`128Mi` and `limits` of
  `500m`/`256Mi`, and its QoS class became Burstable instead of BestEffort.
- A Pod asking for a 2Gi memory limit was refused:

```text
pods "big" is forbidden: maximum memory usage per Container is 1Gi, but limit is 2Gi
```

Two details from the docs. LimitRanges are checked "only at Pod admission stage, not on running Pods":
adding one doesn't change Pods that already exist. And don't create two LimitRanges in one namespace:
which defaults win is not deterministic.

## ResourceQuota

> **Key idea:** a ResourceQuota caps the **sum** for the whole namespace.

```yaml
# k8s/quota.yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: cafe-quota
  namespace: cafe
spec:
  hard:
    requests.cpu: "2"
    requests.memory: 2Gi
    limits.memory: 4Gi
    pods: "20"
```

`requests.cpu: "2"` means: across all Pods in the namespace that are not finished, CPU requests may add
up to at most 2 cores. Quotas can also count objects: `pods`, or `count/<resource>` such as
`count/deployments.apps` or `count/secrets`.

The docs explain the rule: if creating or updating something would break a quota, the request is
rejected with `403 Forbidden`. One consequence: once a namespace has a quota on `cpu` or `memory`, every
Pod there **must** state requests or limits for them, or the quota system may reject it. A LimitRange
with defaults (above) solves that, which is why the two are usually used together.

See how much is used:

```bash
kubectl describe quota cafe-quota -n cafe
```

It prints a `Resource / Used / Hard` table, one row per entry in `hard`.

## When a Deployment hits the quota

> **Key idea:** the quota refuses **Pods**, so the Deployment fails quietly.

You don't create Pods directly; ReplicaSets do. So when the café scales its API past the quota, `kubectl
apply` succeeds, and the failure shows up elsewhere. The docs list "insufficient quota" and "limit
ranges" among the reasons a Deployment gets stuck, and show the condition the Deployment then reports,
with a message like:

```text
Error creating: pods "nginx-deployment-4262182780-" is forbidden: exceeded quota: object-counts, requested: pods=1, used: pods=3, limited: pods=2
```

That is the docs' example; for the café, the names and numbers are its own. You'll find it with
`kubectl describe deployment` (a `ReplicaFailure` condition with reason `FailedCreate`) and in the
namespace's events. `READY` stays below the desired count.

> **You might think:** if `kubectl apply` succeeded, all the Pods are running.
>
> **Actually:** apply only stored the Deployment. Pods are created later, by a controller, and that's
> where quota and LimitRange errors appear.

## Try it

**Step 1.** Apply `k8s/limits.yaml` and `k8s/quota.yaml` to the `cafe` namespace.

**Step 2.** Start a Pod without resources and look at what it got:

```bash
kubectl run limits-test --image=cafe-api:2.1 -n cafe
kubectl get pod limits-test -n cafe -o jsonpath='{.spec.containers[0].resources}'
```

The defaults are filled in. Delete the Pod afterwards.

**Step 3.** Scale the API to 25 replicas and watch `kubectl get deployment cafe-api -n cafe`: it stops at
the quota's limit. Find the reason with `kubectl describe deployment cafe-api -n cafe`, then scale back.

## Common mistakes

- **A quota without defaults.** Pods without requests are rejected. Add a LimitRange.
- **Expecting a new LimitRange to change running Pods.** It applies only to Pods created afterwards.
- **Looking for quota errors in `kubectl apply`.** For Deployments, they appear on the ReplicaSet and in
  events.
- **Quotas so tight that rolling updates fail.** A rolling update briefly runs extra Pods (`maxSurge`),
  which count against the quota too.

## Recap

- A LimitRange applies default requests and limits and enforces `min`/`max` per container.
- A ResourceQuota caps the namespace's totals (`requests.cpu`, `limits.memory`, `pods`, `count/...`).
- Both are checked when objects are created; violations get `403 Forbidden`.
- With a cpu/memory quota, every Pod needs requests or limits: pair it with a LimitRange.
- A Deployment over quota shows `ReplicaFailure`/`FailedCreate`, not an apply error.

**You now know how to set resource rules for a whole namespace.** Next, lesson 10.4 investigates an API
that keeps restarting at lunchtime.
