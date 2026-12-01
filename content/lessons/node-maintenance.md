---
slug: node-maintenance
title: "Node maintenance"
topic: scheduling
kind: task
summary: "Take a node out for a patch without taking the café down: cordon, drain and uncordon, PodDisruptionBudgets, and what drain does to each kind of Pod."
goal: "Cordon, drain and uncordon a node, protect the café's API with a PodDisruptionBudget, and explain voluntary versus involuntary disruptions."
requires: [spreading-pods, daemonsets, pod-termination]
api: ["kubectl drain", "kubectl cordon", "kind: PodDisruptionBudget"]
tags: [maintenance, drain, pdb, availability]
related: [spreading-pods, versions-and-upgrades, qos-and-eviction]
---
## Why you need it

> **Key idea:** planned work on a node should be **invisible** to customers.

A security patch for `cafe-worker` needs a reboot. On the café's old single server, that meant a
maintenance window and a closed online shop. With Kubernetes, the Pods on that node can move to the
others first, but only if you move them the right way: one at a time, with enough copies always serving.

Kubernetes splits this into a node-side tool, `kubectl drain`, and an app-side promise, the
**PodDisruptionBudget**, that drain respects.

## Voluntary and involuntary disruptions

> **Key idea:** some outages you **choose**; some just happen.

The docs separate two kinds of disruption:

- **Involuntary**: unavoidable ones, such as a hardware failure, a VM deleted by mistake, a kernel panic,
  a node lost in a network partition, or eviction because a node ran out of resources (lesson 10.2).
- **Voluntary**: actions by the app owner or the cluster administrator, such as deleting a Deployment,
  updating its template, or draining a node for repair or upgrade.

You can't prevent involuntary disruptions, only survive them with spread-out copies (lesson 15.2). Voluntary
ones you can control, and that's what this lesson does.

## Cordon, drain, uncordon

> **Key idea:** **cordon** stops new Pods; **drain** moves existing ones away.

- **`kubectl cordon cafe-worker`** marks the node unschedulable. On a 1.37 API server it printed
  `node/cafe-worker cordoned`, and `kubectl get nodes` added `SchedulingDisabled` to its `STATUS`. Running
  Pods are untouched.
- **`kubectl drain cafe-worker --ignore-daemonsets`** cordons the node and then evicts its Pods. Their
  controllers create replacements on other nodes. The docs say drain respects PodDisruptionBudgets and the
  Pods' graceful termination (lesson 9.3); when it returns without error, the node can be powered down.
- **`kubectl uncordon cafe-worker`** makes the node schedulable again after the work.

kubectl's own help for `drain` spells out what happens to different Pods:

- **DaemonSet Pods** (lesson 12.3): drain won't proceed without `--ignore-daemonsets`, and never deletes
  them, because their controller would just recreate them on the same node.
- **Bare Pods**, not managed by any controller: drain refuses unless you add `--force`, because nothing
  would bring them back.
- **Pods with `emptyDir` data** need `--delete-emptydir-data`, a reminder that that data is lost
  (lesson 11.1).

## PodDisruptionBudgets

> **Key idea:** a PDB says how many copies must **stay up** during voluntary disruptions.

The docs: a PDB "limits the number of Pods of a replicated application that are down simultaneously from
voluntary disruptions". For the café's API, with three replicas:

```yaml
# k8s/api-pdb.yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: cafe-api
  namespace: cafe
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: cafe-api
```

`minAvailable: 2` means at least two API Pods must remain; alternatively `maxUnavailable` says how many may
be missing. `kubectl get pdb -n cafe` shows `MIN AVAILABLE`, `MAX UNAVAILABLE` and `ALLOWED DISRUPTIONS`:
how many Pods may be evicted right now.

How drain respects it: drain uses the **Eviction API**, and the docs say that when an eviction would break a
budget, the API server answers `429 Too Many Requests`. Drain then waits and retries. So with two API Pods
on `cafe-worker` and `minAvailable: 2`, drain evicts one, waits until its replacement is ready elsewhere,
then evicts the other.

What a PDB does **not** cover, in the docs' caution: "deleting deployments or pods bypasses Pod Disruption
Budgets". And node-pressure eviction ignores them too (lesson 10.2). A PDB protects against careful tools,
not against `kubectl delete`.

> **You might think:** a PodDisruptionBudget protects Pods from all disruptions.
>
> **Actually:** only from **voluntary** ones that go through the Eviction API, such as `kubectl drain`.
> Deleting Pods or Deployments directly bypasses it, and hardware failures don't ask.

## Try it

**Step 1.** Apply the PDB above and check `kubectl get pdb -n cafe`.

**Step 2.** See what's on the node: `kubectl get pods -n cafe -o wide --field-selector
spec.nodeName=cafe-worker`.

**Step 3.** Drain it, then watch the API Pods move:

```bash
kubectl drain cafe-worker --ignore-daemonsets
kubectl get pods -n cafe -o wide
```

If the database's Pod was on `cafe-worker`, it can't move: its local volume lives on that node (lesson
15.1), so it stays `Pending` elsewhere until the node returns. That's the price of node-local storage;
cloud volumes can follow the Pod.

**Step 4.** Do the maintenance (here: nothing), then `kubectl uncordon cafe-worker`. New Pods can land
there again; existing ones don't move back by themselves.

## Common mistakes

- **A PDB that allows nothing.** `minAvailable` equal to the replica count means `ALLOWED DISRUPTIONS: 0`, and
  drain waits forever.
- **Forgetting `uncordon`.** The node stays empty and the cluster runs short.
- **Draining two nodes at once.** Do one at a time and let Pods settle in between.
- **Bare Pods in production.** Drain refuses or, with `--force`, loses them for good.

## Recap

- Involuntary disruptions just happen; voluntary ones (drains, updates, deletions) you control.
- `kubectl cordon` stops new Pods; `drain` cordons and evicts; `uncordon` reopens the node.
- Drain needs `--ignore-daemonsets`, refuses bare Pods without `--force`, and asks before losing
  `emptyDir` data.
- A PodDisruptionBudget (`minAvailable` or `maxUnavailable`) limits voluntary evictions; blocked evictions get
  `429`.
- Direct deletions and node-pressure evictions bypass PDBs.

**You now know how to service a node without closing the café.** Next, chapter 16 adds and removes API copies
automatically, starting with lesson 16.1.
