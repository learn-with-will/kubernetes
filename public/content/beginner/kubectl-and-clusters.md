---
id: lesson-05
slug: kubectl-and-clusters
title: "kubectl and Your First Cluster"
level: beginner
order: 5
duration: 18
tags:
  - kubectl
  - kubeconfig
  - imperative
  - declarative
  - cli
summary: "How you actually talk to a cluster — kubectl, the command-line tool that sends requests to the API server: getting a local cluster to practice on, the kubeconfig file and contexts, the everyday commands (get, describe, logs, exec, apply), and the difference between imperative and declarative commands."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain what **kubectl** is and how it reaches the cluster.
- Get a **local cluster** to practise on and confirm it works.
- Explain **kubeconfig** and **contexts**, and switch between them safely.
- Use the everyday commands: **get, describe, logs, exec, apply, delete**.
- Tell apart **imperative** and **declarative** commands and know when to use each.

# Why It Matters

`kubectl` is the tool you will spend the most time in. Fluency with a handful of commands — listing
objects, reading their status, tailing logs, applying manifests — is the difference between fumbling
and flowing. And getting a **local cluster** running means you can *try* everything in this course for
real, which is how it sticks.

# Concept Explanation

### What kubectl is

**`kubectl`** (pronounced "kube control" or "kube cuttle") is the command-line client for Kubernetes.
Every command you run turns into an HTTPS request to the **kube-apiserver** (Lesson 3), which
validates it and reads or writes cluster state. `kubectl` does not talk to nodes or containers
directly — it always goes through the API server, so anything you can do with `kubectl` you could also
do with the raw API.

### Getting a cluster to practise on

You do not need a cloud to learn. Popular ways to run a cluster on your own machine:

- **kind** — "Kubernetes IN Docker"; runs a cluster inside Docker containers.
- **minikube** — a single-node cluster in a VM or container.
- **k3s** — a lightweight Kubernetes distribution.
- **Docker Desktop** — has a built-in single-node Kubernetes you can enable.

Once you have one, check it:

```bash
kubectl version           # client and server versions
kubectl cluster-info      # the control plane's address
kubectl get nodes         # list the cluster's node(s) — should be Ready
```

### kubeconfig and contexts

`kubectl` finds *which* cluster to talk to and *how to authenticate* from a **kubeconfig** file — by
default `~/.kube/config` (or whatever `$KUBECONFIG` points to). A kubeconfig holds three lists:

- **clusters** — API server addresses and their certificates.
- **users** — credentials (certificates, tokens) for authenticating.
- **contexts** — a named combination of *(cluster + user + default namespace)*.

The **current context** is the one commands use. Switching context is how you point `kubectl` at a
different cluster:

```bash
kubectl config get-contexts        # list contexts; the current one is marked *
kubectl config use-context kind-kind   # switch to another cluster
kubectl config current-context     # which cluster am I about to affect?
```

> **Always know your current context before running a command.** Running the right command against the
> wrong cluster is a classic, painful mistake.

### The everyday commands

```bash
kubectl get pods                     # list Pods (add -o wide for node/IP; -A for all namespaces)
kubectl get pods -n kube-system      # -n selects a namespace (Lesson 9)
kubectl describe pod web             # detailed state + recent events (great for debugging)
kubectl logs web                     # a container's logs (-f to follow, --previous for a crash)
kubectl exec -it web -- sh           # run a shell inside a running container
kubectl apply -f app.yaml            # create or update from a manifest (declarative)
kubectl delete -f app.yaml           # delete what the manifest describes
kubectl explain pod.spec.containers  # discover fields and their meaning from the CLI
```

Two habits pay off immediately: **`describe`** (its *Events* section explains most failures) and
**`explain`** (you never have to guess a field name).

### Imperative vs. declarative

There are two ways to change the cluster:

- **Imperative** — you tell `kubectl` an *action* to perform right now:
  `kubectl run`, `kubectl create deployment`, `kubectl scale`, `kubectl expose`. Fast for
  experiments, but there is no file recording *what you did*.
- **Declarative** — you write a **manifest** (a YAML file, Lesson 6) describing the desired state and
  run `kubectl apply -f`. `apply` figures out the difference and makes it so, and re-running it is
  safe (**idempotent**). This is the approach for anything real, because the file is the source of
  truth and can live in version control.

A useful trick bridges the two: generate a starter manifest imperatively, then save and manage it
declaratively:

```bash
kubectl create deployment web --image=nginx:1.27 --dry-run=client -o yaml > web.yaml
kubectl apply -f web.yaml
```

# Key Terminology

- **kubectl** — the command-line client that sends requests to the API server.
- **kubeconfig** — the file (default `~/.kube/config`) with clusters, users, and contexts.
- **Context** — a named *(cluster + user + namespace)* combination; the current one is what commands use.
- **Imperative command** — an action performed immediately (`run`, `create`, `scale`).
- **Declarative command** — `apply -f` a manifest describing desired state; idempotent.
- **`describe`** — a command showing an object's detailed state and recent events.
- **`explain`** — a command that documents an object's fields from the CLI.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Changing the cluster | Imperative (`kubectl run`/`create`) | Declarative (`kubectl apply -f`) | Imperative for quick throwaway tests; declarative manifests for anything you want to keep, review, or version. |
| Debugging a failing Pod | `kubectl logs` | `kubectl describe` | Logs show what the app printed; describe shows scheduling/pull/restart events. Use both — start with describe's Events. |
| Local cluster | kind / minikube / k3s | A managed cloud cluster | Learn and iterate locally (free, fast); use a real cluster when you need cloud features or shared access. |

# Worked Example

Create, inspect, and clean up an app, then see idempotency:

