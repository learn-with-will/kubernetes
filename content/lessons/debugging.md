---
slug: debugging
title: "Debugging"
topic: cluster-observability
kind: task
summary: "From symptom to cause: a checklist, kubectl exec, ephemeral debug containers for minimal images, debugging a copy of a Pod, and debugging a node."
goal: "Work through a debugging checklist, use kubectl exec, attach an ephemeral container, debug a copy of a crashing Pod, and inspect a node."
requires: [logs-and-events, metrics, pod-security]
api: ["kubectl debug", "kubectl exec", "--profile"]
tags: [debugging, troubleshooting, ephemeral-containers, kubectl]
related: [logs-and-events, pod-wont-start, service-no-endpoints]
---
## Why you need it

> **Key idea:** most problems are found by **looking in the right order**.

You've met many failures one at a time: Pods that won't start (4.3), Services with no endpoints (7.4),
containers that keep restarting (10.4), Deployments that get no Pods (10.3, 14.3). In a real incident you
don't know which one it is yet. This lesson gives the order to look in, and the tools for when logs and
`describe` aren't enough: getting **inside** a running Pod, even one with no shell.

## The checklist

> **Key idea:** follow the request, from the **outside in**.

When "the café is broken", walk the path a customer's order takes, and at each step ask one question:

1. **Gateway** (lesson 13.3): `kubectl get gateway,httproute -n cafe`. Programmed, with an address? Routes
   accepted?
2. **Service** (lessons 7.1, 7.4): `kubectl describe service cafe-web -n cafe`. Any endpoints?
3. **Pods**: `kubectl get pods -n cafe -o wide`. Running and ready? Restarting? Pending?
4. **One Pod**: `kubectl describe pod <name> -n cafe`: state, last state, events at the bottom.
5. **Logs**: `kubectl logs <name> -n cafe`, and `--previous` after a restart (lesson 18.1).
6. **Namespace events**: `kubectl events -n cafe --types=Warning`.
7. **Resources**: `kubectl top pods -n cafe` against the requests and limits (lesson 18.2).
8. **Inside**: only now, a shell or a debug container, below.

Most incidents end by step 5. The rest of this lesson is for those that don't.

## kubectl exec

> **Key idea:** run a command **inside** an existing container.

The docs' form: `kubectl exec <pod> -c <container> -- <command> <args>`, and `-it` with `sh` for an
interactive shell:

```bash
kubectl exec -it deployment/cafe-api -n cafe -- sh
```

Inside the API container you can check environment variables, read files, or look up names. It has limits:
the container needs the tools you want to use, and a shell at all. Hardened and minimal images, such as
**distroless** images, deliberately have neither. And `exec` doesn't help if the container keeps crashing.

## Ephemeral debug containers

> **Key idea:** **add** a temporary container with your tools to a running Pod.

The docs describe **ephemeral containers** as containers that run temporarily in an existing Pod "to
accomplish user-initiated actions such as troubleshooting". They are never restarted, may not have ports or
probes, and can't be removed from the Pod afterwards; the feature is stable since Kubernetes 1.25.
`kubectl debug` adds one:

```bash
kubectl debug -it <api pod> -n cafe --image=busybox:1.36 --target=api
```

You get a busybox shell **in the API's Pod**: same network (so `wget -qO- localhost:3000/health` reaches the
API), and with `--target=api`, the docs explain, the same process namespace as that container, so `ps` shows
the API's process. The `--target` support depends on the container runtime.

**Pod Security.** The café's namespace enforces `restricted` (lesson 14.3), and a debug container is checked
like any other. kubectl's `--profile` option picks security settings for it; its help lists `general` (the
default), `baseline`, `restricted`, `netadmin` and `sysadmin`, and the docs suggest `--profile=restricted` or
`baseline` for namespaces with those standards.

## Debugging a copy

> **Key idea:** for a crashing Pod, debug a **copy** with a different command.

If a container crashes at start, there's nothing to `exec` into. The docs show how to create a copy of the Pod
with the command replaced by a shell:

```bash
kubectl debug <api pod> -n cafe -it --copy-to=cafe-api-debug --container=api -- sh
```

The copy, `cafe-api-debug`, starts the API's image with `sh` instead of `node server.js`, with the same
environment and volumes. Run `node server.js` by hand inside it and read the error. kubectl's help says the copy
drops the original labels and probes unless you add `--keep-labels` or `--keep-liveness`/`--keep-readiness`,
so it isn't selected by the Service and takes no traffic. Delete it when you're done.

## Debugging a node

> **Key idea:** `kubectl debug node/...` gives you a shell **on the node**.

When the problem is the node itself (a full disk, the kubelet), the docs' command deploys a Pod onto that
node:

```bash
kubectl debug node/cafe-worker -it --image=busybox:1.36
```

The docs: the debugging Pod "can access the root filesystem of the Node, mounted at `/host`", so node logs
such as `/host/var/log/containerd.log` and `/host/var/log/kubelet.log` are readable, where the node has them.
This is powerful access to a node; delete the debugging Pod afterwards, and restrict who may do this with RBAC
(lesson 14.2).

> **You might think:** to debug a Pod you need to install tools into its image.
>
> **Actually:** keep images minimal and bring the tools with `kubectl debug` when you need them.

## Try it

**Step 1.** Break something on purpose: scale the database to 0 (lesson 9.2) and walk the checklist until you
reach the cause. Scale it back.

**Step 2.** Attach a debug container to an API Pod with `--profile=restricted` and call `localhost:3000/ready`
from it.

**Step 3.** Make a debug copy of an API Pod, run `node server.js` in it with a wrong `PORT=3000x` (lesson 4.3)
and read the error. Delete the copy.

## Common mistakes

- **Starting inside.** Most answers are in `describe`, logs and events; check them first.
- **Debug containers in a `restricted` namespace without `--profile`.** They may be refused.
- **Forgetting the debug copy or node Pod.** Delete `cafe-api-debug` and the node-debugger Pod afterwards.
- **Fixing things from inside a container.** Changes there vanish with the container; fix the manifest.

## Recap

- Debug from the outside in: Gateway, Service, Pods, one Pod, logs, events, resources, then inside.
- `kubectl exec -it <pod> -- sh` runs commands in an existing container, if it has the tools.
- `kubectl debug -it <pod> --image=... --target=<container>` adds an ephemeral container (stable since 1.25).
- `kubectl debug <pod> --copy-to=... -- sh` debugs a copy of a crashing Pod.
- `kubectl debug node/<node>` gives a Pod with the node's file system at `/host`.

**You now know how to find out what's wrong, step by step.** Next, chapter 19 extends Kubernetes with your own
object types, starting with lesson 19.1: custom resources.
