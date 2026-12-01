---
slug: kubernetes
title: "Kubernetes"
topic: kubernetes-basics
kind: concept
summary: "What Kubernetes is in the docs' own words, where it came from, what it does for the café, what it deliberately leaves to you, and where clusters come from."
goal: "Define Kubernetes, list what it does for a running app, name what it does not do, and describe a cluster and the ways to get one."
requires: [container-orchestration]
tags: [kubernetes, k8s, overview, foundations]
related: [container-orchestration, control-plane, local-clusters]
---
## Why you need it

> **Key idea:** before you use Kubernetes, know what it **promises** and what it doesn't.

Lesson 1.1 described the café's problem and the idea that solves it: describe the desired state,
and let control loops keep the cluster that way. Kubernetes is the most widely used system built on
that idea.

It is also a big system, and people often expect too much or too little from it. Some think it
builds their code; others think it is just a fancier `docker run`. This lesson sets the
expectations straight, so that the rest of the course fits into the right place.

## Kubernetes

> **Key idea:** Kubernetes is a **platform** for running containers on a cluster.

The Kubernetes docs define it in one sentence:

> Kubernetes is "a portable, extensible, open source platform for managing containerized workloads
> and services that facilitate both declarative configuration and automation".

Take it word by word:

- **Portable:** it runs on your laptop, in your own data centre and at every big cloud provider.
  The café's files describing its app work on all of them.
- **Extensible:** you can add new kinds of objects and behaviour without changing Kubernetes itself
  (chapter 19).
- **Open source:** the code is public and anyone can run it.
- **Containerized workloads and services:** it runs containers, from long-running services like
  the order API to jobs that run once and finish.
- **Declarative configuration and automation:** you describe the desired state, and Kubernetes
  works to make it true (lesson 1.1).

**The name.** "Kubernetes" comes from Greek and means helmsman or pilot, the person who steers a
ship. People write it **K8s**: a K, the eight letters in the middle, and an s.

**The history.** Google open-sourced Kubernetes in 2014. The docs say it combines more than 15
years of Google's experience running production workloads at scale (an internal system called Borg)
with ideas from the community. Today the project is developed in the open by many companies and
volunteers.

## What Kubernetes does

> **Key idea:** Kubernetes keeps the café's app **running and reachable** as things change.

The docs list what Kubernetes provides. The ones the café meets in this course:

| Feature | What it means for the café | Chapter |
|---|---|---|
| Self-healing | crashed or lost copies of the API come back | 6, 9 |
| Rollouts and rollbacks | new versions replace old ones gradually, and can be undone | 6 |
| Service discovery and load balancing | the website finds the API by name, traffic spreads over copies | 7 |
| Configuration and secrets | settings and passwords live outside the image | 8 |
| Storage | the database keeps its data when its container moves | 11 |
| Batch jobs | the nightly sales report runs on schedule | 12 |
| Horizontal scaling | more copies for lunch, fewer at night, even automatically | 16 |

One more is called **bin packing**: you say how much CPU and memory each container needs, and
Kubernetes fits containers onto machines to use them well (chapter 10).

## What Kubernetes leaves to you

> **Key idea:** Kubernetes gives you **building blocks**, not a finished platform.

The docs are explicit that Kubernetes "is not a traditional, all-inclusive PaaS", a Platform as a
Service where you hand over code and get a running website. In particular, Kubernetes:

- **does not build your app.** It runs images you have already built, for example with Docker and
  a CI pipeline.
- **does not deploy source code.** How code becomes an image and reaches the cluster is up to your
  team's tools (chapter 17 shows common ones).
- **does not include application services** such as databases, message queues or caches. They can
  run on Kubernetes, like the café's PostgreSQL, but you bring them.
- **does not choose your logging and monitoring.** It offers ways to plug them in (chapter 18).

> **You might think:** Kubernetes is a tool for starting containers, a bigger `docker run`.
>
> **Actually:** starting containers is the smallest part. Kubernetes keeps watching them, replaces
> them, moves them between machines, connects them and updates them. That ongoing care is the
> point.

## Clusters

> **Key idea:** a cluster has a **brain** (the control plane) and **workers** (the nodes).

A Kubernetes cluster has two parts:

- **The control plane** stores the desired state, makes decisions such as where each container
  should run, and runs the control loops from lesson 1.1. Lesson 2.1 opens it up.
- **Nodes** are the machines that run the containers. Every cluster needs at least one. Lesson 2.2
  covers them.

Where does a cluster come from? Three common ways:

- **A local cluster** on your own computer, for learning and testing. Chapter 3 sets one up with
  kind, which runs every "machine" as a container. Nothing you do there touches anyone else.
- **A managed cluster** from a cloud provider. The provider runs the control plane for you; you
  pay for it and for the nodes (chapter 20).
- **A self-built cluster** on your own machines, with tools such as kubeadm. You run everything
  yourself, including upgrades.

The same files and the same `kubectl` commands work on all three. That's what makes it safe to
practise everything locally first.

## Common mistakes

- **Expecting Kubernetes to build images.** Build and push them first; Kubernetes runs them.
- **Treating Kubernetes as all you need.** A real setup adds a registry, a CI pipeline, logging,
  monitoring and often a database service. Kubernetes connects to them.
- **Starting with a production cluster.** Learn on a local cluster, where mistakes cost nothing.

## Recap

- Kubernetes is an open-source platform for running containerized workloads and services, built
  on declarative configuration and automation.
- It is written K8s and was open-sourced by Google in 2014.
- It heals, rolls out, connects, configures, stores and scales the café's app.
- It does not build images, deploy source code or provide databases and other services.
- A cluster is a control plane plus nodes; clusters can be local, managed or self-built.

**You now know what Kubernetes is and what to expect from it.** Next, lesson 1.3 makes sure the
container basics it relies on are clear: images, registries and container runtimes.
