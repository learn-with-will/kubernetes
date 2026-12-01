---
slug: nodes
title: "Nodes"
topic: cluster-architecture
kind: concept
summary: "The machines that run the café's containers: what each node runs, how a new Pod reaches one, and what happens when a node stops answering."
goal: "Name the three parts every node runs, follow a Pod from kubectl apply to a running container, and explain how the cluster notices a node that has gone quiet."
requires: [control-plane]
tags: [nodes, kubelet, scheduler, architecture]
related: [local-clusters, pods, deployments-and-replicasets]
---
## Why you need it

> **Key idea:** the control plane decides; the **nodes** do the work.

Lesson 2.1 showed the cluster's control plane: the API server, etcd, the scheduler and the
controllers. None of them runs the café's order API. They store what you want and decide what
should happen. The actual containers run somewhere else: on the cluster's **nodes**.

Three questions decide whether you can trust a cluster with the café's lunch rush:

- When you ask for the order API, which machine ends up running it, and who picks it?
- Who actually starts the container on that machine?
- What happens if that machine stops answering in the middle of lunch?

## Nodes

> **Key idea:** a node is one **machine** that runs Pods for the cluster.

> **Node:** a machine, physical or virtual, that belongs to a cluster and runs the cluster's
> workloads. The control plane manages every node.

> **Pod:** the smallest thing Kubernetes runs: one or more containers that are started, stopped
> and placed together. Chapter 4 covers Pods in full; for now, think of one Pod as one copy of the
> café's API.

A cluster needs at least one node to run Pods. Real clusters have several, so that losing one
machine doesn't take the café offline. Each node has a name, and no two nodes in a cluster can
have the same name at the same time.

The control plane usually runs on machines of its own. The Kubernetes docs note that setup tools
typically start all control-plane parts on the same machine and don't run your containers there.
The cluster you'll build in chapter 3 has that shape:

| Node | Role |
|---|---|
| `cafe-control-plane` | runs the control plane |
| `cafe-worker` | runs the café's Pods |
| `cafe-worker2` | runs the café's Pods |

With kind, the tool chapter 3 uses, each "machine" is a container on your computer that behaves
like a real node.

## Node components

> **Key idea:** every node runs the same **three** parts.

| Part | What it does |
|---|---|
| kubelet | the node's agent: makes sure the Pods meant for this node are running |
| container runtime | the software that pulls images and runs containers |
| kube-proxy | keeps network rules on the node so Services work |

**The kubelet** is the one to remember. The docs describe it as taking descriptions of Pods and
making sure "the containers described in those PodSpecs are running and healthy". It also
registers its node with the control plane when it starts, and reports back how the node and its
Pods are doing.

**The container runtime** does the low-level work: it pulls the café's image and starts the
container. Lesson 1.3 introduced it; on most clusters, including kind, it is containerd. The
kubelet talks to it through the Container Runtime Interface, so any runtime that speaks that
interface works.

**kube-proxy** makes a Service's address lead to the right Pods (chapter 7). The docs mark it as
optional: some network plugins do the same job themselves, and then nodes don't need it.

Two more pieces run on top of the nodes as **add-ons**, in the `kube-system` namespace:

- **A network plugin** gives every Pod its own address and lets Pods talk to each other.
- **Cluster DNS** lets Pods find Services by name. The docs say every cluster should have it.

## From apply to a running container

> **Key idea:** nobody gives a node orders; each part **watches** the API server and acts.

Here is what happens when you ask the cluster for one copy of the café's API with
`kubectl apply` (lesson 5.2). Follow it one step at a time:

```sequence
@steps
actor api: API server | control plane @primary
actor sch: Scheduler | control plane @neutral
actor kub: kubelet | on cafe-worker2 @amber
note api: kubectl apply sends the new Pod; it is stored in etcd with no node yet
= Your part is done. kubectl only talks to the API server, and the Pod is now a record of what you want.
sch -> api: watch: a Pod without a node
= The scheduler notices a Pod that hasn't been placed.
sch -> api: bind the Pod to cafe-worker2
= It filters out nodes that can't run the Pod, scores the rest and tells the API server its choice. This step is called binding.
kub -> api: watch: a new Pod for my node
= The kubelet on cafe-worker2 sees a Pod assigned to its node.
note kub: the container runtime pulls cafe-api and starts the container
= The kubelet hands the work to the container runtime on its own machine.
kub -> api: status: the Pod is running
= The kubelet reports back. Now kubectl get pods shows the Pod as Running.
```

Notice the shape: the scheduler never starts a container, and the kubelet never decides where a
Pod goes. Each part watches the API server for the change it cares about and writes its result
back. That is why the API server is "the only door" from lesson 2.1.

If no node can run the Pod (for example, none has enough free memory), the filtering step leaves
nothing to score. The Pod stays unplaced until a node becomes suitable, and `kubectl get pods`
shows it as `Pending`. Lesson 4.3 shows how to find out why.

> **You might think:** the control plane connects to a node and starts the containers there.
>
> **Actually:** the control plane only records decisions. The kubelet on each node watches the
> API server and starts its own containers through the container runtime.

## Heartbeats

> **Key idea:** a node proves it's alive by **reporting** in regularly.

Every node sends **heartbeats**: the kubelet
keeps updating its node's status, and also renews a small Lease object in the `kube-node-lease`
namespace. A node's status includes conditions such as `Ready`, which says whether it can run Pods.

The node controller, one of the controllers from lesson 2.1, watches those heartbeats:

1. **A node goes quiet.** Say `cafe-worker2` loses power. Its heartbeats stop, and the node
   controller sets its `Ready` condition to `Unknown`.
2. **It stays quiet.** By default the node controller waits **5 minutes** after marking the node
   `Unknown`, then starts evicting (removing) the Pods that were on it.
3. **The Pods come back elsewhere, if something asks for them.** A Pod on its own is simply gone.
   A Pod that belongs to a Deployment is replaced on a healthy node, because the Deployment still
   wants the same number of copies (lesson 6.1).

That last point is why the café will never run its API as a bare Pod.

## Common mistakes

- **Mixing up nodes and Pods.** A node is a machine; a Pod is one running copy of an app on a
  machine. One node usually runs many Pods.
- **Choosing nodes by hand.** You describe what a Pod needs; the scheduler places it. When the
  café's database really must sit on one particular node, chapter 15 shows the proper controls.
- **Expecting a node failure to be noticed instantly.** The node is marked `Unknown` quickly, but
  its Pods are only evicted after the waiting time. Run several copies on several nodes so the
  others keep serving meanwhile (chapter 15).
- **Forgetting the add-ons.** If Pods can't reach each other or resolve names, look at the network
  plugin and cluster DNS in `kube-system`.

## Recap

- A node is a physical or virtual machine that runs Pods; the control plane manages it.
- Every node runs a kubelet, a container runtime and usually kube-proxy.
- The scheduler picks a node (filter, then score) and records it in the API server: binding.
- The kubelet on that node sees the Pod and has the container runtime start it.
- Nodes send heartbeats; a silent node becomes `Unknown`, and after 5 minutes its Pods are evicted.
- Only Pods that belong to something like a Deployment come back on another node.

**You now know where the café's containers run and how a Pod gets there.** Next, chapter 3 gives
you a cluster of your own: lesson 3.1 builds the three-node cluster from this lesson.
