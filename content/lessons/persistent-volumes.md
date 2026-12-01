---
slug: persistent-volumes
title: "Persistent volumes"
topic: storage
kind: task
summary: "Storage that outlives Pods: PersistentVolumes, claims and StorageClasses, dynamic provisioning on kind, access modes, and a database that keeps its orders."
goal: "Claim storage with a PersistentVolumeClaim, explain how a StorageClass provisions it, choose an access mode, and give the café's database lasting data."
requires: [volumes, secrets]
api: ["kind: PersistentVolumeClaim", "kind: StorageClass", "accessModes"]
tags: [storage, pv, pvc, storageclass]
related: [volumes, statefulsets, quotas-and-defaults]
---
## Why you need it

> **Key idea:** the database's data must live **outside** any Pod.

Every volume in lesson 11.1 dies with its Pod, and lesson 8.2 showed what that means: replace the
database Pod and the orders are gone. The café needs storage with its own life: created once, attached to
whichever Pod runs the database, and still there when that Pod is replaced.

Kubernetes splits this into two objects, so that the café's team can ask for storage without knowing how
the cluster provides it: a **PersistentVolumeClaim** (the request) and a **PersistentVolume** (the actual
storage).

## Claims and volumes

> **Key idea:** a Pod uses a **claim**; the claim is bound to a **volume**.

The docs define both:

- A **PersistentVolume (PV)** is "a piece of storage in the cluster", with "a lifecycle independent of
  any individual Pod". Like a node, it is a cluster-wide resource.
- A **PersistentVolumeClaim (PVC)** is "a request for storage by a user". As Pods consume node resources,
  claims consume volumes: a size and an access mode.

A control loop matches each claim to a volume and **binds** them; a binding is one-to-one and exclusive.
If no matching volume exists, the docs say the claim stays unbound "indefinitely", unless one can be
created for it.

## StorageClasses

> **Key idea:** a StorageClass **creates** volumes on demand.

Nobody wants to create volumes by hand for every claim. A **StorageClass** names a provisioner that
creates a volume when a claim asks for one: **dynamic provisioning**. A claim picks a class with
`storageClassName`; a claim without one gets the cluster's **default** class.

kind ships one, as you can see on your cluster with `kubectl get storageclass`. Its definition, from
kind's source, recreated on a Kubernetes 1.37 API server:

```text
NAME                 PROVISIONER             RECLAIMPOLICY   VOLUMEBINDINGMODE      ALLOWVOLUMEEXPANSION   AGE
standard (default)   rancher.io/local-path   Delete          WaitForFirstConsumer   false                  0s
```

- **`rancher.io/local-path`** creates each volume as a folder on one node's disk.
- **`WaitForFirstConsumer`**: the docs explain this mode delays creating the volume "until a Pod using the
  PersistentVolumeClaim is created", so the volume ends up on the node where that Pod runs.
- **`Delete`**: the reclaim policy, below.

On a cloud cluster the default class creates cloud disks instead; the claim looks exactly the same.

## Access modes and reclaim policy

> **Key idea:** **ReadWriteOnce** means one node, not one Pod.

The docs define four access modes:

- **`ReadWriteOnce`**: read-write by a single **node**. Several Pods on that node may still use it.
- **`ReadOnlyMany`**: read-only by many nodes.
- **`ReadWriteMany`**: read-write by many nodes. Only some storage supports it.
- **`ReadWriteOncePod`**: read-write by a single **Pod** in the whole cluster (stable since 1.29, for
  CSI storage).

A database needs `ReadWriteOnce`. The **reclaim policy** says what happens to a volume when its claim is
deleted: **`Delete`** removes the volume and its data; **`Retain`** keeps it for an administrator to deal
with by hand.

## Try it

**Step 1. The claim.**

```yaml
# k8s/db-data.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: cafe-db-data
  namespace: cafe
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
```

```bash
kubectl apply -f k8s/db-data.yaml
kubectl get pvc -n cafe
```

The API server fills in `storageClassName: standard`. The claim's `STATUS` is `Pending`, and stays so
until a Pod uses it: that's `WaitForFirstConsumer`, not an error.

**Step 2. Mount it in the database.** In `k8s/db-deployment.yaml`, add a volume and a mount:

```yaml
# k8s/db-deployment.yaml (part)
          volumeMounts:
            - name: data
              mountPath: /var/lib/postgresql
      volumes:
        - name: data
          persistentVolumeClaim:
            claimName: cafe-db-data
```

`/var/lib/postgresql` is where the `postgres:18` image keeps its data (versions 17 and older used
`/var/lib/postgresql/data`, as the Docker course found). Also set `strategy: type: Recreate` in this
Deployment: a rolling update would start a second database Pod on the same volume before stopping the
first.

**Step 3. Apply and check.** After `kubectl apply`, `kubectl get pvc -n cafe` shows `Bound`, with a
`VOLUME` name, and `kubectl get pv` lists the volume that was created for it.

**Step 4. The test that failed in lesson 8.2.** Place an order through the website (or with `curl -X
POST` and `{"item":"latte"}` to `/api/orders` through the port-forward), then delete the database Pod.
The Deployment starts a new one, the claim is attached again, and the order is still there. The
first-start script doesn't run again either: the database folder isn't empty.

## What survives what

| You delete | The data |
|---|---|
| the database Pod | survives: the claim stays |
| the Deployment | survives: the claim is a separate object |
| the claim | gone, with this class's `Delete` policy |
| the `cafe` namespace | gone: the claim is deleted with it |

The docs add a safety net: a claim in active use by a Pod "is not removed immediately"; it shows
`Terminating` until no Pod uses it any more.

> **You might think:** `ReadWriteOnce` stops two Pods from using the volume.
>
> **Actually:** it limits the volume to one **node**. Two Pods on that node can both write to it, which is
> why the database's Deployment needs `Recreate`, and why lesson 11.4 uses a StatefulSet.

## Common mistakes

- **Waiting for a `Pending` claim to bind on its own.** With `WaitForFirstConsumer`, it binds when a Pod
  uses it.
- **Changing a claim's spec.** The API server refuses: only the requested size can change, and only for
  bound claims whose class allows expansion. kind's `standard` doesn't.
- **Deleting the namespace to "restart" the café.** The database's data goes with it.
- **The wrong mount path for PostgreSQL 18.** Mount `/var/lib/postgresql`.

## Recap

- A PersistentVolume is storage with its own life; a PersistentVolumeClaim requests one; they bind 1:1.
- A StorageClass provisions volumes on demand; claims without a class get the default (`standard` on kind).
- `WaitForFirstConsumer` creates the volume only when a Pod uses the claim.
- Access modes: `ReadWriteOnce` (one node), `ReadOnlyMany`, `ReadWriteMany`, `ReadWriteOncePod`.
- Reclaim `Delete` removes the data with the claim; `Retain` keeps it.

**You now know how to give the café's database lasting storage.** Next, lesson 11.4 moves the database to
the workload type made for this: the StatefulSet.
