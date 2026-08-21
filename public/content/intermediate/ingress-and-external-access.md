---
id: lesson-14
slug: ingress-and-external-access
title: "Ingress and External Access"
level: intermediate
order: 14
duration: 20
tags:
  - ingress
  - ingress-controller
  - routing
  - tls
  - http
summary: "How to expose many HTTP services through one entry point — the Ingress object: host- and path-based routing to Services, TLS termination, and the critical fact that an Ingress does nothing without an Ingress controller running in the cluster to implement its rules."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain what an **Ingress** does and how it differs from a Service.
- Explain why an Ingress needs an **Ingress controller** to have any effect.
- Read an Ingress with **host** and **path** rules routing to Services.
- Configure **TLS termination** with a certificate Secret.
- Choose between **LoadBalancer Services** and an **Ingress** for external access.

# Why It Matters

Giving every service its own cloud load balancer is expensive and hard to manage, and it gives you no
central place to do HTTP routing, TLS, or host-based virtual hosting. An **Ingress** solves this: one
entry point that routes `example.com/api` to one Service and `example.com/` to another, terminates
HTTPS, and fronts many apps. It is how most real clusters expose web traffic — but it has one gotcha
that trips up nearly everyone, so it is worth understanding precisely.

# Concept Explanation

### What an Ingress is

An **Ingress** is an API object that manages **external HTTP and HTTPS access** to Services in the
cluster. It provides:

- **Host-based routing** — send `shop.example.com` to one Service, `blog.example.com` to another.
- **Path-based routing** — send `/api` to the API Service and `/` to the web Service.
- **TLS termination** — serve HTTPS and decrypt at the edge.
- **A single entry point** for many Services, so you need one external address, not one per app.

Ingress works at **layer 7 (HTTP/HTTPS)**. For non-HTTP traffic you still use a Service of type
NodePort or LoadBalancer (Lesson 8).

### The gotcha: an Ingress needs a controller

This is the fact to burn in: **an Ingress object is just a set of rules; it does nothing on its own.**
You must run an **Ingress controller** in the cluster — a program that watches Ingress objects and
actually implements them (routing, TLS, etc.). Common controllers include **ingress-nginx**,
**Traefik**, **HAProxy**, and cloud-provider controllers.

```text
   Internet ─▶ [ Ingress controller ]  ← reads Ingress objects (the rules)
                      │  routes by host/path
             ┌────────┼─────────┐
             ▼        ▼          ▼
        Service web  Service api  Service admin  → Pods
```

If you create an Ingress but no controller is running, **nothing happens** — no routing, no address.
The **IngressClass** (`spec.ingressClassName`) says *which* controller should handle a given Ingress.

### An Ingress manifest

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: shop
spec:
  ingressClassName: nginx           # which controller handles this Ingress
  tls:
    - hosts: ["shop.example.com"]
      secretName: shop-tls          # a kubernetes.io/tls Secret (cert + key)
  rules:
    - host: shop.example.com
      http:
        paths:
          - path: /api
            pathType: Prefix        # match /api and everything under it
            backend:
              service:
                name: api           # → the "api" Service
                port:
                  number: 80
          - path: /
            pathType: Prefix
            backend:
              service:
                name: web           # → the "web" Service
                port:
                  number: 80
```

- **`rules`** map a **host** + **path** to a backend **Service** and port.
- **`pathType`** is usually **`Prefix`** (matches the path and everything under it) or **`Exact`**.
- **`tls`** references a Secret holding the certificate and key; the controller terminates HTTPS.

Note the backends are ordinary **ClusterIP** Services — the Ingress sits *in front of* them, so they
do not each need external exposure.

### Ingress vs. LoadBalancer Services

- A **LoadBalancer Service** gives **one app** an external IP (and, on a cloud, provisions a load
  balancer per Service). Simple, but it multiplies as you add services and does no HTTP routing.
- An **Ingress** puts **one** entry point (typically behind a single LoadBalancer that the controller
  owns) in front of **many** Services, adding host/path routing and TLS.

For a handful of HTTP apps sharing a domain, an Ingress is usually the better fit. (As of writing, the
newer **Gateway API** is an evolving successor with a richer model; Ingress remains widely used.)

# Key Terminology

- **Ingress** — an object defining HTTP/HTTPS routing rules to Services.
- **Ingress controller** — the program that watches Ingress objects and implements them.
- **IngressClass** — which controller handles a given Ingress.
- **Host/path rule** — maps a hostname and URL path to a backend Service.
- **pathType** — how a path is matched (`Prefix` or `Exact`).
- **TLS termination** — decrypting HTTPS at the Ingress using a certificate Secret.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Expose many HTTP apps | One LoadBalancer per app | One Ingress in front of all | Ingress — one entry point, host/path routing, shared TLS, lower cost. |
| Non-HTTP traffic (e.g. a database port) | Ingress | LoadBalancer/NodePort Service | Ingress is HTTP(S) only; use a Service for raw TCP/UDP. |
| Which controller | Cloud provider's | Self-hosted (ingress-nginx, Traefik) | Cloud controller integrates with cloud LBs; self-hosted is portable and configurable. Set ingressClassName accordingly. |

# Worked Example

Route two Services behind one hostname and add HTTPS:

```text
Given: Service "web" (the site) and Service "api" (the backend), both ClusterIP.

1. Install an Ingress controller (e.g. ingress-nginx) → it gets ONE external address.
2. Create a kubernetes.io/tls Secret "shop-tls" with the cert + key.
3. Apply the Ingress above (ingressClassName: nginx).

