---
id: lesson-01
slug: what-is-kubernetes
title: "What Is Kubernetes?"
level: beginner
order: 1
duration: 16
tags:
  - foundations
  - orchestration
  - containers
  - control-plane
  - overview
summary: "What Kubernetes actually is — an open-source system for automating the deployment, scaling, and management of containerized applications — the problem it solves, its declarative desired-state model, what a cluster is, and an honest account of what Kubernetes does and does not do."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain **Kubernetes** in plain language and the problem it solves.
- Describe **container orchestration** and why running containers by hand does not scale.
- Explain the **declarative, desired-state** model and what "reconciliation" means.
- Name the two halves of a **cluster** — the control plane and the worker nodes.
- Give an **honest** account of what Kubernetes does and does not do for you.

# Why It Matters

A **container** packages an application with everything it needs to run, so it behaves the same on
your laptop and in production. Running one container is easy. Running *hundreds* of them across
*many* machines — restarting the ones that crash, replacing machines that die, scaling up under load,
rolling out new versions without downtime, and letting them find each other on the network — is a
full-time job. **Kubernetes** is the system that does that job for you. It is the most widely used
container orchestrator, and understanding it is now a core skill for anyone who ships software. This
lesson gives you the map before we visit each landmark.

# Concept Explanation

### What Kubernetes is

**Kubernetes** is an open-source system for **automating the deployment, scaling, and management of
containerized applications**. That definition is straight from the official docs, and every word
earns its place: it is *automated* (you declare intent, it does the work), it is about *containers*,
and it covers the whole life of an app — getting it running, keeping it running, and changing it
safely.

Kubernetes is often written **"K8s"** — a *numeronym*, where the "8" stands for the eight letters
between the "K" and the "s". It began at Google (inspired by an internal system called **Borg**) and
was donated to the **Cloud Native Computing Foundation (CNCF)**, a vendor-neutral home for
cloud-native projects. Being open-source and vendor-neutral is why it runs everywhere — your laptop,
a data centre, or any cloud.

### Container orchestration

**Container orchestration** is the automated coordination of many containers across many machines:
deciding *where* each container runs, restarting it when it fails, scaling the number of copies,
connecting them with networking, and updating them without downtime. Doing this by hand — SSHing into
servers and typing `docker run` — breaks down almost immediately: machines fail, load changes, and
humans are slow and make mistakes. An **orchestrator** turns all of that into software.

### The declarative, desired-state model

The heart of Kubernetes is one idea: you describe the **desired state** — "I want 3 copies of this
web app, reachable on port 80" — and Kubernetes continuously makes the **actual state** match it. You
do *not* write step-by-step instructions ("start a container, if it dies start another…"). This is
called a **declarative** model, as opposed to an **imperative** one.

The machinery behind it is a **control loop** (also called **reconciliation**): specialised programs
called **controllers** constantly compare desired state to actual state and take action to close any
gap. If a container crashes, a controller notices the gap ("wanted 3, have 2") and starts a
replacement — *without you doing anything*. This continuous, self-correcting behaviour is why people
say Kubernetes is **self-healing**.

```text
   You declare              Kubernetes runs a control loop forever
   ┌───────────────┐        ┌──────────────────────────────────────────┐
   │ Desired state │──────▶ │  observe actual → compare → act to close  │
   │  "3 replicas" │        │  the gap → observe again → …              │
   └───────────────┘        └──────────────────────────────────────────┘
                                   ▲                       │
                                   └────── a Pod died ─────┘  (starts a new one)
```

### A cluster: control plane + nodes

Kubernetes runs as a **cluster**: a set of machines working as one system. A cluster has two kinds of
machines:

- The **control plane** — the "brain" that makes global decisions (scheduling, responding to events)
  and holds the desired state. You talk to it through the **API server**.
- The **worker nodes** — the machines that actually run your containers (inside Pods, which we meet
  in Lesson 4).

You interact with the cluster mostly through **`kubectl`**, the command-line tool, which sends your
requests to the control plane's API server. We will take the architecture apart in Lesson 3.

### What Kubernetes is *not*

Being honest about the boundaries saves you grief:

- It is **not a traditional Platform-as-a-Service (PaaS)**. It works at the container level and leaves
  many choices (logging, monitoring, CI/CD) to you — though it is a great *foundation* to build a PaaS
  on.
- It **does not build your container images**. You build and push those yourself (Lesson 2); Kubernetes
  only *runs* them.
- It **does not dictate your application's architecture** or programming language, and it is **not
  magic** — a badly designed app is still badly designed in a container.

# Key Terminology

- **Kubernetes (K8s)** — an open-source system for automating deployment, scaling, and management of
  containerized applications.
- **Container** — a lightweight, isolated package of an app and its dependencies (covered in Lesson 2).
- **Orchestration** — automated coordination of many containers across many machines.
- **Declarative / desired state** — you describe the end result you want, not the steps to get there.
- **Reconciliation / control loop** — the ongoing process of making actual state match desired state.
- **Controller** — a program that runs a control loop for a particular kind of object.
- **Cluster** — the set of machines (control plane + nodes) that make up a Kubernetes installation.
- **CNCF** — the Cloud Native Computing Foundation, the vendor-neutral home of Kubernetes.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Running one container | `docker run` by hand | Kubernetes | For a single container on one machine, plain Docker is simpler. Kubernetes earns its keep with *many* containers or *many* machines. |
| A few containers, one host | Docker Compose | Kubernetes | Compose is great for local dev on one machine; Kubernetes adds multi-machine scheduling, self-healing, and scaling. |
| Managing state | Imperative scripts | Declarative manifests | Declarative wins at scale: the manifest is the source of truth, and the system self-corrects toward it. |

# Worked Example

