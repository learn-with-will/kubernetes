---
slug: namespaces
title: "Namespaces"
topic: objects-and-manifests
kind: task
summary: "Give the café its own space in the cluster: what namespaces do, the four every cluster starts with, creating cafe, and objects outside any namespace."
goal: "Explain what a namespace scopes, create the cafe namespace, target it with -n or a context default, and tell namespaced from cluster-wide objects."
requires: [manifests, kubectl]
api: ["kind: Namespace", "kubectl -n", "kubectl config set-context"]
tags: [namespaces, multi-team, kubectl, scoping]
related: [labels-and-selectors, deployments-and-replicasets, rbac]
---
## Why you need it

> **Key idea:** a namespace is a **folder** for objects inside one cluster.

So far every Pod went into a namespace called `default`, because you didn't name one. That works for
one person experimenting. But the café's cluster will soon hold the ordering app, the kitchen team's
tools and maybe a test copy of everything. Two things called `cafe-api` can't sit side by side, and
"delete everything for the test copy" should be one command, not a careful search.

Namespaces solve that. This lesson creates the `cafe` namespace that the rest of the course uses.

## Namespaces

> **Key idea:** names must be unique **within** a namespace, not across them.

> **Namespace:** in the docs' words, "a mechanism for isolating groups of resources within a single
> cluster".

What a namespace gives you:

- **A scope for names.** `cafe-api` can exist in `cafe` and in `cafe-test` at the same time.
- **A unit to manage.** Permissions (lesson 14.2) and resource limits (lesson 10.3) can be set per
  namespace.
- **A unit to delete.** Deleting a namespace deletes everything in it.

What it doesn't give you: namespaces can't be nested, each object is in exactly one, and by
themselves they don't stop Pods in different namespaces from talking to each other (that takes
network policies, lesson 14.4).

The docs also say when **not** to bother: for clusters with a few to tens of users, "you should not
need to create or think about namespaces at all", and different versions of the same software belong
in the same namespace, told apart by labels. The café uses one namespace per app or team, and the
docs' advice to avoid `default` for production.

## The initial namespaces

> **Key idea:** a new cluster already has **four** namespaces.

```bash
kubectl get namespaces
```

The docs list the four every cluster starts with:

| Namespace | What it's for |
|---|---|
| `default` | used when you don't name a namespace |
| `kube-node-lease` | the nodes' heartbeat Leases (lesson 2.2) |
| `kube-public` | readable by all clients; mostly unused |
| `kube-system` | objects created by Kubernetes itself (lesson 3.2) |

A kind cluster adds one more, `local-path-storage`, for its storage add-on (chapter 11). The docs
ask you not to create namespaces starting with `kube-`: that prefix is reserved.

## Try it

**Step 1. Create the namespace from a manifest**, so it is part of the café's files:

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: cafe
```

```bash
kubectl apply -f k8s/namespace.yaml
```

The API server adds a label to every namespace, `kubernetes.io/metadata.name: cafe`, so namespaces can
be selected by name like anything else (lesson 5.3).

**Step 2. Put objects in it.** Either add `namespace: cafe` under `metadata` in a manifest, or pass
`-n cafe` (short for `--namespace`) on the command line:

```bash
kubectl apply -f k8s/api-pod.yaml -n cafe
kubectl get pods -n cafe
kubectl get pods
```

The last command shows nothing from the café: without `-n`, kubectl looks in `default`. To see every
namespace at once, use `-A` (`--all-namespaces`).

**Step 3. Make `cafe` the default for your context.** Typing `-n cafe` every time gets old. The docs
show how to save a namespace in the current context:

```bash
kubectl config set-context --current --namespace=cafe
kubectl config view --minify
```

The second command shows the current context; look for `namespace: cafe`. From now on, commands
without `-n` go to `cafe` in this context. This course still writes `-n cafe` in examples, so they
work whatever your default is.

**Step 4. Clean up the test Pod.**

```bash
kubectl delete pod cafe-api -n cafe
```

## Namespaced and cluster-wide objects

> **Key idea:** some objects belong to the **whole cluster**, not to a namespace.

Most objects you'll create live in a namespace: Pods, Deployments, Services, settings. Some don't:
the docs name Nodes and PersistentVolumes (chapter 11), and namespaces themselves aren't in a
namespace. Ask the cluster for the full lists:

```bash
kubectl api-resources --namespaced=true
kubectl api-resources --namespaced=false
```

The `NAMESPACED` column you met in lesson 3.2 shows the same thing. `-n` has no effect on cluster-wide
objects: `kubectl get nodes -n cafe` lists every node.

## Deleting a namespace

> **Key idea:** deleting a namespace deletes **everything** in it.

The docs' warning is short: `kubectl delete namespace ...` "deletes _everything_ under the
namespace!" It is asynchronous, so the namespace shows `Terminating` for a while.

That is handy for a test copy (`kubectl delete namespace cafe-test` cleans it all up) and dangerous
anywhere else. Kubernetes doesn't ask for confirmation.

> **You might think:** namespaces keep teams completely apart.
>
> **Actually:** they separate names, permissions and quotas. Network traffic between namespaces is
> allowed until network policies say otherwise.

## Common mistakes

- **"No resources found" when the Pods exist.** They are in another namespace. Add `-n` or use `-A`.
- **Forgetting which default namespace your context has.** Check with `kubectl config view --minify`
  before deleting anything.
- **One namespace per version.** Versions of the same app belong together, separated by labels.
- **Deleting a namespace to remove one object.** It takes everything with it.

## Recap

- A namespace isolates a group of objects in one cluster; names must be unique only within it.
- New clusters have `default`, `kube-node-lease`, `kube-public` and `kube-system`; kind adds
  `local-path-storage`.
- Set the namespace in `metadata.namespace` or with `-n`; `-A` shows all namespaces.
- `kubectl config set-context --current --namespace=cafe` makes `cafe` the default.
- Nodes, PersistentVolumes and namespaces are cluster-wide.
- Deleting a namespace deletes everything in it, without asking.

**You now know how to give the café its own space in the cluster.** Next, chapter 6 hands the café's
API to a Deployment in that namespace, starting with lesson 6.1.
