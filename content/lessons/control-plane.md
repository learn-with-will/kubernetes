---
slug: control-plane
title: "The control plane"
topic: cluster-architecture
kind: concept
summary: "The cluster's brain: the API server every request goes through, etcd that remembers everything, the scheduler, and the controllers that keep the café running."
goal: "Name the control-plane components, say what each one does, and explain why everything in the cluster talks through the API server."
requires: [kubernetes]
tags: [control-plane, api-server, etcd, scheduler, controllers]
related: [nodes, kubectl, container-orchestration]
---
## Why you need it

> **Key idea:** to trust the cluster, know **where** your desired state goes.

Lesson 1.1 promised that you describe the café's desired state once and the cluster keeps it true.
But where does that description go? Who reads it, who decides which machine runs the API, and who
notices when a copy disappears?

All of that happens in the **control plane**. You will never run the café's containers there, but
every command you type ends up there first. When something goes wrong later in the course, knowing
which part is responsible tells you where to look.

## The control plane

> **Key idea:** the control plane **decides**; it doesn't run your app.

> **Control plane:** the components that store the cluster's desired state, make decisions about
> the cluster (for example, where each Pod runs) and respond to changes.

A **Pod** is Kubernetes's unit for running containers; for now, think of one Pod as one copy of the
café's API (chapter 4 covers Pods in full).

The docs list the control-plane components:

| Component | In one line |
|---|---|
| kube-apiserver | the front door: exposes the Kubernetes API |
| etcd | the memory: stores all cluster data |
| kube-scheduler | picks a node for each new Pod |
| kube-controller-manager | runs the built-in controllers |
| cloud-controller-manager | connects to a cloud provider (optional) |

In production the control plane usually runs on several machines, so losing one doesn't stop the
cluster. Setup tools typically put all control-plane components together on dedicated machines and
keep your containers off them. On your local cluster in chapter 3, they all run on one node called
`cafe-control-plane`.

## The API server

> **Key idea:** every request in the cluster goes **through** the API server.

The docs call the API server "the front end for the Kubernetes control plane". It offers the
Kubernetes API: an HTTP interface for reading and changing everything in the cluster.

- When you type a `kubectl` command, kubectl sends an HTTP request to the API server.
- When the scheduler picks a node, it tells the API server.
- When a node's agent reports that a container started, it tells the API server.

The other components don't talk to each other directly. Each one talks only to the API server,
which checks every request (who is asking, is it allowed, is it valid) before storing it. That is
why this course calls it **the only door**: one place to check permissions, validate changes and
record what happened.

The API server can run as several copies behind a load balancer. The docs describe it as designed to
scale horizontally, by running more instances.

## etcd

> **Key idea:** etcd is the cluster's **memory**; lose it and the cluster forgets everything.

> **etcd:** in the docs' words, a "consistent and highly-available key value store used as
> Kubernetes' backing store for all cluster data".

Every object you create, the café's Deployment, its Services, its settings, is stored in etcd.
So is the current state that components report back. Only the API server reads and writes etcd
directly; everything else goes through the API server.

Because etcd holds everything, the docs give one clear piece of advice: if your cluster uses etcd,
make sure you have a backup plan for its data. A managed cluster's provider does this for you
(chapter 20); on a self-built cluster it is your job.

## The scheduler

> **Key idea:** the scheduler only **chooses** a node; it never starts anything.

The scheduler watches for new Pods that don't have a node yet and picks one for each. The docs list
what it takes into account. Among them: how much CPU and memory the Pod asks for, which nodes are
allowed, and which Pods should or shouldn't run together. Chapter 10 and
chapter 15 show how the café uses those.

Once it has chosen, the scheduler writes its choice to the API server. Starting the container is
somebody else's job: the agent on that node (lesson 2.2).

## The controller manager

> **Key idea:** the controller manager runs the **control loops** from lesson 1.1.

Lesson 1.1 described controllers: loops that compare desired state with current state and fix the
difference. Kubernetes has many built-in ones. Each is logically a separate controller, but the
docs explain that, to keep things simple, they are compiled into one program and run in a single
process: **kube-controller-manager**. Examples from the docs:

- the **node controller** notices and responds when nodes go down;
- the **Job controller** creates Pods to run one-off tasks to completion;
- the **EndpointSlice controller** links Services to their Pods (chapter 7);
- the **ServiceAccount controller** creates default accounts for new namespaces.

A controller never runs containers itself. The docs put it plainly for the Job controller: it
"tells the API server to create or remove Pods". The result is the pattern you'll see everywhere:
a controller writes a change to the API server, and another component acts on it.

> **You might think:** the controller manager is one big program that manages the café's app.
>
> **Actually:** it is a container for many small, independent loops, each watching one kind of
> object. None of them knows about the café; they only know about Deployments, Jobs, nodes and so on.

## The cloud controller manager

> **Key idea:** only clusters **in a cloud** need it.

The **cloud-controller-manager** runs the controllers that talk to a cloud provider: for example,
creating a cloud load balancer when you ask for one (chapter 7), or noticing that a cloud machine
was deleted. The docs say that on your own premises, or in a learning environment inside your own
PC, the cluster doesn't have one. Your kind cluster won't.

## Common mistakes

- **Thinking kubectl talks to the nodes.** It only talks to the API server. If the API server is
  unreachable, kubectl can do nothing, even while the café's containers keep running.
- **Running the app on the control plane.** Setup tools usually keep your Pods off it, and for good
  reason: a busy app there can slow down the whole cluster.
- **Forgetting etcd backups on a self-built cluster.** Without them, a broken etcd means rebuilding
  every object from scratch.

## Recap

- The control plane stores desired state, makes decisions and responds to changes.
- The API server is the front end: every component and every kubectl command goes through it.
- etcd stores all cluster data; only the API server uses it directly. Back it up.
- The scheduler picks a node for each new Pod but starts nothing.
- kube-controller-manager runs the built-in controllers in one process.
- The cloud-controller-manager exists only for clusters in a cloud.

**You now know what each part of the control plane does.** Next, lesson 2.2 follows a Pod from the
API server to a node, where it finally runs.
