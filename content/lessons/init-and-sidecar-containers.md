---
slug: init-and-sidecar-containers
title: "Init and sidecar containers"
topic: storage
kind: concept
summary: "Containers that help the main one: init containers that run to completion before it starts, and sidecar containers that start first and keep running beside it."
goal: "Add an init container that waits for the café's database, add a sidecar that shares an emptyDir with the app, and explain the start and stop order of both."
requires: [volumes, pods, pod-termination]
api: ["initContainers", "restartPolicy: Always", "emptyDir"]
tags: [init-containers, sidecars, multi-container, pods]
related: [volumes, pods, jobs]
---
## Why you need it

> **Key idea:** some jobs belong **next to** the app, not inside it.

Lesson 4.1 said that most Pods hold one container, and that putting several containers in a Pod is for
tightly coupled helpers. Two kinds of helper are common enough that Kubernetes has special support for
them:

- something that must happen **before** the app starts, such as waiting until the café's database
  answers;
- something that must run **alongside** the app for its whole life, such as shipping its log files
  somewhere.

Neither belongs in the API's image: the first is setup, the second is someone else's tool. Kubernetes
calls them **init containers** and **sidecar containers**.

## Init containers

> **Key idea:** init containers run **one by one, to completion**, before the app starts.

The docs list what makes them different from regular containers: init containers "always run to
completion", and each must complete successfully before the next one starts. Only then do the app
containers start. If one fails, the kubelet restarts it until it succeeds (unless the Pod's
`restartPolicy` is `Never`).

For the café's API, an init container can hold the Pod back until PostgreSQL accepts connections. It uses
the `postgres:18` image just for its `pg_isready` tool:

```yaml
# k8s/api-deployment.yaml (part)
      initContainers:
        - name: wait-for-db
          image: postgres:18
          command: ["sh", "-c", "until pg_isready -h cafe-db -U postgres; do sleep 2; done"]
```

While it waits, `kubectl get pods` shows a status like `Init:0/1`: no init containers finished, one in
total. The API's readiness probe from lesson 9.2 already keeps traffic away until the database works;
the init container additionally keeps the API from starting, and logging connection errors, in the
meantime.

Init containers support resources, volumes and security settings, but the docs note that regular ones
don't support `lifecycle` or any probes: they run once and end.

## Sidecar containers

> **Key idea:** a sidecar is an init container that **keeps running**.

The docs define a sidecar as a container that "starts before the main application container and
_continues to run_". It is written in `initContainers` with one extra line, `restartPolicy: Always`. The
feature is stable since Kubernetes 1.33.

Say the café's API wrote its order log to a file instead of its output. A sidecar shares that folder
through an `emptyDir` (lesson 11.1) and passes each new line on:

```yaml
# k8s/api-deployment.yaml (part)
        - name: log-shipper
          image: busybox:1.36
          restartPolicy: Always
          command: ["sh", "-c", "tail -F /var/log/cafe/orders.log"]
          volumeMounts:
            - name: logs
              mountPath: /var/log/cafe
```

The API container mounts the same `logs` volume at the same path, and the Pod's `volumes` list has
`- name: logs` with `emptyDir: {}`. Here the sidecar only prints the lines so `kubectl logs ... -c
log-shipper` shows them; a real shipper would send them to a log store (chapter 18).

## Start and stop order

> **Key idea:** sidecars start **before** the app and stop **after** it.

The docs describe the order in detail:

- `initContainers` run in the order listed. A regular init container must **finish** before the next
  starts; a sidecar must have **started** (its process running, or its startup probe passed) before the
  next starts.
- The app containers start after all of them.
- On termination, the kubelet "postpones terminating sidecar containers until the main application
  container has fully stopped", then stops the sidecars in reverse order.

So in the example above, the API Pod would run `wait-for-db`, then start `log-shipper`, then start the
API, and when the Pod stops, the shipper keeps running until the API has written its last lines. This
is the "special ordering" lesson 9.3 mentioned: regular containers in a Pod stop in no particular order.

Sidecars can have probes. The docs say a sidecar's readiness probe counts towards the Pod's readiness.
And in a Job (lesson 12.1), a sidecar doesn't keep the Job from completing once the main container is
done.

> **You might think:** a sidecar is just a second entry under `containers`.
>
> **Actually:** a second regular container starts and stops in no guaranteed order relative to the app.
> Declaring it in `initContainers` with `restartPolicy: Always` is what gives it the sidecar ordering.

## When to use which

- **Init container**: one-off setup that must finish first: waiting for a dependency, preparing files
  in a shared volume, fetching something the app needs at start.
- **Sidecar**: a helper that runs as long as the app: log shipping, a proxy, a tool that keeps
  configuration files fresh.
- **A separate Pod**: anything that scales or updates on its own schedule. The website and the API are
  separate Pods, not one with a sidecar.

## Common mistakes

- **Putting a long-running helper in plain `initContainers`.** Without `restartPolicy: Always` it is
  expected to finish, and the app never starts.
- **An init container that can never succeed.** The Pod stays in `Init:` forever. Check with `kubectl
  logs <pod> -c wait-for-db`.
- **Using a sidecar for a separate app.** If it needs its own scaling, give it its own Deployment.
- **Forgetting the shared volume.** Containers in a Pod share the network, but files only through a
  volume.

## Recap

- Init containers run in order, each to completion, before the app containers start.
- A sidecar is an init container with `restartPolicy: Always`: it starts first and keeps running (stable
  since 1.33).
- Sidecars stop after the app, in reverse order; regular containers stop in no particular order.
- Containers in a Pod share files through a volume such as `emptyDir`.
- `kubectl logs <pod> -c <container>` reads one container's output.

**You now know how helpers join the café's Pods.** Next, lesson 11.3 finally gives the database storage
that survives its Pod.