```bash
kubectl config current-context          # make sure it's the local cluster!
kubectl create deployment web --image=nginx:1.27
kubectl get pods -o wide                 # see the Pod, its node, and IP
kubectl describe deploy web              # events and rollout status
kubectl apply -f web.yaml                # (from --dry-run export) — declaratively now
kubectl apply -f web.yaml                # run again: "unchanged" — safe to repeat
kubectl delete deployment web            # clean up
```

The second `apply` reports **unchanged** — that is declarative management: the command describes a
state, not a one-off action, so repeating it is harmless.

# Real World Analogy

`kubectl` is a **universal remote control** for your cluster. The **kubeconfig** is its paired list of
devices with the right codes — each **context** is one device (a specific TV in a specific room) plus
the credentials to command it. Press a button (run a command) and the signal goes to that device (the
API server), never to the internal wiring directly. And just as pointing the remote at the wrong TV
changes the wrong channel, running a command in the wrong **context** changes the wrong cluster — so
you always check which device the remote is aimed at first.

# Examples

## Example 1 — Basic: is my cluster alive?

You run `kubectl get nodes` and see one node marked `Ready`. Your local cluster works and `kubectl` is
pointed at it. This three-word command is the first thing to run whenever something seems off.

**Why this works:** `get nodes` exercises the whole path — kubeconfig, authentication, API server —
and confirms the control plane is reachable.

## Example 2 — Real-world: debugging with describe and logs

A Pod is `CrashLoopBackOff`. `kubectl describe pod web` shows the restart count and an event about a
bad image tag; `kubectl logs web --previous` shows the app's error before it crashed. Between the two,
the cause is clear.

**Why this works:** `describe` explains the cluster's view (scheduling, pulls, restarts); `logs`
explains the app's view. Most failures reveal themselves in one or the other.

## Example 3 — Pitfall: right command, wrong context

An engineer runs `kubectl delete deployment payments` intending to clear a test app — but their
current context is **production**. The kubeconfig quietly pointed elsewhere, and a live service went
down.

**Why this bites:** `kubectl` acts on the **current context**. Without checking it first, the same
command can hit the wrong cluster. Check `current-context` before destructive commands.

# Common Mistakes

- **Not checking the current context** before running commands, especially destructive ones.
- **Living in imperative commands** for real workloads, leaving no manifest to review or version.
- **Ignoring `kubectl describe`.** Its Events section explains most "why won't this start?" problems.
- **Guessing field names** instead of running `kubectl explain`.

# Best Practices

- Run `kubectl config current-context` (or show it in your shell prompt) before acting; be extra
  careful with `delete`.
- Prefer **`kubectl apply -f`** with manifests kept in version control for anything you want to keep.
- Learn the debug trio: **`get` → `describe` → `logs`** (and `exec` when you need to poke inside).
- Use **`--dry-run=client -o yaml`** to scaffold manifests instead of writing them from scratch.

# Summary

- **kubectl** is the CLI that turns your commands into API-server requests; it never bypasses the API
  server.
- Practise on a **local cluster** (kind, minikube, k3s, Docker Desktop); confirm with `get nodes`.
- **kubeconfig** holds **clusters, users, and contexts**; commands act on the **current context**, so
  always know which one you are on.
- Master the everyday commands — **get, describe, logs, exec, apply, delete** — and lean on
  **describe** and **explain**.
- **Imperative** commands do an action now; **declarative** `apply -f` keeps a manifest as the source
  of truth and is idempotent — use it for anything real.

# Flash Cards

Q: What is kubectl and how does it reach the cluster?
A: It is the command-line client; every command becomes an HTTPS request to the kube-apiserver, which validates it and reads/writes cluster state. It never talks to nodes directly.

Q: What does a kubeconfig file contain, and what is a context?
A: It contains clusters, users, and contexts. A context is a named combination of a cluster, a user, and a default namespace; the current context is the one commands act on.

Q: What is the difference between imperative and declarative kubectl commands?
A: Imperative commands (run, create, scale) perform an action immediately with no saved file; declarative `apply -f` applies a manifest describing desired state and is idempotent — the manifest is the source of truth.

Q: Which command shows an object's recent events and detailed state for debugging?
A: kubectl describe (e.g. `kubectl describe pod web`). Its Events section explains most scheduling, image-pull, and restart problems.

Q: Why should you check your current context before running a command?
A: kubectl acts on the current context, so the same command can hit the wrong cluster. Checking first prevents changing (or deleting) something in the wrong place, like production.

Q: How can you generate a starter manifest instead of writing YAML by hand?
A: Use an imperative command with `--dry-run=client -o yaml`, e.g. `kubectl create deployment web --image=nginx:1.27 --dry-run=client -o yaml > web.yaml`, then apply it declaratively.

# Exercises

### Easy
Install a local cluster (kind, minikube, or Docker Desktop's Kubernetes). Run `kubectl cluster-info`
and `kubectl get nodes`, and confirm a node shows `Ready`. Note the commands and their output.

### Medium
Create a deployment imperatively, then export it with `--dry-run=client -o yaml`, apply the file, and
apply it a second time. Explain in one sentence why the second apply reports "unchanged".

### Challenging
Write a short "safety checklist" for destructive `kubectl` commands. Include how you would verify the
current context, how you would preview a change before applying it, and one habit that would have
prevented the wrong-context deletion in Example 3.

# Further Reading

- Kubernetes — *Command line tool (kubectl)*: <https://kubernetes.io/docs/reference/kubectl/>
- Kubernetes — *kubectl Quick Reference (Cheat Sheet)*: <https://kubernetes.io/docs/reference/kubectl/quick-reference/>
- Kubernetes — *Organizing Cluster Access Using kubeconfig Files*: <https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/>
- Kubernetes — *Install Tools (kubectl, kind, minikube)*: <https://kubernetes.io/docs/tasks/tools/>
