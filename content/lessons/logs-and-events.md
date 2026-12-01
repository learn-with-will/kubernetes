---
slug: logs-and-events
title: "Logs and events"
topic: cluster-observability
kind: task
summary: "Read what the café's containers and the cluster say: kubectl logs and its flags, kubectl events, log files and rotation on nodes, and cluster-wide logging."
goal: "Read logs for a Pod, a container, a Deployment or a previous run, list events, explain rotation and retention, and choose a logging design."
requires: [pods, pod-lifecycle, daemonsets]
api: ["kubectl logs", "kubectl events", "--previous"]
tags: [logging, events, observability, troubleshooting]
related: [metrics, debugging, daemonsets]
---
## Why you need it

> **Key idea:** **logs** are what the app says; **events** are what Kubernetes says.

At 12:20 a customer reports a failed order. Somewhere there's a record of why: in what the API printed,
or in what Kubernetes did to its Pods around that time. You've used both since chapter 4; this lesson
collects the tools, and explains where those records live and how long they stay.

## Container logs

> **Key idea:** Kubernetes captures what each container writes to **stdout** and **stderr**.

The docs: Kubernetes captures logs from each container in a running Pod, from its standard output and
standard error streams. That's why the café's API logs with `console.log` and `console.error` rather than to
files (the Docker course made the same point).

The flags of `kubectl logs` you'll use most, all in kubectl 1.37's help:

| Command | Shows |
|---|---|
| `kubectl logs <pod> -n cafe` | everything that container has written |
| `kubectl logs <pod> -f` | keeps following new lines |
| `kubectl logs <pod> --previous` | the previous run, after a restart (lesson 4.3) |
| `kubectl logs <pod> -c log-shipper` | one container of a multi-container Pod |
| `kubectl logs -l app=cafe-api --prefix` | all Pods with a label, each line prefixed |
| `kubectl logs <pod> --since=15m --tail=100` | only recent lines |

`kubectl logs deployment/cafe-api -n cafe` picks one Pod of the Deployment; to see all of them, use the
label form.

## Logs on the node

> **Key idea:** logs are **files on the node**, and they are rotated.

The docs describe what happens underneath: the container runtime writes each container's output to log
files on its node, under `/var/log/pods`, and the kubelet serves them to `kubectl logs`. That has three
consequences:

- **Rotation.** The kubelet rotates the files: by default at `containerLogMaxSize` 10Mi, keeping
  `containerLogMaxFiles` 5. The docs add that "only the contents of the latest log file are available through
  `kubectl logs`": if a Pod writes 40 MiB and the files rotate at 10 MiB, you get at most 10 MiB.
- **Logs die with the Pod.** When a Pod is deleted, or its node is lost, its log files go too.
- **One node at a time.** `kubectl logs` reads from a Pod's node; it can't search across the cluster.

The node agent from lesson 12.3 read exactly these `/var/log/pods` folders.

## Events

> **Key idea:** events record what **Kubernetes** did, and they expire.

Events (lesson 3.2) are short records from components: the scheduler placing a Pod, the kubelet pulling an
image, a probe failing, a ReplicaSet unable to create Pods. Besides `kubectl describe`, there is a dedicated
command:

```bash
kubectl events -n cafe
kubectl events -n cafe --for pod/<pod name> --watch
kubectl events -n cafe --types=Warning
```

`--for` limits it to one object, `--types=Warning` hides the normal ones, and `--watch` waits for new events.

The important limit: events are **short-lived**. The API server's `--event-ttl` setting, by default
`1h0m0s`, is the docs' "amount of time to retain events". An incident at 12:20 investigated at 14:00 may have
no events left: read them early, or have a logging tool collect them too.

## Cluster-level logging

> **Key idea:** keep logs **outside** the cluster, searchable across Pods.

The docs are clear that "Kubernetes does not provide a native solution for cluster-level logging", and list
three common designs:

- **A node-level logging agent** on every node, reading the log files and shipping them to a backend. The
  docs recommend running it as a **DaemonSet**, and note it needs no change to the applications.
- **A sidecar** in the app's Pod (lesson 11.2), for apps that write to files or need special handling.
- **The app pushes** its logs directly to a backend.

For the café, the first is the natural fit: one agent per node collects the API's, the website's and the
database's output, and a backend keeps it longer than any Pod lives and lets you search all copies at once.

**Structured logs** make that search useful: the Docker course switched the API to JSON lines, so a backend
can filter by fields such as an order id.

> **You might think:** `kubectl logs` is the cluster's log storage.
>
> **Actually:** it reads rotated files on one node, for Pods that still exist. Lasting, searchable logs need
> a logging agent and a backend.

## Try it

**Step 1.** Follow all API Pods at once while you place an order:
`kubectl logs -l app=cafe-api -n cafe -f --prefix`.

**Step 2.** Restart one API Pod's container by deleting the Pod, then compare `kubectl logs` of the new Pod
with `kubectl events -n cafe --for pod/<old name>`: the events still describe the deleted Pod for a while.

**Step 3.** List only warnings: `kubectl events -n cafe --types=Warning`.

## Common mistakes

- **Logging to files inside the container.** `kubectl logs` doesn't see them; write to stdout and stderr.
- **Investigating hours later.** Events are kept for an hour by default.
- **Relying on `kubectl logs` for history.** Rotation and Pod deletion remove logs.
- **`kubectl logs deployment/...` and assuming it covers all Pods.** It picks one; use `-l`.

## Recap

- Kubernetes captures each container's stdout and stderr; `kubectl logs` reads them.
- Useful flags: `-f`, `--previous`, `-c`, `-l` with `--prefix`, `--since`, `--tail`.
- Log files live under `/var/log/pods` on the node, rotated at 10Mi with 5 files by default.
- `kubectl events` shows what components did; events are kept for 1 hour by default.
- Cluster-level logging needs an agent (usually a DaemonSet) and a backend.

**You now know where to read what happened.** Next, lesson 18.2 measures how the café is doing: metrics.
