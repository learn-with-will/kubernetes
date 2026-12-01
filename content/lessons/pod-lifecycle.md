---
slug: pod-lifecycle
title: "The Pod lifecycle"
topic: pod-basics
kind: concept
summary: "A Pod's phases, its containers' states, how the kubelet restarts crashed containers, and why a lost Pod never comes back by itself."
goal: "Name the Pod phases and container states, explain restartPolicy and restart back-off, and explain why a deleted or lost Pod is replaced only by a controller."
requires: [pods]
tags: [pods, lifecycle, restart-policy, crashloopbackoff]
related: [pod-wont-start, deployments-and-replicasets, nodes]
---
## Why you need it

> **Key idea:** a Pod is born, runs, and **ends**; it never moves.

In lesson 4.1 the café's API ran in a Pod, and when you deleted it, it stayed deleted. That surprises
many people: isn't Kubernetes supposed to heal things?

It does, but at two different levels. Inside a Pod, the node's kubelet restarts crashed containers.
The Pod itself, though, has a fixed life: once it ends, nothing inside it can bring it back. Knowing
where one level stops and the other starts explains most of what you'll see in `kubectl get pods`.

## Pod phases

> **Key idea:** the **phase** is a one-word summary of where a Pod is in its life.

The docs define five phases:

| Phase | Meaning |
|---|---|
| `Pending` | accepted, but not all containers are set up yet: waiting to be scheduled or pulling images |
| `Running` | bound to a node, all containers created, at least one running or (re)starting |
| `Succeeded` | all containers ended successfully and won't be restarted |
| `Failed` | all containers ended, at least one in failure, and won't be restarted |
| `Unknown` | the Pod's state couldn't be obtained, usually because its node can't be reached |

The café's API is a server, so a healthy API Pod stays `Running`. `Succeeded` is for work that
finishes, such as the nightly report in chapter 12.

**Phase is not the same as STATUS.** The `STATUS` column of `kubectl get pods` is a display field
for people. It often shows the phase, but it can also show things like `CrashLoopBackOff` or
`Terminating`. The docs warn not to confuse the two: the phase is part of the Pod object; the status
column is kubectl's summary.

## Container states

> **Key idea:** inside a Pod, each **container** has its own state.

The docs list three container states:

- **`Waiting`**: not running yet, still doing what it needs to start, such as pulling the image.
  kubectl shows a reason, for example `ContainerCreating` or `ImagePullBackOff`.
- **`Running`**: executing without problems. kubectl shows when it started.
- **`Terminated`**: it ran and then ended, successfully or not. kubectl shows a reason, an exit code,
  and the start and finish times.

`kubectl describe pod` prints each container's `State` and, after a restart, its `Last State`: the
state of the previous run, with its exit code. That second one is where crash causes hide (lesson
4.3).

## Restart policy

> **Key idea:** the kubelet **restarts** containers; how eagerly is up to `restartPolicy`.

A Pod's `spec.restartPolicy` decides what happens when a container ends. The docs give three
values, with `Always` as the default:

- **`Always`**: restart the container whenever it ends, even successfully. Right for servers like
  the café's API.
- **`OnFailure`**: restart only if it ended with an error. Right for tasks that should finish.
- **`Never`**: don't restart.

A restart happens **inside the same Pod on the same node**: same Pod name, same IP address, a fresh
container. The `RESTARTS` column of `kubectl get pods` counts them.

## Restart back-off

> **Key idea:** a container that keeps crashing is restarted **more and more slowly**.

The docs describe the sequence. The first restart is immediate. After that, the kubelet waits longer
each time: an exponential back-off of 10 seconds, 20, 40 and so on, capped at 300 seconds (5
minutes). If a container then runs for 10 minutes without problems, the delay is reset.

While the kubelet is waiting between restarts, kubectl shows the Pod's status as
**`CrashLoopBackOff`**. It isn't a phase and it isn't the cause; it means "this container keeps
failing, and I'm waiting before trying again". The docs list typical causes: application errors,
wrong configuration such as a missing environment variable or file, too little memory or CPU, and
failing health checks (chapter 9). Lesson 4.3 shows how to find which one.

> **You might think:** `CrashLoopBackOff` is an error you have to clear.
>
> **Actually:** it is the kubelet pausing between restarts. Fix the reason the container exits, and
> the next restart succeeds on its own.

## Pods don't move

> **Key idea:** a Pod is scheduled **once**; it is replaced, never moved.

The docs are direct: Pods are scheduled only once in their lifetime, and a Pod "is never
'rescheduled' to a different node". The kubelet can restart containers, but it can't save the Pod
itself when:

- **you delete it**, as in lesson 4.1;
- **its node fails**: the Pod is treated as unhealthy and eventually deleted (lesson 2.2);
- **it is evicted**: the docs say a Pod won't survive an eviction because a node runs short of
  resources or goes into maintenance (chapters 10 and 15).

In each case the fix is a **new** Pod: same template, new UID, maybe a different node. Something
has to create it. A bare Pod has nobody to do that, which is why the docs say you'll rarely create
Pods directly and should use controllers such as Deployments instead. Lesson 6.1 hands the café's
API to one.

## Common mistakes

- **Reading `STATUS` as the phase.** `CrashLoopBackOff` and `Terminating` are kubectl's summaries,
  not phases. Use `describe` for the full picture.
- **Expecting a crashed container to get a new Pod.** A crash restarts the container in the same Pod;
  the Pod's name and address stay.
- **Expecting a deleted Pod to come back.** Without a controller, nothing recreates it.
- **Using `restartPolicy: Always` for a one-off task.** It restarts even after success. Tasks belong
  in Jobs (chapter 12).

## Recap

- Pod phases: `Pending`, `Running`, `Succeeded`, `Failed`, `Unknown`; `STATUS` in kubectl is a
  display summary.
- Containers are `Waiting`, `Running` or `Terminated`; `Last State` shows the previous run.
- `restartPolicy` is `Always` (default), `OnFailure` or `Never`; restarts stay in the same Pod.
- Repeated crashes are restarted with back-off from 10 s up to 5 minutes: `CrashLoopBackOff`.
- A Pod is never moved; a deleted, lost or evicted Pod needs a controller to replace it.

**You now know how a Pod lives and where self-healing stops.** Next, lesson 4.3 takes a Pod that
won't start and finds out why.
