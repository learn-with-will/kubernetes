---
slug: pod-termination
title: "Pod termination"
topic: health-checks
kind: concept
summary: "What happens when a Pod stops: the grace period, preStop hooks, SIGTERM and SIGKILL, and why traffic can still arrive while the café's API shuts down."
goal: "Follow a Pod's shutdown step by step, set terminationGracePeriodSeconds and a preStop hook, and make the café's API finish its orders during a rolling update."
requires: [probes, rolling-updates-and-rollbacks]
api: ["terminationGracePeriodSeconds", "preStop", "SIGTERM"]
tags: [termination, graceful-shutdown, prestop, sigterm]
related: [probes, probe-design, rolling-updates-and-rollbacks]
---
## Why you need it

> **Key idea:** every rolling update **stops** Pods, and stopping can drop orders.

Lesson 6.2 promised that rolling updates keep the café serving. They do, mostly. But each update stops
old Pods, and a Pod that is stopped carelessly may be in the middle of saving an order, or may still
receive a request a moment after it stopped listening. At the lunch rush, "mostly" means real customers
seeing errors.

Kubernetes gives every Pod a chance to finish its work before it stops. This lesson follows that
shutdown step by step, and shows the two settings that make it fit the café's API.

## The grace period

> **Key idea:** a Pod is asked to stop **politely** first, and forced only later.

The docs describe the design: when you delete a Pod, the kubelet "attempts graceful shutdown". It asks
the container runtime to send the main process in each container a `TERM` signal (SIGTERM), with a
**grace period**. If processes are still running when the grace period expires, they get the `KILL`
signal (SIGKILL), which can't be caught or ignored.

The grace period is the Pod's `terminationGracePeriodSeconds`, by default **30 seconds**. It applies
whenever a Pod stops: deleted by you, replaced in a rolling update, evicted, or after a failed liveness
probe.

The café's API is already prepared. Its `SIGTERM` handler from the Docker course stops accepting new
connections, lets open requests finish, closes the database connections and exits:

```javascript
// cafe-api/server.js (part)
process.on("SIGTERM", () => {
  console.log("SIGTERM received, closing the server");
  server.close(() => pool.end().then(() => process.exit(0)));
});
```

An app without a handler gets no clean shutdown. Worse, a program running as process 1 in its
container, as Node.js does here, may ignore SIGTERM entirely (the Docker course's lesson on `CMD` and
`ENTRYPOINT` explains why). It then keeps running until the grace period ends and SIGKILL cuts it off,
in the middle of whatever it was doing.

## Shutdown step by step

> **Key idea:** leaving the Service and receiving SIGTERM happen **at the same time**.

Here is the docs' termination flow, applied to one API Pod:

```sequence
@steps
actor cp: Control plane | API server, controllers @neutral
actor kub: kubelet | on the Pod's node @primary
actor app: API container | node server.js @amber
note cp: the Pod is marked Terminating; the grace period starts
= A rolling update or kubectl delete pod asks for the Pod to go. kubectl now shows it as Terminating.
kub -> app: run the preStop hook, if there is one
= The kubelet sees the Pod is terminating and starts the local shutdown. A preStop hook runs first.
kub -> app: send SIGTERM
= Then the main process gets SIGTERM. The café's API stops accepting connections and finishes open requests.
note cp: at the same time: the Pod's endpoint is marked not ready
= In parallel, the control plane takes the Pod out of service in its EndpointSlices. Load balancers stop using it.
kub -> app: SIGKILL, only if still running after the grace period
= If the process hasn't exited when the grace period ends, it is killed.
```

The important word is **parallel**. The docs say the control plane evaluates removing the Pod from
EndpointSlices "at the same time as the kubelet is starting graceful shutdown". The change then has to
reach every node's kube-proxy and every other client through their own watches, which takes a moment.
During that moment, a new request can still be sent to a Pod that has already stopped accepting
connections, and fail.

## preStop hooks

> **Key idea:** a short **preStop** pause lets traffic move away before SIGTERM.

A **preStop hook** runs in the container before SIGTERM is sent. The docs list three kinds of handler:
`exec` (a command in the container), HTTP (a request to the container) and **sleep** (a pause, run by
the kubelet itself, so the image needs no `sleep` program).

A few seconds of sleep gives the rest of the cluster time to stop sending new requests, so that when
SIGTERM arrives, only requests already in progress remain:

```yaml
# k8s/api-deployment.yaml (part)
    spec:
      terminationGracePeriodSeconds: 30
      containers:
        - name: api
          lifecycle:
            preStop:
              sleep:
                seconds: 5
```

Two rules from the docs to keep in mind:

- The grace period **includes** the preStop hook: the countdown starts before the hook runs. A 5-second
  sleep leaves 25 seconds for the API to finish.
- If the hook needs longer than the grace period, raise `terminationGracePeriodSeconds`. When a hook is
  still running at the end, the kubelet allows only a one-off 2-second extension.

The 5 seconds here is a starting value for the café, not a number from the docs; how long your cluster
needs depends on how quickly its endpoint changes spread.

> **You might think:** Kubernetes stops sending traffic to a Pod first, and only then stops the Pod.
>
> **Actually:** both start together. A short preStop pause is how you make "stop traffic" win the race.

## Several containers

> **Key idea:** without sidecars, containers in one Pod stop in **no particular order**.

The docs note that the containers of a Pod receive SIGTERM "at different times and in an arbitrary
order", unless the Pod has sidecar containers, which get special ordering (lesson 11.2). If one
container must outlive another, use a preStop hook or a sidecar.

## Common mistakes

- **No SIGTERM handler.** The app never shuts down cleanly; as process 1 it may wait for SIGKILL.
- **Shell-form `CMD`.** The shell, not Node.js, is process 1 and may not pass SIGTERM on (the Docker
  course's lesson on `CMD` and `ENTRYPOINT`). The café's exec-form `CMD` is right.
- **A preStop sleep longer than the grace period.** The container is killed during the sleep.
- **A huge grace period "to be safe".** Rolling updates and node drains wait for it. Fit it to the app.

## Recap

- Stopping a Pod: grace period starts, preStop hook, SIGTERM, then SIGKILL after the grace period.
- The default grace period is 30 seconds (`terminationGracePeriodSeconds`) and includes the hook.
- Removing the Pod from Services happens in parallel with SIGTERM, so late requests can still arrive.
- A short `preStop` `sleep` lets traffic move away before the app stops accepting connections.
- The app must handle SIGTERM: stop accepting, finish open work, exit.

**You now know how the café's API stops without dropping orders.** Next, chapter 10 looks at the CPU and
memory each Pod may use, starting with lesson 10.1.
