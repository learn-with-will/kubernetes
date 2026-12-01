---
slug: pods
title: "Pods"
topic: pod-basics
kind: task
summary: "Run the café's order API in its first Pod: what a Pod is, what its containers share, the manifest, and kubectl apply, get, logs, port-forward and delete."
goal: "Explain what a Pod is and what its containers share, write a Pod manifest, apply it, find its address and node, read its logs, reach it and delete it."
requires: [kubectl, cafe-images]
api: ["kind: Pod", "kubectl logs", "kubectl port-forward"]
tags: [pods, manifests, logs, port-forward]
related: [pod-lifecycle, pod-wont-start, deployments-and-replicasets]
---
## Why you need it

> **Key idea:** Kubernetes never runs a bare container; it runs **Pods**.

The café's images are inside the cluster (lesson 3.3). Now the cluster should run one. In Docker
you'd type `docker run`. Kubernetes has no "run this container" object: the smallest thing it
schedules, starts and watches is a **Pod**, and containers always live inside one.

This lesson runs the order API in a single Pod and looks at it from every side. You'll rarely create
Pods by hand later (chapter 6 explains why), but everything Deployments do is built from Pods, so
it pays to know them well.

## Pods

> **Key idea:** a Pod is a **wrapper** around one container, sometimes a few.

> **Pod:** in the docs' words, "the smallest deployable units of computing that you can create and
> manage in Kubernetes": a group of one or more containers with shared storage and network, and a
> specification for how to run them.

The name comes from a pod of whales or a pea pod: a few things kept together. The docs describe two
ways to use Pods:

- **One container per Pod.** By far the most common. The Pod is a wrapper around the café's API
  container, and Kubernetes manages the Pod rather than the container directly.
- **Several containers that must work together.** For example, the app plus a helper that ships its
  logs. The docs call this a relatively advanced case, for tightly coupled containers only. Lesson
  11.2 covers it.

What you should **not** do is put three copies of the API into one Pod to get three copies. The docs
are explicit: you don't need several containers for replication; that's what workload objects like
Deployments are for.

## What containers in a Pod share

> **Key idea:** containers in one Pod share **one network address**.

Every Pod gets its own IP address inside the cluster. All containers in the Pod share it, along with
its ports, so they can reach each other on `localhost`, and only they can. Containers in different
Pods have different addresses.

Containers in a Pod can also share storage, called volumes (chapter 11). And they always run
together: the docs say a Pod's contents are always co-located and co-scheduled, meaning they land
on the same node at the same time.

## The Pod manifest

> **Key idea:** a manifest is the Pod's **desired state**, written down.

Save this file next to the café's folders, in a new folder `k8s`:

```yaml
# k8s/api-pod.yaml
apiVersion: v1
kind: Pod
metadata:
  name: cafe-api
  labels:
    app: cafe-api
spec:
  containers:
    - name: api
      image: cafe-api:1.0
      ports:
        - containerPort: 3000
```

- **`kind: Pod`** and **`apiVersion: v1`** say what type of object this is.
- **`metadata.name`** is the Pod's name; **`labels`** are tags for finding it later (lesson 5.3).
- **`spec.containers`** lists the containers: here one, called `api`, from the image you loaded.
- **`containerPort: 3000`** documents the port the API listens on.

Lesson 5.2 explains the manifest format in full. For now, read it as "one Pod named `cafe-api`
running `cafe-api:1.0`".

## Try it

**Step 1. Create the Pod.**

```bash
kubectl apply -f k8s/api-pod.yaml
kubectl get pods -o wide
```

`apply` prints `pod/cafe-api created`. The list shows the Pod's `STATUS`, first `Pending` while it
is scheduled and started, then `Running`. `-o wide` adds its `IP` and the `NODE` it landed on, one
of `cafe-worker` or `cafe-worker2`. You didn't choose the node; the scheduler did (lesson 2.2).

**Step 2. Read its logs.** What the container writes to its output can be read through kubectl:

```bash
kubectl logs cafe-api
```

```text
Order API listening on port 3000
```

**Step 3. Reach it.** The Pod's IP address only works inside the cluster. For testing, kubectl can
forward a port on your computer to the Pod:

```bash
kubectl port-forward pod/cafe-api 8080:3000
```

It prints two lines like the docs' example, `Forwarding from 127.0.0.1:8080 -> 3000` and the same
for `[::1]`, and then waits. The docs note that `port-forward` does not return, so open a second
terminal and ask for the menu:

```bash
curl http://localhost:8080/menu
```

```text
[{"id":"latte","name":"Latte","price":3.5},{"id":"scone","name":"Scone","price":2.8},{"id":"tea","name":"Tea","price":2.2}]
```

Press Ctrl+C in the first terminal to stop forwarding.

**Step 4. Change it.** Edit the file and run `kubectl apply` again. Changing the image works. But
change `containerPort` to `3001`, and the API server refuses with a message that begins:

```text
The Pod "cafe-api" is invalid: spec: Forbidden: pod updates may not change fields other than `spec.containers[*].image`,...
```

A running Pod can't be reshaped: almost every field is fixed once it exists. To change it you delete
it and create a new one, which is one more reason for Deployments (chapter 6).

**Step 5. Delete it.**

```bash
kubectl delete pod cafe-api
```

kubectl 1.37 confirms with `pod "cafe-api" deleted from default namespace`. Run `kubectl get pods`:
the Pod is gone, and nothing brings it back. Lesson 4.2 explains why.

> **You might think:** a Pod is just Kubernetes's word for a container.
>
> **Actually:** a Pod is a wrapper with its own address, which one or more containers share.
> Kubernetes schedules and tracks the Pod; the containers inside live and die with it.

## Common mistakes

- **Expecting to reach the Pod's IP from your computer.** It is a cluster-internal address. Use
  `port-forward` for testing, and a Service for real traffic (chapter 7).
- **Packing unrelated apps into one Pod.** The website and the API go in separate Pods: they scale
  and update separately.
- **Editing a running Pod's fields.** Most changes are refused. Delete and recreate it, or let a
  Deployment do it.
- **Forgetting the terminal with `port-forward`.** It keeps running until you press Ctrl+C.

## Recap

- A Pod is the smallest thing Kubernetes runs: one or more containers sharing a network address,
  ports and volumes, always placed together.
- One container per Pod is the common case; more copies means more Pods, not more containers.
- `kubectl apply -f` creates a Pod from its manifest; `get pods -o wide` shows its IP and node.
- `kubectl logs` shows its output; `kubectl port-forward` reaches it for testing.
- Almost nothing in a running Pod can be changed; `kubectl delete pod` removes it for good.

**You now know how to run, inspect and remove a Pod.** Next, lesson 4.2 follows a Pod through its
life: phases, restarts, and why a deleted Pod stays deleted.