Now:
   https://shop.example.com/api/orders  → controller terminates TLS → routes /api → Service "api"
   https://shop.example.com/            → routes /            → Service "web"

Without step 1 (no controller), the Ingress object exists but nothing routes — a common surprise.
```

One address, HTTPS, and path routing — all from a single Ingress plus a controller.

# Real World Analogy

An Ingress is the **directory and reception desk** of an office building. The **Ingress object** is the
**directory board** in the lobby — the rules that say "Sales is on floor 2, Support is down the /api
hallway." But a board on the wall routes no one by itself: you need the **receptionist** (the Ingress
**controller**) who reads the directory and actually walks visitors to the right office, checks their
HTTPS "credentials" at the door (TLS termination), and handles everyone through **one front entrance**
(one external address). Put up the directory board with no receptionist on duty, and visitors just
stand in the lobby — exactly what happens when you create an Ingress with no controller running.

# Examples

## Example 1 — Basic: path routing to two Services

An Ingress routes `/` to `web` and `/api` to `api`, both ClusterIP Services. Users hit one hostname; the
controller sends each path to the right backend.

**Why this works:** the Ingress centralises HTTP routing, so several Services share one entry point and
one address.

## Example 2 — Real-world: HTTPS for a public site

A team stores a certificate in a `kubernetes.io/tls` Secret and references it in the Ingress `tls`
block. The controller terminates HTTPS at the edge; backends stay plain ClusterIP Services.

**Why this works:** TLS termination at the Ingress means one place to manage certificates, and backends
need not each handle HTTPS.

## Example 3 — Pitfall: an Ingress with no controller

An engineer writes a perfect Ingress manifest, applies it, and nothing is reachable — no address, no
routing. There is no Ingress controller installed in the cluster.

**Why this bites:** an Ingress is only rules. Without a controller to implement them, it has no effect.
Install a controller (and set `ingressClassName`) first.

# Common Mistakes

- **Expecting an Ingress to work with no controller installed** — it is inert without one.
- **Omitting `ingressClassName`** when multiple controllers exist, so no controller claims the Ingress.
- **Using an Ingress for non-HTTP traffic** — it is HTTP/HTTPS only; use a Service for raw TCP/UDP.
- **Making backends LoadBalancer Services** when they only need to be ClusterIP behind the Ingress.

# Best Practices

- Install an **Ingress controller** and set **`ingressClassName`** on every Ingress.
- Keep backend Services **ClusterIP**; let the Ingress be the single external entry point.
- Centralise **TLS** at the Ingress with certificate Secrets (automate issuance where possible).
- Use **Prefix** path types deliberately and test host/path routing before relying on it.

# Summary

- An **Ingress** provides **host- and path-based HTTP/HTTPS routing** to Services and **TLS
  termination**, through **one** entry point.
- An Ingress is **just rules** — it needs an **Ingress controller** running to do anything;
  **IngressClass** selects which controller.
- Rules map **host + path → Service + port**; `pathType` is usually **Prefix**; `tls` uses a certificate
  Secret.
- Backends are ordinary **ClusterIP** Services sitting behind the Ingress.
- Prefer an **Ingress** over many **LoadBalancer** Services for HTTP apps; use a Service for non-HTTP
  traffic.

# Flash Cards

Q: What does an Ingress do?
A: It defines HTTP/HTTPS routing rules — host- and path-based — to Services, plus TLS termination, giving many services one external entry point.

Q: Why does an Ingress do nothing on its own?
A: An Ingress is just a set of rules. You must run an Ingress controller (ingress-nginx, Traefik, a cloud controller) that watches Ingress objects and actually implements the routing and TLS.

Q: What does IngressClass (ingressClassName) specify?
A: Which Ingress controller should handle a given Ingress — important when more than one controller runs in the cluster.

Q: How does an Ingress differ from a LoadBalancer Service?
A: A LoadBalancer Service exposes one app (one external IP, often one cloud LB per Service); an Ingress puts one entry point in front of many Services with host/path routing and shared TLS.

Q: What kind of traffic does an Ingress handle?
A: HTTP and HTTPS (layer 7). For non-HTTP (raw TCP/UDP) traffic you use a Service of type NodePort or LoadBalancer instead.

Q: You applied a correct Ingress but nothing is reachable. What is the most likely cause?
A: No Ingress controller is installed (or the ingressClassName does not match one). The rules exist but nothing implements them.

# Exercises

### Easy
Write an Ingress that routes `example.com/` to a Service `web:80` and `example.com/api` to a Service
`api:80`, with `ingressClassName: nginx`. Identify which field selects the controller.

### Medium
Add TLS to the Ingress above using a Secret named `example-tls`. Explain where HTTPS is terminated and
why the backend Services can remain plain ClusterIP.

### Challenging
A colleague applied an Ingress but the hostname is unreachable. List the checks you would run in order
(controller installed? ingressClassName set? Services and endpoints healthy? DNS pointed at the
controller's address?) and how each rules out a cause.

# Further Reading

- Kubernetes — *Ingress*: <https://kubernetes.io/docs/concepts/services-networking/ingress/>
- Kubernetes — *Ingress Controllers*: <https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/>
- Kubernetes — *TLS in Ingress*: <https://kubernetes.io/docs/concepts/services-networking/ingress/#tls>
- Kubernetes — *Gateway API*: <https://kubernetes.io/docs/concepts/services-networking/gateway/>
