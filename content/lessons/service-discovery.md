---
slug: service-discovery
title: "Service discovery"
topic: service-networking
kind: concept
summary: "How the café's website finds the API by name: cluster DNS names inside and across namespaces, the older environment variables, and how kube-proxy reaches a Pod."
goal: "Use a Service's short and full DNS names, explain the DNS search list, describe how kube-proxy forwards to a Pod, and what that means for balancing."
requires: [services]
tags: [dns, coredns, kube-proxy, service-discovery]
related: [services, service-types, service-no-endpoints]
---
## Why you need it

> **Key idea:** apps should find each other by **name**, never by IP address.

In lesson 7.1, a throwaway Pod reached the API with `http://cafe-api/menu`. No IP address, just the
Service's name. The café's website will do the same: its nginx configuration from lesson 3.3 says
`proxy_pass http://cafe-api/`.

How does `cafe-api` become an address, and how does a request to that address end up in one of
three Pods? Knowing the two halves, **DNS** and **kube-proxy**, explains why names sometimes don't
resolve, why one namespace can't see another's short names, and why traffic is spread the way it is.

## Cluster DNS

> **Key idea:** every Service gets a **DNS name** automatically.

Lesson 2.2 mentioned the cluster DNS add-on; on kind it is CoreDNS, in `kube-system`. The docs explain
that a cluster-aware DNS server like CoreDNS "watches the Kubernetes API for new Services and creates
a set of DNS records for each one". The kubelet then sets up every Pod to use that DNS server.

A Service's full name has this shape:

```text
<service>.<namespace>.svc.cluster.local
```

So the café's API is `cafe-api.cafe.svc.cluster.local`, and that name resolves to its cluster IP. The
`cluster.local` part is the cluster's domain; it's the usual default, and the one kind uses.

## Short names

> **Key idea:** short names work **within** a namespace; add the namespace to reach across.

Nobody types the full name. Each Pod's DNS settings include a **search list**, which the docs show as:

```text
search <namespace>.svc.cluster.local svc.cluster.local cluster.local
```

When a Pod in `cafe` looks up `cafe-api`, the search list tries `cafe-api.cafe.svc.cluster.local`
first, and finds it. The consequences, as the docs spell out with their own example:

- From a Pod in **the same namespace**, `cafe-api` works.
- From a Pod in **another namespace**, `cafe-api` finds nothing (it is looked up in that Pod's own
  namespace). Use `cafe-api.cafe` or the full name.

That is useful: the café's test copy in `cafe-test` can use the same configuration file, and its
`cafe-api` resolves to the test API, not production.

> **You might think:** a Service name works from anywhere in the cluster.
>
> **Actually:** a short name is looked up in the asking Pod's own namespace. Across namespaces you
> need at least `name.namespace`.

## Environment variables

> **Key idea:** the older way puts Service addresses into **environment variables**.

Before DNS was everywhere, Pods found Services through environment variables, and Kubernetes still
sets them. The docs: for each active Service, the kubelet adds `{SVCNAME}_SERVICE_HOST` and
`{SVCNAME}_SERVICE_PORT`, with the name in capitals and dashes turned into underscores. A Pod in
`cafe` would see `CAFE_API_SERVICE_HOST` and `CAFE_API_SERVICE_PORT`.

The catch, in the docs' words: the Service must exist **before** the client Pods are created, or their
variables aren't filled in. DNS has no such ordering problem, so prefer names.

## From cluster IP to Pod

> **Key idea:** **kube-proxy** on every node turns the Service's address into a Pod's address.

The cluster IP doesn't belong to any machine. The docs explain how it still works: kube-proxy on each
node watches Services and EndpointSlices, and configures the node to capture traffic for a cluster IP
and port and redirect it to one of the Service's endpoints. Here is one request from the website:

```sequence
@steps
actor web: Website Pod | cafe-web @primary
actor dns: Cluster DNS | CoreDNS @neutral
actor node: Node rules | set up by kube-proxy @amber
web -> dns: what is cafe-api?
= nginx asks the cluster DNS; the search list expands the name to cafe-api.cafe.svc.cluster.local.
dns --> web: 10.101.190.148
= The answer is the Service's cluster IP, not a Pod's address.
web -> node: connect to 10.101.190.148:80
= The connection leaves the website Pod and is caught by rules on its own node.
note node: pick an endpoint, forward to 10.244.2.6:3000
= The rules choose one of the API's Pods from the EndpointSlice and rewrite the destination to that Pod's address and targetPort.
```

On Linux nodes kube-proxy has a few **modes**. The docs say Kubernetes 1.37 uses `iptables` by
default (kind does too), that a future version will switch the default to `nftables`, and that the
`ipvs` mode is deprecated since 1.35. In `iptables` mode, the rules select a backend Pod at random.

## Balancing

> **Key idea:** a Service picks a Pod per **connection**, not per request.

The docs describe the choice happening when a client connects: a backend is chosen, and the
connection's packets go to it. Everything sent over that connection reaches the same Pod. If a client
keeps one connection open and sends many requests over it, they all land on one Pod; another client's
connection may land elsewhere. Spreading individual HTTP requests is the job of tools that understand
HTTP, such as a Gateway (chapter 13).

## Common mistakes

- **Using a short name across namespaces.** Use `cafe-api.cafe` from outside `cafe`.
- **Hard-coding a Pod or Service IP.** Pod IPs change; Service IPs survive only as long as the Service.
  Names are stable.
- **Relying on environment variables for Services created later.** They're only set when the Pod
  starts.
- **Expecting perfect request-by-request balancing.** It is per connection.

## Recap

- Cluster DNS (CoreDNS on kind) gives every Service the name `<service>.<namespace>.svc.cluster.local`.
- The search list makes `cafe-api` work inside `cafe`; other namespaces need `cafe-api.cafe`.
- Environment variables `CAFE_API_SERVICE_HOST`/`_PORT` exist, but only for Services created first.
- kube-proxy on each node forwards a cluster IP to one of the Service's Pods (`iptables` mode by
  default, picking at random).
- The choice is made per connection, not per request.

**You now know how a name becomes a Pod.** Next, lesson 7.3 looks at Service types that let traffic in
from outside the cluster.
