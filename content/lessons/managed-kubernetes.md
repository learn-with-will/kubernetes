---
slug: managed-kubernetes
title: "Managed Kubernetes"
topic: cluster-operations
kind: concept
summary: "Clusters someone else runs: what a provider such as EKS, GKE or AKS takes over, what stays the café's job, node pools, and what drives the cost."
goal: "Describe the options for handing off cluster work, divide responsibilities between provider and team, explain node pools, and name the cost drivers."
requires: [control-plane, local-clusters, vertical-and-cluster-autoscaling]
api: ["managed control plane", "node pool", "Certified Kubernetes"]
tags: [managed-kubernetes, cloud, operations, cost]
related: [versions-and-upgrades, vertical-and-cluster-autoscaling, secrets]
---
## Why you need it

> **Key idea:** running Kubernetes itself is a **job**, and you can hand most of it off.

Your kind cluster was free and disposable. The café's production cluster can't be: etcd needs backups (lesson
2.1), the control plane must survive a machine failing, nodes need security patches (lesson 15.3), and
Kubernetes itself needs upgrading three times a year (lesson 20.2).

Most teams don't build that themselves. They use a **managed** Kubernetes service from a cloud provider, such
as Amazon EKS, Google GKE or Azure AKS. This lesson explains what such a service takes over, what it doesn't,
and what you pay for. Every provider differs in details, so their own documentation decides the specifics.

## The options

> **Key idea:** you can hand off the **control plane**, the **nodes**, or the **whole cluster**.

The docs suggest that before building a production environment yourself, you "consider handing off some or
all of this job" to providers, and list the options:

- **Managed control plane**: the provider manages "the scale and availability of the cluster's control
  plane, as well as handle patches and upgrades".
- **Managed worker nodes**: you configure **pools** of nodes, and the provider "makes sure those nodes are
  available and ready to implement upgrades when needed".
- **Serverless**: run workloads "without managing a cluster at all", charged for things like the CPU and memory
  you request.
- **Integration** with the provider's other services: storage, container registries, authentication.

The docs also keep a list of **certified** providers: their clusters pass the Kubernetes conformance tests, so
the café's manifests work the same on any of them.

## Who does what

> **Key idea:** the provider runs **Kubernetes**; you still run **your app** in it.

| Provider (typically) | The café's team |
|---|---|
| control plane: API server, etcd, scheduler | manifests, images, Helm and Kustomize files |
| etcd backups and control-plane availability | backups of the café's own data |
| Kubernetes patch versions, upgrade tooling | choosing when to upgrade, testing first |
| node images and their security patches | Pod security, RBAC, network policies |
| integration: load balancers, disks, logins | requests, limits, autoscaling settings |

Where exactly the line falls (for example, who triggers node upgrades) depends on the provider and the options
you choose. Read their shared-responsibility documentation before you rely on it.

What becomes easier on a managed cluster, compared with kind:

- **LoadBalancer Services and Gateways** get real cloud load balancers (lessons 7.3 and 13.3).
- **Persistent volumes** come from cloud disks that can follow a Pod to another node (lesson 11.3).
- **Node autoscaling** can add and remove machines (lesson 16.2).
- **People log in** with the company's identity provider rather than shared certificates (lesson 14.1).

## Node pools

> **Key idea:** a **node pool** is a group of identical nodes you manage together.

Nodes are usually grouped in pools: same machine type, same labels, same taints, scaled and upgraded together.
That's where chapter 15 becomes practical. The café could have:

- a general pool for the website and API;
- a pool of machines with fast disks, labelled and tainted for the database (lesson 15.1);
- pools in several **zones**, so topology spread (lesson 15.2) survives a data-centre outage.

Node autoscalers (lesson 16.2) work at this level: Cluster Autoscaler grows and shrinks node groups.

## What drives the cost

> **Key idea:** you pay mostly for **what your requests reserve**, not for what they use.

Prices vary by provider and change often, so no numbers here, only the levers:

- **Nodes**: their number and size. Requests decide how many Pods fit (lesson 10.1), so oversized requests
  mean paying for idle capacity.
- **The control plane**: some providers charge a fee per cluster.
- **Load balancers**: each LoadBalancer Service may be a separate billed load balancer; one Gateway for many
  routes is cheaper.
- **Storage and data transfer**: disks for claims, snapshots, and traffic leaving the cloud or crossing zones.

Autoscaling, right-sized requests (perhaps with the VPA in `Off` mode) and removing unused environments are the
main savings.

> **You might think:** a managed cluster means the provider keeps your app running.
>
> **Actually:** the provider keeps Kubernetes running. Whether the café's API is healthy, secure and backed up
> is still the café's job.

## Common mistakes

- **Treating the provider's defaults as secure.** Check RBAC, Pod Security, network policy support and
  encryption settings yourself.
- **One node pool for everything.** Databases and batch jobs often need their own.
- **A LoadBalancer Service per app.** Use a Gateway.
- **Ignoring the upgrade calendar.** Providers end support for old versions too (lesson 20.2).

## Recap

- Managed services take over the control plane, and optionally nodes, upgrades and integration.
- Certified providers pass conformance tests, so manifests carry over.
- You still own the app: manifests, data backups, security settings, resources and scaling.
- Node pools group identical nodes; pools per hardware type and per zone support chapter 15's rules.
- Costs follow nodes (driven by requests), control-plane fees, load balancers, storage and traffic.

**You now know what a managed cluster does for you.** Next, lesson 20.2 keeps any cluster up to date: versions
and upgrades.
