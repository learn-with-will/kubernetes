---
slug: versions-and-upgrades
title: "Versions and upgrades"
topic: cluster-operations
kind: concept
summary: "Keep the café's cluster supported: three releases a year, about 14 months of patches, version skew rules, removed APIs, and the upgrade order."
goal: "Explain the release cadence and support period, apply the skew rules, find removed API versions, and plan an upgrade one minor version at a time."
requires: [managed-kubernetes, node-maintenance, manifests]
api: ["version skew policy", "kubectl convert", "kubectl version"]
tags: [upgrades, versions, deprecation, operations]
related: [managed-kubernetes, node-maintenance, local-clusters]
---
## Why you need it

> **Key idea:** an unupgraded cluster **falls out of support** within about a year.

The café's cluster runs Kubernetes 1.37 today. That won't stay fine on its own: a new minor version arrives a
few times a year, old versions stop getting security fixes, and APIs you use may eventually be removed. Teams
that skip upgrades for a year end up with a cluster nobody patches and a scary multi-step jump.

This lesson covers the calendar, the rules that make upgrades safe, and the order to do them in. On a managed
cluster (lesson 20.1) the provider runs the mechanics, but the decisions, and the café's manifests, are yours.

## Releases and support

> **Key idea:** **three** minor releases a year; each patched for about **14 months**.

From the Kubernetes release pages:

- **Cadence.** Minor releases (1.36, 1.37, ...) "currently happen approximately three times per year". Patch
  releases (1.37.1, 1.37.2, ...) are typically monthly.
- **Supported versions.** The project "maintains release branches for the most recent three minor releases".
  As of 2026-12-01 those are 1.37, 1.36 and 1.35, with latest patches 1.37.3, 1.36.7 and 1.35.11.
- **Support period.** Roughly **fourteen months** per minor version: twelve months of standard support, then
  two months of maintenance mode for critical fixes, after which it is end of life. For 1.37 the releases page
  lists end of life on 2027-10-28.

Managed providers publish their own calendars, usually close to these, and eventually upgrade clusters left
behind.

## Version skew

> **Key idea:** components may differ by a **limited** number of versions, which allows rolling upgrades.

The version skew policy says how far apart components may be. The rules you meet most:

- **API servers**: in a cluster with several, the newest and oldest "must be within one minor version".
- **Controller manager, scheduler, cloud controller manager**: not newer than the API server, at most one minor
  version older.
- **kubelet** and **kube-proxy**: never newer than the API server; up to **three** minor versions older.
- **kubectl**: within **one** minor version, older or newer, of the API server (lesson 3.1).

These rules are what make an upgrade possible without downtime: the control plane moves first, and the nodes
follow while the cluster keeps running.

## The upgrade order

> **Key idea:** **control plane first**, then the nodes, **one minor version** at a time.

The kubeadm upgrade guide is explicit: "Skipping MINOR versions when upgrading is unsupported." To go from 1.35
to 1.37, you upgrade to 1.36 first. The version skew policy recommends being on the latest patch of your current
minor version before upgrading, and going to the latest patch of the target.

```sequence
@steps
actor cp: Control plane | API server and friends @primary
actor nodes: Worker nodes | kubelet, kube-proxy @amber
actor you: You | the café's team @neutral
note you: check manifests for removed APIs; read the release notes
= Before anything else: will the café's files still be accepted by the new version?
you -> cp: upgrade the control plane by one minor version
= The API servers first, then the other control-plane components.
you -> nodes: drain, upgrade and uncordon each node in turn
= Node by node, with drains that respect PodDisruptionBudgets (lesson 15.3).
note you: test the café; repeat for the next minor version
= Nodes may lag the control plane by up to three versions, but don't let them drift.
```

On a managed cluster, "upgrade the control plane" is a button or a command, and node pools are replaced or
upgraded by the provider, often by adding new nodes and draining the old ones.

## Removed APIs

> **Key idea:** old **API versions** disappear; old manifests stop working.

Kubernetes removes deprecated API versions on a published schedule. The Deprecated API Migration Guide lists them
by release; two examples: `autoscaling/v2beta2` HorizontalPodAutoscalers were no longer served as of 1.26, and
`policy/v1beta1` PodDisruptionBudgets as of 1.25. Applied against a 1.37 API server, kubectl refused a manifest
using either, because the server no longer offers that version:

```text
no matches for kind "HorizontalPodAutoscaler" in version "autoscaling/v2beta2"
```

The café's manifests use the current versions (`autoscaling/v2`, `policy/v1`), but charts and old files from
others often don't. Before each upgrade:

- read the migration guide's entries for the target version;
- watch for **deprecation warnings**: since 1.19 the API server tells clients when they use a deprecated
  version, and kubectl prints these warnings;
- convert old files: the guide describes `kubectl convert -f <file> --output-version <group>/<version>`, a
  kubectl plugin that is "not installed by default".

> **You might think:** upgrading Kubernetes is the provider's job, so nothing changes for the café.
>
> **Actually:** the provider upgrades the cluster; removed APIs break **your** manifests and charts. Check them
> before every minor upgrade.

## Common mistakes

- **Skipping minor versions.** Unsupported; go one at a time.
- **Upgrading nodes before the control plane.** A kubelet may never be newer than the API server.
- **Ignoring deprecation warnings.** They're the early notice of a future removal.
- **Upgrading production first.** Upgrade a test cluster with the same manifests, then production.

## Recap

- About three minor releases a year; the newest three are supported; each gets about 14 months of patches.
- Skew: API servers within one minor version; kubelet up to three older; kubectl within one either way.
- Upgrade one minor version at a time: control plane first, then nodes with drains.
- Removed API versions break old manifests; read the migration guide and watch deprecation warnings.
- `kubectl convert` (a plugin) rewrites files to newer API versions.

**You now know how to keep the café's cluster current.** Next, chapter 21 brings everything together in the
final project.
