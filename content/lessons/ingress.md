---
slug: ingress
title: "Ingress"
topic: traffic-from-outside
kind: concept
summary: "The original way to route web traffic into a cluster: Ingress rules, the controller that runs them, host and path routing, TLS, and why Ingress is frozen."
goal: "Read and write an Ingress with a host, paths and TLS, explain why it needs a controller, and say what the Ingress NGINX retirement means today."
requires: [service-types, secrets]
api: ["kind: Ingress", "ingressClassName", "pathType"]
tags: [ingress, routing, tls, http]
related: [gateway-api, http-routing, service-types]
---
## Why you need it

> **Key idea:** one front door for **many** web apps, chosen by host name and path.

Customers should reach the café at an address like `https://cafe.example.com`, not through
`kubectl port-forward`. Lesson 7.3 offered a LoadBalancer Service, but that gives one address per Service,
and on a cloud one load balancer per Service, each with its own bill. It also knows nothing about HTTP:
it can't send `/` to one app and `/admin` to another, or handle HTTPS certificates.

The first Kubernetes answer to this was **Ingress**. It is still everywhere, in tutorials, in Helm charts
and in running clusters, so you need to read it. But the Kubernetes project now recommends its successor,
Gateway API (lesson 13.2), and this lesson explains why.

## Ingress

> **Key idea:** an Ingress holds **rules**; a controller makes them happen.

> **Ingress:** an object with rules for routing HTTP and HTTPS traffic from outside the cluster to
> Services, by host name and path.

The café's website as an Ingress:

```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: cafe
  namespace: cafe
spec:
  ingressClassName: cloud-provider-kind
  tls:
    - hosts:
        - cafe.localhost
      secretName: cafe-tls
  rules:
    - host: cafe.localhost
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: cafe-web
                port:
                  number: 80
```

- **`rules`**: for the host `cafe.localhost`, every path starting with `/` goes to the `cafe-web` Service on
  port 80. More paths and more hosts can follow, each with its own backend.
- **`pathType`** is required. The docs list `Exact`, `Prefix` (matched element by element along `/`, so
  `/foo` matches `/foo/bar` but not `/foobar`) and `ImplementationSpecific`. Leaving it out, a Kubernetes
  1.37 API server answered `pathType must be specified`.
- **`tls`**: serve HTTPS for these hosts with the certificate in a Secret of type `kubernetes.io/tls`
  (lesson 13.3 creates one).
- **`ingressClassName`** chooses which controller handles this Ingress.

## Controllers

> **Key idea:** without a controller, an Ingress **does nothing**.

The docs are blunt: "Only creating an Ingress resource has no effect." Kubernetes stores the rules, but
none of its own components act on them. An **Ingress controller**, installed separately, watches Ingress
objects and configures a real proxy to follow them. Many exist: some from cloud providers, some
self-hosted.

On kind, cloud-provider-kind (lesson 7.3) is one: kind's docs say it natively supports Ingress since its
version 0.9.0, with the class name `cloud-provider-kind`. Applied to a 1.37 API server, the Ingress above
is listed with `CLASS cloud-provider-kind`, `HOSTS cafe.localhost` and `PORTS 80, 443`; the `ADDRESS` stays
empty until a controller fills it in.

## Ingress NGINX and a frozen API

> **Key idea:** the most popular controller is **retired**, and the API gets **no new features**.

For years, the default choice was **Ingress NGINX**, a controller maintained by the Kubernetes project
itself. In November 2025 the project announced its retirement. From the announcement: best-effort
maintenance continued until March 2026, and "afterward, there will be no further releases, no bugfixes,
and no updates to resolve any security vulnerabilities". Existing installations keep working, but they
no longer get security fixes, and the announcement recommends migrating "immediately", to Gateway API or
to another Ingress controller.

Separately, the Ingress **API** itself is frozen. The docs: it is generally available and "the Kubernetes
project has no plans to remove Ingress", but it "is no longer being developed, and will have no further
changes or updates made to it". The page opens with the recommendation to use Gateway instead.

What that means in practice:

- **Reading existing Ingresses** stays a necessary skill: they're in countless clusters and charts.
- **Ingress NGINX** in a cluster you run is a migration task, not a choice for new work.
- **New routing** for the café uses Gateway API.

> **You might think:** Ingress is deprecated and will be removed soon.
>
> **Actually:** the API is frozen but stable, and stays. What was retired is one controller, Ingress
> NGINX. The project's recommendation for new work is Gateway API.

## Limits of Ingress

> **Key idea:** anything beyond host and path ended up in **annotations**.

The Ingress spec covers hosts, paths, a default backend and TLS. Everything else (redirects, header
changes, traffic splitting for canaries, timeouts) was added by each controller through its own
annotations, which don't carry over to another controller. The docs' page on Gateway calls this out:
Gateway API supports things like header matching and traffic weighting "that were only possible in
Ingress by using custom annotations". Lesson 13.2 picks that up.

## Common mistakes

- **No controller.** The Ingress is accepted and ignored. Check `kubectl get ingressclass`.
- **A missing `pathType`.** It is required and refused when absent.
- **Expecting `Prefix` to match strings.** `/api` matches `/api/menu` but not `/apimenu`.
- **Starting new work on Ingress NGINX.** It no longer receives security fixes.

## Recap

- An Ingress routes outside HTTP(S) traffic to Services by host and path, with optional TLS.
- It needs an Ingress controller; the object alone does nothing. `ingressClassName` picks one.
- `pathType` (`Exact`, `Prefix`, `ImplementationSpecific`) is required.
- Ingress NGINX is retired (maintenance ended March 2026); the Ingress API is frozen but stays.
- The Kubernetes project recommends Gateway API for new work.

**You now know how to read Ingress and where it stands.** Next, lesson 13.2 introduces Gateway API, its
successor.
