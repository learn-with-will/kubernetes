---
id: lesson-08
slug: services-and-networking
title: "Services: Stable Networking for Pods"
level: beginner
order: 8
duration: 20
tags:
  - services
  - networking
  - clusterip
  - dns
  - load-balancing
summary: "How Pods find and reach each other despite changing IPs — the Service: a stable virtual IP and DNS name in front of a set of Pods selected by labels, load-balancing traffic across them; the Service types (ClusterIP, NodePort, LoadBalancer) and how in-cluster DNS turns a Service name into an address."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain why Pods' changing IPs make a **Service** necessary.
- Describe how a Service uses a **label selector** to find its Pods and **load-balances** across them.
- Read a **Service manifest**, including `selector`, `port`, and `targetPort`.
- Choose between the Service types: **ClusterIP**, **NodePort**, and **LoadBalancer**.
- Reach a Service by its **DNS name** inside the cluster.

# Why It Matters

In Lesson 4 you learned Pods are ephemeral and get new IPs when replaced. So how does your frontend
reliably reach your backend if the backend's Pods keep changing address? The answer is the
**Service** — the object that gives a group of Pods one stable identity. Services are how the pieces
of an application talk to each other and how the outside world reaches your app, so they are essential
to almost everything you deploy.

# Concept Explanation

### The problem Services solve

Each Pod has its own IP, but that IP is **ephemeral**: replace the Pod and the IP changes. Hard-coding
a Pod IP is therefore a bug. A **Service** provides a **stable virtual IP** (called the *cluster IP*)
and a **stable DNS name** that stay constant even as the Pods behind it come and go. Clients talk to
the Service; the Service forwards to a healthy Pod.

### How a Service finds its Pods: labels

A Service does not list Pod IPs. Instead it has a **label selector**, and it dynamically targets
**every Pod whose labels match**. Kubernetes keeps the set of matching Pod IPs up to date (as an
**EndpointSlice**), so when Pods are added, removed, or replaced, the Service automatically follows.
Traffic to the Service is **load-balanced** across the current healthy Pods (kube-proxy, from
Lesson 3, sets up the rules).

```text
         ┌─────────────── Service "web" (stable IP + DNS) ───────────────┐
   client  ──▶  10.96.0.10  ──load-balances──▶  Pod(app=web)  Pod(app=web)  Pod(app=web)
                                                    │ changing IPs, tracked by label │
                                                    └────────────────────────────────┘
```

### A Service manifest

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web            # target Pods labelled app=web (matches the Deployment's Pods)
  ports:
    - port: 80          # the port the Service listens on
      targetPort: 80    # the port on the Pod/container to forward to
  type: ClusterIP       # default: reachable only inside the cluster
```

- **`selector`** — the labels of the Pods to send traffic to.
- **`port`** — the port the *Service* exposes.
- **`targetPort`** — the port on the *Pod* to forward to (they are often the same, but need not be).
- **`type`** — how the Service is exposed (below).

### Service types

- **ClusterIP** (default) — a virtual IP reachable **only inside the cluster**. Use it for
  Pod-to-Pod / service-to-service traffic (e.g. frontend → backend).
- **NodePort** — opens the **same port on every node**; external traffic to `NodeIP:NodePort` reaches
  the Service. Simple but low-level; good for demos and on-prem basics.
- **LoadBalancer** — asks the cloud provider for an **external load balancer** with a public IP that
  forwards to the Service. The usual way to expose a service to the internet on a cloud.

For HTTP routing to *many* services behind one address, you use an **Ingress** — a separate object,
not a Service type — covered in Lesson 14.

### Service discovery with DNS

The cluster's DNS add-on (CoreDNS) gives every Service a name. From any Pod, you can reach a Service
by:

```text
web                                  # same namespace: just the Service name
web.shop                             # <service>.<namespace>
web.shop.svc.cluster.local           # the fully qualified name
```

So a frontend can call `http://web/` (same namespace) or `http://web.shop/` (another namespace)
without ever knowing a Pod IP. This is **service discovery**: names, not addresses.

# Key Terminology

- **Service** — an object giving a stable IP/DNS name to a set of Pods and load-balancing across them.
- **ClusterIP** — the Service's stable virtual IP (and the default Service type: in-cluster only).
- **Selector** — the labels the Service uses to find its target Pods.
- **EndpointSlice** — the auto-maintained list of Pod IPs currently backing a Service.
- **targetPort / port** — the Pod's port vs. the port the Service exposes.
- **NodePort / LoadBalancer** — Service types that expose it outside the cluster.
- **Service discovery (DNS)** — finding a Service by name rather than by IP.

# Options and Trade-offs

| Decision | Option | When to use | Notes |
| -------- | ------ | ----------- | ----- |
| In-cluster traffic | **ClusterIP** | Frontend → backend, service → database | Default; not reachable from outside. |
| Simple external access | **NodePort** | Demos, on-prem, testing | Exposes a high port on every node; low-level. |
| Cloud external access | **LoadBalancer** | Public internet on a cloud | Provisions a cloud load balancer (and its cost). |
| Many HTTP routes, one entry | **Ingress** (Lesson 14) | Host/path routing to several services | An Ingress + controller in front of ClusterIP Services. |

# Worked Example

Put a Service in front of the `web` Deployment from Lesson 7 and reach it by name:

