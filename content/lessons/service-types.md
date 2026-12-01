---
slug: service-types
title: "Service types"
topic: service-networking
kind: concept
summary: "ClusterIP, NodePort, LoadBalancer and ExternalName: who can reach each, what a headless Service is, and LoadBalancers on kind with cloud-provider-kind."
goal: "Choose between ClusterIP, NodePort, LoadBalancer and ExternalName, explain a headless Service, and get a LoadBalancer address on a kind cluster."
requires: [services, service-discovery]
api: ["type: NodePort", "type: LoadBalancer", "clusterIP: None"]
tags: [services, nodeport, loadbalancer, externalname, headless]
related: [services, ingress, gateway-api]
---
## Why you need it

> **Key idea:** a Service's **type** decides who can reach it.

The café's API Service is a ClusterIP: only Pods inside the cluster can reach it, which is exactly
right for an API that only the website calls. But customers need to reach the website from the
internet, and sometimes the café's Pods need to reach something outside the cluster, such as a
payment provider.

Kubernetes covers these with four Service **types**, plus one special variant. Each builds on the one
before, so they are easiest to learn in order.

## The four types

> **Key idea:** each type **adds** a way in on top of the previous one.

Here is what a Kubernetes 1.37 API server listed for one Service of each kind in the `cafe` namespace:

```text
NAME               TYPE           CLUSTER-IP       EXTERNAL-IP                PORT(S)        AGE
cafe-api           ClusterIP      10.101.190.148   <none>                     80/TCP         119s
web-nodeport       NodePort       10.103.45.254    <none>                     80:30256/TCP   1s
web-loadbalancer   LoadBalancer   10.99.171.102    <pending>                  80:31612/TCP   0s
payments           ExternalName   <none>           api.payments.example.com   <none>         0s
```

**ClusterIP** (the default): a virtual address inside the cluster (lessons 7.1 and 7.2). Use it for
everything that only other Pods call: the café's API, later its database.

**NodePort**: a ClusterIP plus a port opened on **every node**. The docs say Kubernetes picks the port
from a range, by default 30000-32767, and "each node proxies that port ... into your Service". Above,
`80:30256/TCP` means Service port 80, node port 30256. Anyone who can reach a node can connect to
`<node address>:30256`. You may set `nodePort` yourself, inside the range.

**LoadBalancer**: a NodePort plus an **external load balancer** in front, provided by the cloud. On a
cloud cluster the cloud controller manager (lesson 2.1) creates a real load balancer and writes its
address into `EXTERNAL-IP`. Where nothing provides one, the address stays `<pending>`, as above:
that's what you get on a plain kind cluster.

**ExternalName**: no selector, no Pods, no cluster IP. The docs describe it as mapping a Service "to
a DNS name": cluster DNS answers `payments.cafe` with `api.payments.example.com`. Code inside the café
can then use a cluster name for an outside system, and you can swap the target later without changing
the code.

> **You might think:** NodePort is how you put a website on the internet.
>
> **Actually:** it opens a high port on every node, which is fine for tests and for building your
> own load balancer. For real web traffic, use a LoadBalancer or, better, a Gateway (chapter 13).

## Headless Services

> **Key idea:** `clusterIP: None` means **no virtual address**: DNS returns the Pods themselves.

Sometimes clients need to talk to one particular Pod, not to "any of them". A **headless** Service
sets `clusterIP: None`. The docs explain the result: no cluster IP is allocated, kube-proxy doesn't
handle it, and DNS reports the individual Pods' addresses instead. The `db` line in the listing above
shows `None` in the `CLUSTER-IP` column.

The café needs this once its database gets stable names, in lesson 11.4 on StatefulSets.

## LoadBalancer on kind

> **Key idea:** **cloud-provider-kind** plays the cloud's part on your computer.

kind has no cloud, so the Kubernetes project offers **cloud-provider-kind**: a program you run on your
own computer while the cluster runs. Its README says it watches your kind clusters and, for each
`LoadBalancer` Service, creates a load-balancer container that exposes it.

- **Install it** as its README describes: a Go install, Homebrew on macOS, or the release binaries.
- **Run it in its own terminal and leave it running.** Its README notes that it needs extra rights:
  on macOS and WSL2 run it with `sudo`, and on Windows run it from a terminal opened with **Run as
  administrator**.
- **Create the Service.** `EXTERNAL-IP` changes from `<pending>` to an address.

On Linux you can use that external address directly. On Windows and macOS, Docker runs inside a VM, so
the README explains that the address isn't reachable from your computer. Instead, cloud-provider-kind
maps it to a port on `localhost`: run `docker ps`, find the container whose name starts with `kindccm-`,
and use the host port shown for it, as in `curl localhost:<port>`.

One more detail from the README: control-plane nodes carry a label that makes load balancers skip
them. That's fine for the café, whose Pods run on the two workers.

## Choosing a type

> **Key idea:** default to **ClusterIP**; open things up only where you must.

- Only Pods call it (API, database, cache): **ClusterIP**.
- Pods must reach one specific Pod by name (databases in a StatefulSet): **headless**.
- You're testing, or have your own load balancer in front of the nodes: **NodePort**.
- Something outside must reach it on a cloud, and it isn't plain HTTP: **LoadBalancer**.
- It's a website or HTTP API for the outside world: a ClusterIP Service behind a **Gateway**
  (chapter 13), so many apps share one entry point.
- It lives outside the cluster: **ExternalName**.

For quick tests from your own computer, `kubectl port-forward` (lesson 7.1) needs none of these.

## Common mistakes

- **Making every Service a LoadBalancer.** On a cloud each one is a separate load balancer, and a
  separate bill. Most Services should be ClusterIP.
- **Waiting for `<pending>` on kind.** Nothing will fill it until cloud-provider-kind runs.
- **Picking a nodePort outside 30000-32767.** Creating it fails with `provided port is not in the
  valid range`, unless the cluster's range was changed. A server dry run doesn't catch this.
- **Using the LoadBalancer IP on Windows or macOS.** Use the `localhost` port of the `kindccm-`
  container instead.

## Recap

- ClusterIP (default): reachable only inside the cluster.
- NodePort: adds a port (30000-32767) on every node.
- LoadBalancer: adds an external load balancer; `<pending>` until something provides one.
- ExternalName: a DNS alias for something outside the cluster.
- Headless (`clusterIP: None`): no virtual IP; DNS returns the Pods.
- On kind, cloud-provider-kind provides LoadBalancers; on Windows run it as administrator and use the
  mapped `localhost` port.

**You now know which Service type to choose.** Next, lesson 7.4 takes a Service that exists but leads
nowhere, and finds out why.
