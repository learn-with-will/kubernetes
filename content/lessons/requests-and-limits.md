---
slug: requests-and-limits
title: "Requests and limits"
topic: compute-resources
kind: concept
summary: "How much CPU and memory the café's Pods ask for and may use: units, requests for scheduling, limits enforced by the kernel, and in-place resize."
goal: "Write CPU and memory requests and limits in the right units, explain what the scheduler and the kernel do with each, and size the café's API."
requires: [pods, nodes, deployments-and-replicasets]
api: ["resources.requests", "resources.limits", "kubectl describe node"]
tags: [resources, requests, limits, cpu, memory]
related: [qos-and-eviction, quotas-and-defaults, container-keeps-restarting]
---
## Why you need it

> **Key idea:** without numbers, Kubernetes **guesses** where Pods fit.

The café's cluster has three nodes, each with a fixed amount of CPU and memory. So far no Pod has said
how much it needs. The scheduler places them anyway, and one hungry Pod can take memory that the
database needed, at exactly the wrong moment.

Kubernetes lets each container state two numbers per resource: what it **needs** (a request) and the
most it **may use** (a limit). The scheduler plans with the first; the kernel enforces the second.
Chapter 16's autoscaler depends on them too, so the café sets them now.

## Units

> **Key idea:** CPU in **cores** or millicores; memory in **bytes** with a suffix.

**CPU.** The docs: 1 CPU unit is 1 physical core (or 1 virtual core on a cloud machine). Fractions are
allowed and usually written in millicores: `100m`, read "one hundred millicpu", is a tenth of a core;
`500m` is half. The docs recommend the `m` form for values under 1, because it makes mistakes easier
to spot.

**Memory.** Plain bytes, or with a suffix: `Mi` and `Gi` are powers of two (mebibytes, gibibytes), `M`
and `G` are powers of ten. `128Mi` is 128 × 1024 × 1024 bytes.

Watch the case. The docs warn that a lowercase `m` means "milli": `memory: 400m` asks for 0.4 bytes.
A Kubernetes 1.37 API server accepted such a Pod, with only a warning:

```text
Warning: spec.containers[0].resources.requests[memory]: fractional byte value "400m" is invalid, must be an integer
```

You almost certainly meant `400Mi`.

## Requests

> **Key idea:** a request is a **reservation** the scheduler respects.

```yaml
# k8s/api-deployment.yaml (part)
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              memory: 256Mi
```

The scheduler adds up the requests of all Pods on each node and only places a new Pod where its request
still fits. The docs stress that it does this even if the node is actually idle: it refuses a Pod when
the requests don't fit, to protect against later peaks. A Pod whose request fits nowhere stays
`Pending` with a `FailedScheduling` event (lesson 4.3).

A request is not a cap. The docs explain that a container can use more than its request if the node has
room: with a 256 MiB memory request on an otherwise empty 8 GiB node, it "can try to use more RAM".

To see how much is reserved on a node, `kubectl describe node cafe-worker` has a section "Allocated
resources" with the sums of requests and limits.

## Limits

> **Key idea:** CPU over the limit is **slowed**; memory over the limit gets **killed**.

Limits are enforced by the kernel, through cgroups, and the two resources behave differently. In the
docs' words:

- **CPU limits are enforced by throttling.** A container can't use more CPU than its limit; when it
  tries, the kernel holds it back. The API gets slower, but keeps running.
- **Memory limits are enforced by OOM kills.** When a container uses more memory than its limit, "the
  kernel may terminate it". OOM means out of memory. This happens when the kernel detects memory
  pressure, so the docs call it reactive: a container may briefly go over and then be killed.

A killed container is restarted by the kubelet (lesson 4.2), and `kubectl describe pod` shows the reason
`OOMKilled`. Lesson 10.4 is about exactly that.

Two defaults to know. If you set a limit but no request, the docs say Kubernetes copies the limit into
the request. If you set neither, the container has no reservation and no cap, unless the namespace has
defaults (lesson 10.3).

> **You might think:** a container can never use more than its request.
>
> **Actually:** the request is what's reserved; the limit is the ceiling. Between the two, a container
> uses spare capacity when the node has it.

## Sizing the café's API

> **Key idea:** start from **measurements**, not from round numbers.

The values above (100m CPU, 128Mi requested, 256Mi memory limit) are a starting point for a small Node.js
server, not a rule. The way to size it:

1. Run it under realistic load and watch what it uses. `kubectl top pods` shows live usage once the
   metrics add-on is installed (chapter 16 adds it).
2. Set the **memory request** near normal use, and the **memory limit** with room for peaks: hitting it
   means a restart.
3. Set a **CPU request** for normal load. A CPU limit is optional: throttling slows the café's API
   down rather than killing it, so teams decide case by case.

Lesson 10.2 explains how these choices also decide which Pods go first when a node runs short.

## Changing resources

> **Key idea:** changing resources in a Deployment means **new Pods**.

Changing `resources` in a Deployment's template is a template change, so it triggers a rolling update
(lesson 6.2). For single Pods, Kubernetes also supports **in-place resize**: changing the CPU and memory
of a running container through the Pod's `resize` subresource, without replacing the Pod. The feature
became stable in Kubernetes 1.35, and a container's `resizePolicy` says whether a change needs a
restart. For the café's Deployments, the normal rolling update is simpler; chapter 16 comes back to
resizing.

## Common mistakes

- **No requests at all.** The scheduler can't plan, and the autoscaler in chapter 16 can't work.
- **`m` instead of `Mi` for memory.** `400m` is 0.4 bytes and only triggers a warning.
- **A memory limit too close to normal use.** Every peak becomes an OOM kill and a restart.
- **Requests far above real use.** Nodes look full while sitting idle, and Pods stay `Pending`.

## Recap

- CPU is counted in cores (`100m` = a tenth); memory in bytes (`128Mi`).
- Requests are reservations: the scheduler only places a Pod where its requests fit.
- A container may use more than its request when the node has room.
- CPU over the limit is throttled; memory over the limit can be OOM-killed.
- A limit without a request copies the limit; in-place resize (stable since 1.35) changes a running Pod.

**You now know how the café's Pods claim CPU and memory.** Next, lesson 10.2 shows what happens when a
node runs short anyway.