Imagine you run a web app and want it to survive a machine failure and a traffic spike. Without an
orchestrator you would watch dashboards and react by hand. With Kubernetes you declare intent once:

```text
Desired state you submit:   "Run 3 copies of web:v1, expose them on port 80."

Kubernetes then, on its own:
  • places the 3 copies across healthy nodes                (scheduling)
  • restarts any copy that crashes                          (self-healing)
  • replaces copies lost when a node dies                   (self-healing)
  • gives them one stable address to be reached at          (Service, Lesson 8)
  • when you change v1 → v2, swaps them gradually           (rolling update, Lesson 15)
```

You changed *what you want*, not *how to do it* — and the cluster keeps that promise 24/7.

# Real World Analogy

The name **Kubernetes** is Greek for **"helmsman"** — the person who steers a ship (which is why its
logo is a ship's wheel). Picture a huge container ship. You, the captain, say "take this cargo to
Rotterdam." You do not personally turn the wheel, watch the engine gauges, and re-balance containers
all night. The **helmsman and crew** continuously read the instruments and make dozens of small
corrections to keep the ship on course, replacing anything that fails along the way. Kubernetes is
that crew for your *software* containers: you set the destination (desired state), and it makes the
constant adjustments to get there and stay there.

# Examples

## Example 1 — Basic: declaring how many copies you want

You tell Kubernetes "I want 3 replicas of my app." One crashes. You do nothing — Kubernetes observes
that only 2 are running, sees this differs from the desired 3, and starts a replacement.

**Why this works:** the desired state ("3") is stored in the cluster, and a controller's job is to
close any gap between that number and reality.

## Example 2 — Real-world: surviving a dead machine at 3 a.m.

A worker node's disk fails overnight, taking its containers with it. Kubernetes notices the node is
unhealthy, marks its containers as lost, and reschedules them onto other healthy nodes. By the time
anyone wakes up, the app is already running again elsewhere — no pager, no manual fix.

**Why this works:** self-healing is a property of the control loop, not a script someone remembered
to run.

## Example 3 — Pitfall: expecting Kubernetes to build or fix your app

A team adopts Kubernetes hoping it will "make our app scalable." But their app stores session data in
local memory, so running 3 copies breaks logins. Kubernetes happily runs 3 copies — it cannot fix an
app that was not designed to run as multiple copies.

**Why this bites:** Kubernetes *runs* your containers; it does not *redesign* your application.
Orchestration amplifies good architecture and exposes bad architecture.

# Common Mistakes

- **Thinking Kubernetes builds your images.** It runs pre-built container images; you build them.
- **Reaching for Kubernetes on day one for a tiny project.** For one container on one host, it is
  overkill; adopt it when scale or reliability actually demands it.
- **Writing imperative scripts against it.** Fighting the declarative model (poking the cluster with
  one-off commands) throws away self-healing and reproducibility.
- **Assuming it replaces good app design.** State, config, and startup behaviour are still your job.

# Best Practices

- Think in terms of **desired state**: describe *what* you want and let the cluster reconcile.
- Keep your app **stateless where you can**, so running many copies is safe (state goes in databases or
  volumes — Lesson 11).
- Learn to read the **gap** the cluster reports (desired vs. actual) — it is how you debug.
- Start small on a **local cluster** (kind, minikube, k3s, or Docker Desktop) before touching a real one.

# Summary

- **Kubernetes (K8s)** automates deploying, scaling, and managing **containerized** applications.
- It solves **container orchestration**: coordinating many containers across many machines.
- It is **declarative** — you submit a **desired state**, and controllers **reconcile** actual state
  toward it in a continuous loop, which makes the system **self-healing**.
- A **cluster** is a **control plane** (the brain) plus **worker nodes** (which run your containers).
- Be honest about limits: Kubernetes **runs** images (it does not build them), is **not** a full PaaS,
  and does not fix a poorly designed app.

# Flash Cards

Q: In one sentence, what is Kubernetes?
A: An open-source system for automating the deployment, scaling, and management of containerized applications.

Q: What does the declarative, desired-state model mean?
A: You describe the end result you want (e.g. "3 replicas"), and Kubernetes continuously makes the actual state match it, rather than you scripting the steps.

Q: What is reconciliation (the control loop)?
A: The ongoing process where controllers compare desired state to actual state and act to close any gap — which is what makes Kubernetes self-healing.

Q: What are the two kinds of machines in a cluster?
A: The control plane (the brain that makes decisions and stores desired state) and the worker nodes (which run your containers).

Q: Why is "K8s" written that way?
A: It is a numeronym — the "8" replaces the eight letters between the "K" and the "s" in "Kubernetes".

Q: Name one thing Kubernetes does NOT do for you.
A: It does not build your container images (you build and push them yourself); it is also not a full PaaS and cannot redesign a poorly architected app.

# Exercises

### Easy
Write, in one sentence each, the difference between *imperative* ("do these steps") and *declarative*
("this is the result I want") instructions, using a non-computer example (like ordering food).

### Medium
List three things that can go wrong when running containers by hand across several machines (e.g. a
crash, a machine dying, a traffic spike). For each, state in one line how Kubernetes' control loop
would handle it.

### Challenging
Think of an app you know. Would Kubernetes help it today? Identify one property of the app (state,
scaling, number of machines) that makes Kubernetes worth it — or one that means plain Docker would be
simpler — and justify your answer.

# Further Reading

- Kubernetes — *Overview*: <https://kubernetes.io/docs/concepts/overview/>
- Kubernetes — *What is Kubernetes?*: <https://kubernetes.io/docs/concepts/overview/what-is-kubernetes/>
- Kubernetes — *Kubernetes Components*: <https://kubernetes.io/docs/concepts/overview/components/>
- CNCF — *Cloud Native Computing Foundation*: <https://www.cncf.io/>
