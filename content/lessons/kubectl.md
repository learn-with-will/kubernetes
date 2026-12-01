---
slug: kubectl
title: "kubectl"
topic: first-cluster
kind: task
summary: "The command-line tool for every cluster: the shape of a command, get, describe, explain, api-resources, output formats, and a look inside kube-system."
goal: "Read and write kubectl commands, inspect objects, look up fields with explain, choose an output format, and find the control plane in kube-system."
requires: [local-clusters]
api: ["kubectl get", "kubectl describe", "kubectl explain"]
tags: [kubectl, cli, output-formats, jsonpath]
related: [local-clusters, manifests, control-plane]
---
## Why you need it

> **Key idea:** one tool, one **pattern**, for every kind of object.

Everything you do with the café's cluster goes through **kubectl**, Kubernetes's command-line tool.
It is an HTTP client for the API server from lesson 2.1: every command becomes a
request, and the answer is printed in your terminal.

kubectl has many commands, but they all follow the same pattern. Learn the pattern and a handful of
commands, and you can look at anything in the cluster: nodes now, Pods and Deployments later.

## The command pattern

> **Key idea:** kubectl **verb**, then **type**, then **name**, then flags.

The docs give the syntax as:

```text
kubectl [command] [TYPE] [NAME] [flags]
```

- **command** is what to do: `get`, `describe`, `apply`, `delete`, ...
- **TYPE** is the kind of object: `nodes`, `pods`, `deployments`. The docs say types are
  case-insensitive and you can use the singular, plural or short form: `pod`, `pods` and `po` all
  work.
- **NAME** picks one object. Leave it out to get all objects of that type. Names are case-sensitive.
- **flags** change the behaviour: `-n` for a namespace (lesson 5.4), `-o` for an output format.

Two equal ways to name one object: `kubectl get node cafe-worker` or `kubectl get node/cafe-worker`.

## get and describe

> **Key idea:** `get` gives a **list**; `describe` gives the **story** of one object.

`kubectl get nodes` (lesson 3.1) prints one line per node. Add `-o wide` for more columns: for
nodes, the internal IP address, the operating system and the container runtime.

`kubectl describe` prints everything interesting about one object in a readable form, including its
recent **events**: short messages from Kubernetes about what happened to it.

```bash
kubectl describe node cafe-worker
```

You'll see the node's labels, its conditions (such as `Ready`, from lesson 2.2), how much CPU and
memory it has, the Pods running on it, and events at the end. When something doesn't work later in
the course, `describe` is usually the first command to run, and its events the first place to read.

## Types and fields

> **Key idea:** the cluster itself can tell you what it **knows** about.

Which types exist? Ask the API server:

```bash
kubectl api-resources
```

A few lines of the output, from a Kubernetes 1.37 API server:

```text
NAME          SHORTNAMES   APIVERSION   NAMESPACED   KIND
namespaces    ns           v1           false        Namespace
nodes         no           v1           false        Node
pods          po           v1           true         Pod
services      svc          v1           true         Service
deployments   deploy       apps/v1      true         Deployment
```

The `SHORTNAMES` column is why `kubectl get deploy` works. `NAMESPACED` tells you whether the type
lives inside a namespace (lesson 5.4).

What does a field mean? `kubectl explain` reads the documentation built into the API server:

```bash
kubectl explain node.spec.unschedulable
```

```text
KIND:       Node
VERSION:    v1

FIELD: unschedulable <boolean>


DESCRIPTION:
    Unschedulable controls node schedulability of new pods. By default, node is
    schedulable. More info:
    https://kubernetes.io/docs/concepts/nodes/node/#manual-node-administration
```

That is the API server's own text, so it always matches your cluster's version. Use `explain` with
any type and a path of fields separated by dots; leave the path out to see the top level.

## Output formats

> **Key idea:** `-o` changes **how** the answer is printed, not what is asked.

| Flag | Prints |
|---|---|
| `-o wide` | the normal table plus extra columns |
| `-o yaml` | the complete object, as stored by the API server |
| `-o json` | the same, as JSON |
| `-o name` | just `type/name`, one per line |
| `-o jsonpath=...` | only the fields you pick |

`-o yaml` shows far more than the table: every setting, plus a `status` section that Kubernetes
keeps up to date. Lesson 5.2 explains that layout.

**JSONPath** picks fields out of the object. The expression starts at the object (or, for a list,
at a wrapper with an `items` field) and follows field names:

```bash
kubectl get nodes -o jsonpath='{.items[*].metadata.name}'
```

```text
cafe-control-plane cafe-worker cafe-worker2
```

`items[*]` means "every item in the list". The docs add a Windows note: a template that contains
spaces must be wrapped in double quotes there, not single quotes.

## Try it

> **Key idea:** the control plane from lesson 2.1 runs as **Pods** you can list.

**Step 1. Describe a node.** Run `kubectl describe node cafe-worker` and find its `Ready` condition,
its CPU and memory, and the events at the end.

**Step 2. Pick fields.** Run the JSONPath command above, then try `-o name` and `-o wide` on nodes.

**Step 3. Look inside kube-system.** Every cluster has a namespace called `kube-system` for
Kubernetes's own parts. On a kind cluster, the control-plane components run there as Pods on the
control-plane node:

```bash
kubectl get pods -n kube-system
```

Look for these names in the list (each has the node name or a random ending added):

- `kube-apiserver-cafe-control-plane`, `etcd-cafe-control-plane`,
  `kube-scheduler-cafe-control-plane`, `kube-controller-manager-cafe-control-plane`: the control
  plane;
- `kube-proxy-...`: one per node (lesson 2.2);
- `kindnet-...`: kind's network plugin, one per node;
- `coredns-...`: the cluster DNS add-on.

You now see in your own cluster everything chapter 2 described. Don't change anything in
`kube-system`: the cluster depends on it.

> **You might think:** kubectl logs in to the nodes to find these answers.
>
> **Actually:** kubectl only ever talks to the API server. Even `describe node` is assembled from
> what the kubelet reported to the API server.

## Common mistakes

- **Mistyped names.** Types are case-insensitive, names are not. `kubectl get node Cafe-Worker`
  finds nothing.
- **Looking in the wrong namespace.** Without `-n`, kubectl uses the default namespace, so
  `kubectl get pods` shows nothing from `kube-system`. Lesson 5.4 explains namespaces.
- **Reading only the table.** The table hides most fields. Use `describe` for the story and
  `-o yaml` for the full object.
- **Quoting JSONPath wrongly.** Shells treat braces and quotes differently; if you get an error,
  check the quotes first.

## Recap

- kubectl sends requests to the API server: `kubectl [command] [TYPE] [NAME] [flags]`.
- `get` lists objects, `describe` shows one object with its events.
- `api-resources` lists the types; `explain` shows what a field means.
- `-o wide|yaml|json|name|jsonpath` changes the output.
- The control-plane components run as Pods in `kube-system`.

**You now know how to ask the cluster anything.** Next, lesson 3.3 gets the café's own images into
the cluster, so it has something to run.
