---
slug: gateway-api
title: "Gateway API"
topic: traffic-from-outside
kind: concept
summary: "The successor to Ingress: GatewayClass, Gateway and HTTPRoute, the roles that own each one, how routes attach to gateways, and how it's installed and versioned."
goal: "Name the Gateway API kinds and who owns each, explain how an HTTPRoute attaches to a Gateway, and say what Gateway API adds over Ingress."
requires: [ingress]
api: ["kind: Gateway", "kind: HTTPRoute", "parentRefs"]
tags: [gateway-api, routing, httproute, networking]
related: [ingress, http-routing, service-types]
---
## Why you need it

> **Key idea:** split the front door into parts that **different people** own.

In a real company, the café's website and the cluster belong to different people. The platform team
decides which load balancers exist, which ports are open and which certificates are used. The café's
developers decide which paths go to which of their Services, and when to send 10% of visitors to a new
version.

Ingress (lesson 13.1) puts all of that into one object, and everything beyond hosts and paths into
controller-specific annotations. **Gateway API** splits it into separate objects, one per role, with
the common features built in. The Kubernetes docs recommend it over Ingress for new work.

## An add-on API

> **Key idea:** Gateway API is **installed** into a cluster, as custom resources.

The docs describe Gateway API as an add-on: its kinds are custom resources (new object types added to a
cluster, chapter 19), defined by the Gateway API project and "supported by many implementations". A
cluster gets them in one of two ways: someone installs the project's resource definitions, or the
implementation does it. cloud-provider-kind is the second kind: its source code embeds the Gateway API
definitions and installs them, and creates a GatewayClass called `cloud-provider-kind`.

The project releases its own versions, separate from Kubernetes: v1.7.0 came out in October 2026. Each
release has two **channels**: Standard, with the stable kinds, and Experimental, with kinds and fields
still being tried out.

## The kinds

> **Key idea:** **GatewayClass** → **Gateway** → **HTTPRoute** → Service.

The docs list the stable kinds and what each defines:

| Kind | Defines | Usually owned by |
|---|---|---|
| GatewayClass | a type of gateway, run by one controller | the infrastructure provider |
| Gateway | one entry point: addresses, ports, protocols, certificates | the cluster operator |
| HTTPRoute | rules from a Gateway to Services, for HTTP | the app developer |

A fourth stable kind, **GRPCRoute**, does the same for gRPC traffic. The roles come from the docs too:
infrastructure provider, cluster operator, application developer. On a small team like the café's, one
person may hold all three, but the objects stay separate.

A Gateway, in short:

```yaml
# k8s/gateway.yaml (part)
spec:
  gatewayClassName: cloud-provider-kind
  listeners:
    - name: http
      protocol: HTTP
      port: 80
      hostname: cafe.localhost
```

Each **listener** is a port, a protocol and optionally a host name. Lesson 13.3 adds an HTTPS listener.

## How routes attach

> **Key idea:** a route **asks** to join a Gateway; the Gateway **decides** whom to accept.

An HTTPRoute names the Gateway it wants to use in `parentRefs`. The docs describe the other side: a
Gateway "can filter the routes that may be attached to its `listeners`", which they call a
bidirectional trust model. By default a listener accepts routes from its own namespace; `allowedRoutes`
can open it to other namespaces, for example the kitchen team's.

```yaml
# k8s/web-route.yaml (part)
spec:
  parentRefs:
    - name: cafe-gateway
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /
      backendRefs:
        - name: cafe-web
          port: 80
```

Two details the API server checks for you, with the Gateway API v1.7.0 definitions installed on a
Kubernetes 1.37 API server:

- The path type is `PathPrefix`, not Ingress's `Prefix`: `Unsupported value: "Prefix": supported values:
  "Exact", "PathPrefix", "RegularExpression"`.
- A backend that is a Service needs a port: `Must have port for Service reference`.

## What it adds over Ingress

> **Key idea:** features that were **annotations** are now **fields**.

The docs list the design goals: role-oriented, portable, expressive and extensible. In practice, things
that needed controller-specific Ingress annotations are part of the API itself, for example:

- matching on headers and query parameters, not only host and path;
- **weighted backends**: send 90% to one Service and 10% to another, for a canary (lesson 13.3);
- filters that redirect, or add and remove headers;
- separate route kinds for other protocols, such as GRPCRoute.

An implementation may support only part of the API, and says which parts. cloud-provider-kind, for
example, implements Gateway and HTTPRoute and passes the community conformance tests, but its source
shows it doesn't handle every optional filter.

> **You might think:** Gateway API is just Ingress with a new name.
>
> **Actually:** it splits ownership into separate objects and turns most annotation tricks into
> portable fields. A route written for one implementation works on another that supports the same
> features.

## Common mistakes

- **No GatewayClass.** A Gateway names a class that must exist; check `kubectl get gatewayclass`.
- **`Prefix` instead of `PathPrefix`.** Ingress and Gateway API spell path types differently.
- **A route in another namespace than its Gateway.** It isn't accepted unless the listener allows it.
- **Assuming every filter works everywhere.** Check what your implementation supports.

## Recap

- Gateway API is an add-on of custom resources; implementations install it or need it installed.
- GatewayClass (provider) → Gateway (operator: listeners, ports, certificates) → HTTPRoute (developer).
- Routes attach with `parentRefs`; Gateways control which routes they accept.
- It builds in header matching, weighted backends, redirects and more protocols.
- On kind, cloud-provider-kind provides the `cloud-provider-kind` GatewayClass.

**You now know how Gateway API is built.** Next, lesson 13.3 puts the café behind a Gateway, with HTTPS
and a canary.