```text
# The Deployment's Pods are labelled app=web (three of them, with changing IPs).
kubectl apply -f web-svc.yaml       →  Service "web" gets ClusterIP 10.96.0.10
kubectl get endpointslices -l kubernetes.io/service-name=web
                                    →  lists the 3 current Pod IPs backing the Service

# From another Pod in the same namespace:
curl http://web/                    →  DNS resolves "web" → 10.96.0.10 → a healthy Pod

# Kill a Pod:
kubectl delete pod web-7d9f-a1      →  ReplicaSet makes a new Pod (new IP);
                                       the Service's endpoints update automatically;
                                       curl http://web/ still works — no client change
```

The client used a **name**, the Service tracked the Pods by **label**, and nothing broke when a Pod's
IP changed.

# Real World Analogy

A Service is a company's **main phone number with a switchboard**. You always dial the same number
(the stable Service IP/DNS), and the switchboard connects you to whichever employee is free (a healthy
Pod). Employees join, leave, and change desks (Pods are replaced, IPs change), but callers never need
to know any individual's direct line — the main number always works, and calls are spread across
available staff. Dialing an employee's personal extension directly (a Pod IP) breaks the day they move
desks; dialing the main number (the Service) does not.

# Examples

## Example 1 — Basic: a ClusterIP for backend traffic

A backend Deployment gets a ClusterIP Service named `api`. The frontend calls `http://api/` and always
reaches a healthy backend Pod, load-balanced, regardless of which Pods exist.

**Why this works:** the Service's stable name and IP decouple the caller from the ever-changing set of
backend Pod IPs.

## Example 2 — Real-world: exposing a web app on a cloud

To put a site on the internet, a team sets the Service `type: LoadBalancer`. The cloud provisions an
external load balancer with a public IP that forwards to the Service, which load-balances to the app's
Pods.

**Why this works:** LoadBalancer bridges the cluster to a cloud's external networking, giving a public
entry point that still tracks Pods by label.

## Example 3 — Pitfall: a selector that matches nothing

A Service is created with `selector: {app: web}`, but the Pods are labelled `app: webapp`. The
Service has **no endpoints**, so connections hang or are refused, even though the Pods are healthy.

**Why this bites:** a Service targets Pods purely by matching labels. One typo and it points at an
empty set — check `kubectl get endpointslices` (or `kubectl describe service`) when traffic fails.

# Common Mistakes

- **Hard-coding a Pod IP** instead of using a Service name — the IP changes when the Pod is replaced.
- **A selector that does not match the Pods' labels** — the Service ends up with no endpoints.
- **Confusing `port` and `targetPort`** — `port` is the Service's port; `targetPort` is the Pod's.
- **Using NodePort/LoadBalancer when ClusterIP is enough** — internal traffic does not need external
  exposure.

# Best Practices

- Always reach other Pods **through a Service name**, never a Pod IP.
- Keep the Service **selector** in sync with the Deployment's Pod **labels**.
- Default to **ClusterIP**; expose externally (NodePort/LoadBalancer/Ingress) only when needed.
- When traffic fails, check the Service's **endpoints** first — empty endpoints usually mean a selector
  mismatch or unhealthy Pods.

# Summary

- Pods have **ephemeral IPs**; a **Service** provides a **stable virtual IP and DNS name** in front of
  them.
- A Service finds its Pods by **label selector** and **load-balances** across the current healthy set,
  tracked automatically as **EndpointSlices**.
- A manifest sets the **selector**, **port** (Service) and **targetPort** (Pod), and a **type**.
- **ClusterIP** (default) is in-cluster; **NodePort** and **LoadBalancer** expose it externally;
  **Ingress** (Lesson 14) does HTTP routing.
- Use **DNS names** (`web`, `web.namespace`) for **service discovery** — names, not addresses.

# Flash Cards

Q: Why do you need a Service instead of talking to a Pod directly?
A: Pod IPs are ephemeral and change when Pods are replaced. A Service gives a stable virtual IP and DNS name in front of a changing set of Pods.

Q: How does a Service know which Pods to send traffic to?
A: Through a label selector — it targets every Pod whose labels match, and Kubernetes keeps that set of Pod IPs (EndpointSlices) up to date automatically.

Q: What is the difference between a Service's port and targetPort?
A: port is the port the Service itself exposes; targetPort is the port on the Pod/container that traffic is forwarded to. They are often equal but need not be.

Q: What are the three common Service types and when do you use each?
A: ClusterIP (default, in-cluster only), NodePort (opens a port on every node for external access), and LoadBalancer (provisions a cloud external load balancer).

Q: How do you reach a Service named "web" in namespace "shop" from another Pod?
A: By DNS name: `web` from the same namespace, or `web.shop` (or the full `web.shop.svc.cluster.local`) from anywhere. That is service discovery.

Q: A Service has no endpoints and connections hang. What is the most likely cause?
A: The Service's selector does not match the Pods' labels (or the Pods are unhealthy), so it targets an empty set. Check kubectl get endpointslices / describe service.

# Exercises

### Easy
Write a ClusterIP Service manifest that targets Pods labelled `app: web` on port 80. Identify which
field is the selector and which two fields are `port` and `targetPort`.

### Medium
Deploy the Service in front of a running Deployment, then delete one of the Deployment's Pods. Explain
what happens to the Service's endpoints and why a client using the Service name is unaffected.

### Challenging
You have a frontend Deployment and a backend Deployment. Describe exactly how the frontend should
reach the backend (which Service type, what DNS name, which ports) and one thing that would silently
break the connection (and how you would detect it).

# Further Reading

- Kubernetes — *Service*: <https://kubernetes.io/docs/concepts/services-networking/service/>
- Kubernetes — *Connecting Applications with Services*: <https://kubernetes.io/docs/tutorials/services/connect-applications-service/>
- Kubernetes — *DNS for Services and Pods*: <https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/>
- Kubernetes — *EndpointSlices*: <https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/>
