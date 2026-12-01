---
slug: vertical-and-cluster-autoscaling
title: "Vertical and cluster autoscaling"
topic: scaling
kind: concept
summary: "The other ways to scale: bigger or smaller Pods with the VerticalPodAutoscaler, and more or fewer nodes with Cluster Autoscaler or Karpenter."
goal: "Explain the VerticalPodAutoscaler and its update modes, how node autoscalers add and remove nodes, and how the three autoscalers work together."
requires: [horizontal-pod-autoscaler, requests-and-limits, node-maintenance]
api: ["VerticalPodAutoscaler", "updateMode", "Cluster Autoscaler"]
tags: [autoscaling, vpa, cluster-autoscaler, karpenter]
related: [horizontal-pod-autoscaler, requests-and-limits, managed-kubernetes]
---
## Why you need it

> **Key idea:** you can scale **out**, scale **up**, or add **machines**.

The HPA (lesson 16.1) adds API copies at lunchtime. Two questions remain. Are the café's requests right in
the first place? Lesson 10.1 said to measure and adjust, and something could do that continuously. And
what happens when the HPA asks for ten Pods and the two workers are full? The new Pods stay `Pending`.

Kubernetes's answer is two more kinds of autoscaling: **vertical**, which changes the size of Pods, and
**node** (or cluster) autoscaling, which changes the number of machines. Neither is built into a plain
cluster; this lesson explains what they do so you can decide whether you need them.

## Three directions

| Autoscaler | Changes | Built in? |
|---|---|---|
| HorizontalPodAutoscaler | the number of Pods | yes |
| VerticalPodAutoscaler | each Pod's requests and limits | no, an add-on |
| Node autoscaler | the number of nodes | no, depends on the cloud |

## VerticalPodAutoscaler

> **Key idea:** the VPA watches real usage and **recommends** (or applies) better requests.

The docs: the VerticalPodAutoscaler is defined as a custom resource, and "unlike HorizontalPodAutoscaler,
which is part of the core Kubernetes API, VPA must be installed separately". Like the HPA, it needs a
metrics source such as metrics-server.

A VPA object targets a workload, such as the café's API Deployment, and its `updatePolicy.updateMode`
decides what happens with the recommendations. The docs' VPA page lists the modes:

- **`Off`**: recommendations are only stored in the VPA's `status`; nothing changes. A safe way to learn
  what the API really needs.
- **`Initial`**: requests are set only when Pods are created.
- **`Recreate`**: Pods whose requests differ significantly are evicted, and replacements get the new values.
- **`InPlaceOrRecreate`**: change requests without restarting where possible, using in-place resize
  (lesson 10.1), and evict otherwise.
- **`InPlace`**: in-place only; the page marks it alpha in VPA 1.7.0.

The page also says the older `Auto` mode is deprecated since VPA 1.4.0. The VPA is its own project with its
own versions, so check which modes your installed version supports; even the Kubernetes docs are uneven here,
with the general autoscaling page still saying the VPA can't resize in place. The page notes that the
updater respects PodDisruptionBudgets (lesson 15.3).

**With the HPA.** If both scale on the same CPU measurement, they work against each other: the VPA raises
the requests, which lowers the utilization the HPA sees, which removes Pods. A common pattern is the VPA in
`Off` mode to find good requests, with the HPA doing the day-to-day scaling.

## Node autoscaling

> **Key idea:** **Pending** Pods are the signal to add a node; idle nodes are the signal to remove one.

The docs describe node autoscaling in two halves:

- **Provisioning**: if Pods "can't be scheduled on existing Nodes, new Nodes can be automatically added",
  usually by creating cloud virtual machines.
- **Consolidation**: "removing a set of underutilized Nodes", moving their Pods elsewhere, to save cost.

Both look at Pods' **requests**, not their real usage: the docs say consolidation "only considers Pod
resource requests". Requests that are too high keep expensive nodes around; too low, and nodes get
overloaded.

The docs name two node autoscalers sponsored by the Kubernetes project:

- **Cluster Autoscaler** adds or removes nodes in pre-configured **node groups**, usually a cloud provider's
  group of virtual machines, picking the group that best fits the pending Pods.
- **Karpenter** provisions nodes from **NodePool** definitions, choosing machine types to fit the pending
  Pods.

Both need a cloud (or something like it) that can create machines on request. A kind cluster has a fixed
set of nodes, so you can't try them locally; on managed clusters they are usually a setting or an add-on
(chapter 20).

## How they work together

> **Key idea:** **HPA → Pending Pods → node autoscaler** is the usual chain.

The docs describe the combination: as load rises, the HPA creates Pods; if they don't fit, node autoscaling
"should then provision new Nodes to accommodate the new Pods". When load drops, the HPA removes Pods and node
autoscaling consolidates the nodes that are no longer needed.

For the café's lunch rush on a cloud cluster, that means:

1. Orders pour in; API CPU use climbs; the HPA raises replicas from 3 to 8.
2. Three new API Pods don't fit and stay `Pending`.
3. The node autoscaler adds a node; the Pods start there.
4. After lunch, the HPA scales down (after its 5-minute window), and the node autoscaler later removes the
   emptied node, respecting PodDisruptionBudgets as it moves Pods.

> **You might think:** with autoscaling, you don't need to set resources carefully.
>
> **Actually:** every autoscaler here relies on requests: the HPA for utilization, node autoscalers for
> fitting and consolidating. Wrong requests mean wrong scaling.

## Common mistakes

- **HPA and VPA on the same CPU metric.** They fight. Let the VPA recommend and the HPA scale.
- **VPA in `Recreate` on a workload with one Pod.** Each update is an outage; use `Off` or `Initial`.
- **Expecting a node autoscaler on kind.** It needs machines it can create.
- **Requests that don't match reality.** Node autoscalers add or keep nodes based on requests.

## Recap

- Horizontal scaling changes the number of Pods; vertical changes their size; node autoscaling the number of
  machines.
- The VPA is an add-on with update modes from `Off` (recommend only) to `InPlaceOrRecreate`; check your
  version.
- Node autoscalers provision nodes for Pending Pods and consolidate underused ones, based on requests.
- Cluster Autoscaler works with node groups; Karpenter with NodePools.
- Together: the HPA adds Pods, the node autoscaler adds nodes for them, and both scale down after.

**You now know all three directions of scaling.** Next, chapter 17 packages the café's growing folder of
manifests, starting with lesson 17.1: Kustomize.
