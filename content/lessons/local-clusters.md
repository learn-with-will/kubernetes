---
slug: local-clusters
title: "Local clusters"
topic: first-cluster
kind: task
summary: "Choose a tool for a cluster on your own computer, install kubectl and kind, and create the café's three-node practice cluster."
goal: "Compare kind, minikube, Docker Desktop and k3d, install kubectl and kind, create a three-node kind cluster from a config file, check it and delete it."
requires: [nodes, control-plane]
api: ["kind create cluster", "kubectl get nodes", "kind delete cluster"]
tags: [kind, kubectl, installation, local-cluster]
related: [kubectl, cafe-images, nodes]
---
## Why you need it

> **Key idea:** practise on a cluster where **mistakes cost nothing**.

Chapter 2 described a cluster: a control plane plus nodes. Now you need one to try things on. A
cloud cluster costs money and is easy to break for other people. A cluster on your own computer is
free, private, and can be thrown away and rebuilt in a minute.

This lesson builds the cluster the whole course uses: one control-plane node and two workers, named
`cafe`. Three nodes are enough to see Pods spread over machines, and to watch what happens when one
machine goes away.

## Local cluster tools

> **Key idea:** several tools fake a whole cluster on **one** computer.

All of these run real Kubernetes; they differ in how they create the "machines":

| Tool | How it builds nodes |
|---|---|
| kind | each node is a Docker container |
| minikube | a VM or a container, one or more nodes |
| Docker Desktop | its Kubernetes view creates a cluster with kind or kubeadm |
| k3d | runs k3s, a small Kubernetes distribution, in Docker containers |

The Kubernetes docs list kind and minikube as the tools for running Kubernetes on your own computer.
This course uses **kind** ("Kubernetes in Docker"). It needs only Docker, which the Docker course
already installed. It makes multi-node clusters from a short config file. And it is the tool the
Docker course used for its first look at Kubernetes. Everything you do with kubectl works the same
on the other tools.

## Requirements

> **Key idea:** kind needs a **container engine** running, and kubectl to talk to the cluster.

- **Docker** (Docker Desktop on Windows and macOS, or Docker Engine on Linux), running. kind can
  also use Podman or nerdctl, but those need extra setup, so stay with Docker here.
- **kubectl**, the Kubernetes command-line tool. Lesson 3.2 teaches it; here you only install it.
- **kind** itself.

The docs give one rule for kubectl's version: it is supported "within one minor version (older or
newer)" of the cluster's API server. kind 0.33 creates Kubernetes 1.37 clusters by default, so
kubectl 1.36, 1.37 or 1.38 is fine.

## Try it

**Step 1. Install kubectl.** On Windows, the docs offer winget, Chocolatey or Scoop; with winget:

```powershell
winget install -e --id Kubernetes.kubectl
kubectl version --client
```

The second command prints the version you installed. On macOS and Linux, follow "Install Tools" on
kubernetes.io. The docs warn that Docker Desktop adds its own copy of `kubectl` to your `PATH`.
Make sure the one you just installed comes first, or remove Docker Desktop's.

**Step 2. Install kind.** kind's docs list community packages; on Windows with winget, or on macOS
with Homebrew:

```powershell
winget install Kubernetes.kind
```

```bash
brew install kind
```

Or download the single program from kind's release page, as its Quick Start describes. Check it
with `kind version`.

**Step 3. Describe the cluster.** kind reads a small config file. Save this in your project folder:

```yaml
# kind-cafe.yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
  - role: worker
```

It is the docs' three-node example: one node runs the control plane, two run the café's Pods.

**Step 4. Create it.**

```bash
kind create cluster --name cafe --config kind-cafe.yaml
```

kind pulls its node image the first time (this takes a while), starts three containers and sets up
Kubernetes inside them. It also adds the cluster to kubectl's settings as a **context** called
`kind-cafe` and switches kubectl to it. A context is simply a saved "which cluster, as which user"
choice; lesson 14.1 covers them properly.

**Step 5. Look at it.**

```bash
kubectl cluster-info --context kind-cafe
kubectl get nodes
```

`cluster-info` prints the address of the API server. `get nodes` shows something like this:

```text
NAME                 STATUS   ROLES           AGE   VERSION
cafe-control-plane   Ready    control-plane   60s   v1.37.0
cafe-worker          Ready    <none>          45s   v1.37.0
cafe-worker2         Ready    <none>          45s   v1.37.0
```

These are the three nodes from lesson 2.2. kind names them after the cluster: the control-plane
node, then `worker`, `worker2`, and so on. `STATUS` should be `Ready` for all three; right after
creation it can be `NotReady` for a few seconds. The `VERSION` column shows the Kubernetes version.
`<none>` under `ROLES` just means the node has no special role: it is an ordinary worker.

Because each node is a container, Docker sees them too: `docker ps` lists `cafe-control-plane`,
`cafe-worker` and `cafe-worker2`.

**Step 6. Know how to remove it.**

```bash
kind get clusters
kind delete cluster --name cafe
```

`get clusters` lists your kind clusters. `delete` removes the containers and the kubectl context.
Run it whenever you want a clean start, then repeat step 4. Keep the cluster for now: the next
lessons use it.

> **You might think:** a cluster on one laptop isn't "real" Kubernetes.
>
> **Actually:** kind runs the same Kubernetes components as any cluster. What's missing is real
> separate hardware, so a "node failure" here is a stopped container, not a dead server.

## Common mistakes

- **Docker isn't running.** kind can't create node containers without it. Start Docker Desktop
  first.
- **Forgetting `--name`.** Without it, the cluster is called `kind` and its context `kind-kind`.
  Later commands such as `kind load docker-image` then need `--name cafe` to find the café's cluster.
- **An old kubectl first in `PATH`.** A kubectl more than one minor version away from the cluster
  isn't supported. Check with `kubectl version`.
- **Expecting data to survive `kind delete cluster`.** Everything inside the cluster is gone. Your
  YAML files on disk are what let you rebuild it.

## Recap

- kind, minikube, Docker Desktop and k3d all run a real cluster on one computer.
- This course uses kind: every node is a Docker container.
- kubectl must be within one minor version of the cluster.
- `kind create cluster --name cafe --config kind-cafe.yaml` builds the three-node café cluster and
  the `kind-cafe` context.
- `kubectl get nodes` lists the nodes; `kind delete cluster --name cafe` removes everything.

**You now have a cluster of your own.** Next, lesson 3.2 teaches kubectl, the tool you will use to
talk to it.
