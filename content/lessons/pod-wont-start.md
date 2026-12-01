---
slug: pod-wont-start
title: "A Pod that won't start"
topic: pod-basics
kind: troubleshoot
summary: "The café's API Pod never reaches Running. Read its status, events and logs to tell an image problem from a crashing app from a Pod nobody can place."
goal: "Diagnose ImagePullBackOff, CrashLoopBackOff and Pending with kubectl get, describe and logs --previous, and fix the usual cause of each."
requires: [pods, pod-lifecycle, cafe-images]
api: ["kubectl describe pod", "kubectl logs --previous", "kubectl get events"]
tags: [troubleshooting, imagepullbackoff, crashloopbackoff, pending]
related: [pod-lifecycle, cafe-images, nodes]
---
## What you see

A café developer creates the API Pod from lesson 4.1, with two small changes made in a hurry, and
checks on it:

```bash
kubectl apply -f k8s/api-pod.yaml
kubectl get pods
```

The Pod never becomes `Running`. Depending on the mistake, `STATUS` shows one of three things:

- **`ErrImagePull`**, then **`ImagePullBackOff`**: the image can't be fetched.
- **`CrashLoopBackOff`**, with a growing `RESTARTS` count: the container starts and dies.
- **`Pending`** for minutes: the Pod never got a node.

Each one points to a different part of the path from lesson 2.2, so each has its own fix.

## Why it happens

> **Key idea:** `STATUS` tells you **which step** failed; events and logs tell you why.

Recall the path: the scheduler picks a node, the kubelet asks the runtime to pull the image, the
container starts and runs. The docs' debugging guide starts the same way every time:

```bash
kubectl describe pod cafe-api
```

Look at the container's `State` and `Last State`, and at the **events** at the bottom. Then follow
the branch for your status.

### Image problems: ImagePullBackOff

The docs explain `ImagePullBackOff`: the container couldn't start because Kubernetes couldn't pull
its image, for example because of an invalid image name. "BackOff" means it keeps trying with a
growing delay, up to 300 seconds. The events show which image failed and why.

The usual causes on the café's kind cluster:

- **A typo in the name or tag**, such as `cafe-api:1.O` (letter O) instead of `1.0`.
- **The image was never loaded**, or was loaded into another cluster. kind's known issues show the
  message you then get from `describe`: `Failed to pull image "docker.io/my-custom-image:tag"`
  followed by `pull access denied, repository does not exist or may require authorization`. Without
  a registry name, the node looked on Docker Hub, where the café's image doesn't exist.
- **The tag is `latest` or missing.** The pull policy becomes `Always` (lesson 3.3), so the kubelet
  goes to Docker Hub even though the image is on the node.

### A crashing app: CrashLoopBackOff

Here the image was fine and the container started, then exited. The kubelet restarts it, with a
growing back-off between attempts (lesson 4.2). In the café's case, the developer added a setting
to the container with a typo in it:

```yaml
# k8s/api-pod.yaml (part)
      env:
        - name: PORT
          value: "3000x"
```

`env` sets environment variables in the container (chapter 8 covers settings). The API turns `PORT`
into a number, gets "not a number", and Node.js refuses to listen on it. The logs of the current
container may be empty because it has just restarted, so ask for the **previous** one:

```bash
kubectl logs cafe-api --previous
```

The output ends with Node.js's error, something like:

```text
RangeError [ERR_SOCKET_BAD_PORT]: options.port should be >= 0 and < 65536. Received type number (NaN).
```

In `describe`, `Last State` shows `Terminated` with exit code `1`. The docs list the typical causes of
a crash loop: application errors, configuration errors such as wrong environment variables or
missing files, too little memory or CPU, and failing health checks.

### Nobody can place it: Pending

A Pod that stays `Pending` has no node. The docs say this generally means not enough resources of
some kind. In `describe`, an event with the reason **`FailedScheduling`** comes from the scheduler
and says why no node fit: for example, the Pod asks for more memory than any node has free.
Chapter 10 shows how Pods ask for CPU and memory, and chapter 15 the other rules that limit where a
Pod may run.

## How to fix it

Fix the cause, not the Pod. A running Pod can only change its image (lesson 4.1), so for anything
else delete it and apply the corrected file:

```bash
kubectl delete pod cafe-api
kubectl apply -f k8s/api-pod.yaml
```

- **ImagePullBackOff:** correct the name or tag; load the image with `kind load docker-image ...
  --name cafe`; use a version tag. Check with `docker exec -it cafe-worker crictl images`.
- **CrashLoopBackOff:** read `kubectl logs --previous`, fix the setting or the code, rebuild with a
  new tag if the code changed, load it, and update the manifest.
- **Pending:** read the `FailedScheduling` message. Ask for less, or make room: remove Pods you
  don't need, or add a node (with kind, a line in the config file and a new cluster).

A quick overview of everything that happened recently in the namespace, newest last:

```bash
kubectl get events --sort-by=.metadata.creationTimestamp
```

> **You might think:** deleting and recreating the Pod will fix a crash loop.
>
> **Actually:** the new Pod runs the same image with the same settings and crashes the same way. Only
> changing the cause helps.

## Recap

- `ErrImagePull`/`ImagePullBackOff`: the image can't be pulled. Check name, tag and `kind load`.
- `CrashLoopBackOff`: the container keeps exiting. Read `kubectl logs --previous` and `Last State`.
- `Pending`: no node fits. Read the scheduler's `FailedScheduling` event.
- `kubectl describe pod` (state and events) is always the first step.
- Fix the cause, then delete and re-apply the Pod.

**You now know how to find out why a Pod won't start.** Next, chapter 5 explains the files you have
been applying, starting with lesson 5.1: YAML.
