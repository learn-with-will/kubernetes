---
slug: qos-and-eviction
title: "QoS classes and eviction"
topic: compute-resources
kind: concept
summary: "What happens when a node runs short of memory: the three QoS classes, which Pods the kubelet evicts first, and how an eviction differs from an OOM kill."
goal: "Work out a Pod's QoS class from its requests and limits, predict which Pods go first under memory pressure, and tell node-pressure eviction from an OOM kill."
requires: [requests-and-limits, pod-lifecycle]
api: ["status.qosClass", "Guaranteed", "BestEffort"]
tags: [qos, eviction, memory, oom]
related: [requests-and-limits, quotas-and-defaults, container-keeps-restarting]
---
## Why you need it

> **Key idea:** when a node runs out, **someone** has to go.

Requests keep the scheduler from overfilling nodes on paper (lesson 10.1). But containers may use more
than they requested, so a node can still run short in reality: the API leaks memory at lunch, a report
job loads a big table, and the node's memory is gone.

At that point Kubernetes has to remove something to keep the node alive. Which Pods are at risk depends
on the resources you set, and knowing the rules lets you protect what matters most: for the café, the
database.

## QoS classes

> **Key idea:** requests and limits put every Pod in one of **three** classes.

Kubernetes gives every Pod a **Quality of Service (QoS) class**, recorded in its `status.qosClass`. The
docs define them by the Pod's settings:

| Class | When | Risk |
|---|---|---|
| Guaranteed | every container has CPU and memory limits equal to its requests | lowest |
| Burstable | not Guaranteed, but at least one request or limit is set | middle |
| BestEffort | no container has any request or limit | highest |

Two worked examples from a Kubernetes 1.37 API server:

- In a namespace with lesson 10.3's defaults, a Pod with no `resources` got requests and limits filled
  in that weren't equal, and became **Burstable**.
- A Pod with only `limits` (500m CPU, 512Mi memory) got the same values copied into its requests (lesson
  10.1) and became **Guaranteed**.

The café's API, with 100m/128Mi requested and a 256Mi memory limit, is Burstable.

## Node-pressure eviction

> **Key idea:** the kubelet removes Pods **before** the node itself runs out.

The docs describe the kubelet watching memory, disk space and inodes on its node. When one of them
crosses a threshold, it "can proactively fail one or more pods on the node to reclaim resources". By
default on Linux, one of those **hard eviction thresholds** is `memory.available<100Mi`.

Which Pods go first? The docs give the order the kubelet uses:

1. Pods whose **usage exceeds their requests**, BestEffort or Burstable, ranked by priority and then by
   how far over their requests they are.
2. Guaranteed Pods, and Burstable Pods using less than they requested, last, by priority.

So the QoS class is a good guide but not the rule itself; the docs say the kubelet doesn't use the class
directly. What matters is: **staying within your requests keeps you safe**. A BestEffort Pod requests
nothing, so any use at all exceeds it: it goes first.

Eviction is harsh. The docs say an evicted Pod's phase is set to `Failed`, and with a hard threshold the
kubelet uses a **0-second** grace period: no preStop hook time, no clean shutdown (lesson 9.3). It also
ignores PodDisruptionBudgets (lesson 15.3). A Deployment then starts a replacement Pod, maybe on another
node.

## OOM kills

> **Key idea:** an OOM kill hits a **container** and it restarts; an eviction removes the **Pod**.

Sometimes memory runs out faster than the kubelet can react. Then the Linux kernel's own **OOM killer**
picks a process to kill. The docs explain that the kubelet tilts this choice by QoS: it gives each
container an `oom_score_adj` of -997 for Guaranteed Pods, 1000 for BestEffort, and something in between
for Burstable, based on the memory request. The result: containers in low-QoS Pods that use a lot of
memory compared with their requests "are killed first".

The other way to be OOM-killed is to exceed your own memory limit (lesson 10.1), even on a node with
plenty of free memory.

The difference matters when you investigate:

| | OOM kill | Node-pressure eviction |
|---|---|---|
| What stops | one container | the whole Pod |
| What follows | the kubelet restarts it in the same Pod | the Pod is `Failed`; its controller makes a new one |
| Where you see it | `Last State: Terminated`, reason `OOMKilled` | the Pod's phase is `Failed`; `describe` says why |

> **You might think:** a Guaranteed Pod can never be killed.
>
> **Actually:** it is the last to be evicted under node pressure, and the least likely OOM victim, but a
> container that exceeds its own memory limit is still OOM-killed.

## Protecting the café

> **Key idea:** give the most important Pods the **strongest** class.

- **The database**: Guaranteed. Set CPU and memory limits equal to the requests (lesson 11.4 does). Losing
  it hurts every order.
- **The API**: Burstable is fine. There are several copies, and readiness keeps traffic away from a
  struggling Pod.
- **Nothing BestEffort** in production: every container states what it needs. Lesson 10.3 makes that
  the namespace default.

## Common mistakes

- **No resources at all.** BestEffort Pods are evicted first and are the OOM killer's favourite target.
- **Requests far below real use.** The Pod lives above its requests and is evicted early, whatever its
  class.
- **Reading `OOMKilled` as "the node was full".** Usually the container hit its own limit.
- **Relying on a preStop hook during eviction.** Hard-threshold evictions give no grace period.

## Recap

- QoS classes: Guaranteed (limits equal requests for CPU and memory), Burstable, BestEffort (nothing set).
- The kubelet evicts Pods under node pressure, default threshold `memory.available<100Mi` on Linux.
- Pods using more than their requests go first; Guaranteed Pods within their requests go last.
- An eviction fails the whole Pod, with no grace period for hard thresholds.
- An OOM kill stops one container, which is restarted; low-QoS, memory-hungry containers go first.

**You now know who goes first when a node runs short.** Next, lesson 10.3 sets defaults and limits for a
whole namespace, so no café Pod is left without resources.
