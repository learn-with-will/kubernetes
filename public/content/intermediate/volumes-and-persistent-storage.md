---
id: lesson-11
slug: volumes-and-persistent-storage
title: "Volumes and Persistent Storage"
level: intermediate
order: 11
duration: 20
tags:
  - volumes
  - persistentvolume
  - persistentvolumeclaim
  - storageclass
  - storage
summary: "How Pods keep data that outlives a container restart — why a container's filesystem is ephemeral, what a Volume is, and the PersistentVolume / PersistentVolumeClaim / StorageClass trio that lets a Pod request durable storage and get it provisioned dynamically, including access modes and reclaim policies."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain why a container's filesystem is **ephemeral** and what that costs you.
- Define a **Volume** and distinguish ephemeral (`emptyDir`) from persistent storage.
- Explain the roles of **PersistentVolume**, **PersistentVolumeClaim**, and **StorageClass**.
- Read a PVC and mount it into a Pod.
- Choose an **access mode** and understand the **reclaim policy**.

# Why It Matters

Restart a container and its local files vanish; reschedule a Pod to another node and they are gone for
good. That is fine for a stateless web server, but a database, an upload store, or anything that must
*remember* needs storage that survives. Kubernetes' storage model — Volumes plus the PV/PVC/StorageClass
trio — is how you give a Pod durable, portable storage without hard-wiring it to a specific disk.

# Concept Explanation

### The container filesystem is ephemeral

A container starts from its **image** with a fresh, writable layer. Anything it writes there lives only
as long as that container instance: **restart the container and the writable layer is reset**; delete
or reschedule the Pod and it is gone entirely. So you cannot rely on the container's own filesystem to
keep anything.

### Volumes

A **Volume** is storage defined on the **Pod** and mounted into one or more of its containers. Because
it is attached to the Pod (not baked into a container's image), it can outlive individual container
restarts and be **shared** between containers in the same Pod. Volumes come in two broad flavours:

- **Ephemeral** — tied to the Pod's life. The most common is **`emptyDir`**: an empty directory created
  when the Pod starts, shared by its containers, and **deleted when the Pod is removed**. Great for
  scratch space or passing files between a sidecar and the main container — but not durable.
- **Persistent** — backed by real storage (a cloud disk, an NFS share) that **survives the Pod**. This
  is the PV/PVC model below.

### PersistentVolume, PersistentVolumeClaim, StorageClass

Persistent storage separates *what you have* from *what you ask for*:

- **PersistentVolume (PV)** — an actual piece of storage in the cluster (a cloud disk, an NFS export).
  It is **cluster-scoped** and exists independently of any Pod.
- **PersistentVolumeClaim (PVC)** — a **request** for storage ("I need 5Gi, ReadWriteOnce"). It is
  **namespaced** and belongs to your app. Kubernetes **binds** a PVC to a suitable PV.
- **StorageClass** — describes a **class** of storage (which provisioner, what disk type) and enables
  **dynamic provisioning**: when a PVC references a StorageClass and no matching PV exists, one is
  **created automatically**. This is how most clusters work today — you never hand-make PVs.

```text
   Your Pod → mounts → PVC (a request)  ──binds──▶  PV (real storage)
                          │
                          └── references a StorageClass ──▶ provisioner creates the PV on demand
```

### A PVC and how a Pod uses it

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: data
spec:
  accessModes: ["ReadWriteOnce"]   # see below
  storageClassName: standard       # which StorageClass provisions it
  resources:
    requests:
      storage: 5Gi                 # how much you want
```

```yaml
    # inside a Pod/Deployment template:
    volumeMounts:
      - name: data
        mountPath: /var/lib/app    # where it appears in the container
  volumes:
    - name: data
      persistentVolumeClaim:
        claimName: data            # bind this Pod's volume to the PVC above
```

### Access modes and reclaim policy

- **Access modes** say how the volume can be mounted:
  - **ReadWriteOnce (RWO)** — read/write by **one node** at a time (the most common; block storage).
  - **ReadOnlyMany (ROX)** — read-only by many nodes.
  - **ReadWriteMany (RWX)** — read/write by **many nodes** (needs a shared filesystem like NFS).
  - **ReadWriteOncePod (RWOP)** — read/write by exactly **one Pod**.
- **Reclaim policy** decides what happens to the PV when its PVC is deleted:
  - **Delete** — the underlying storage is deleted too (common default for dynamic provisioning).
  - **Retain** — the storage is kept for manual recovery.

Choose access mode by how many nodes/Pods must write at once, and reclaim policy by how precious the
data is.

# Key Terminology

- **Ephemeral storage** — data tied to a container/Pod's life, lost when it ends (e.g. `emptyDir`).
- **Volume** — storage defined on a Pod and mounted into its containers.
- **PersistentVolume (PV)** — a real piece of cluster storage, independent of Pods (cluster-scoped).
- **PersistentVolumeClaim (PVC)** — a namespaced request for storage that binds to a PV.
- **StorageClass** — a class of storage enabling dynamic PV provisioning.
- **Access mode** — how a volume may be mounted (RWO, ROX, RWX, RWOP).
- **Reclaim policy** — what happens to a PV when its PVC is deleted (Delete or Retain).

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Storage lifetime | `emptyDir` (ephemeral) | PVC (persistent) | emptyDir for scratch/shared-within-Pod; PVC for anything that must survive a Pod restart or reschedule. |
| Provisioning | Static PVs (admin-made) | Dynamic via StorageClass | Dynamic is the norm — the cluster creates the PV on demand; static is for pre-existing storage you must reuse. |
| Access mode | RWO | RWX | RWO (one node) suits most single-writer apps and databases; RWX (many nodes) only when several nodes must write, and needs a shared filesystem. |
| Reclaim policy | Delete | Retain | Delete for disposable data; Retain when losing the data would be costly. |

# Worked Example

Give an app durable storage that survives a Pod restart:

```text
1. Write a PVC "data" requesting 5Gi, storageClassName: standard, RWO
2. kubectl apply the PVC → the StorageClass dynamically provisions a matching PV
3. kubectl get pvc data  →  STATUS: Bound   (to a freshly created PV)
4. Mount the PVC at /var/lib/app in the Deployment's Pod template
5. The app writes to /var/lib/app; delete the Pod → the Deployment makes a new one
6. The new Pod re-mounts the SAME PVC/PV → the data is still there
```

Compare with `emptyDir`: in step 5 the data would be gone, because ephemeral storage dies with the Pod.

# Real World Analogy

A container's own filesystem is a **hotel room whiteboard**: each new guest (container instance) finds
it wiped clean. An **`emptyDir`** volume is a **shared notepad in the room** — your roommates
(containers in the Pod) can all use it, but housekeeping throws it out when you check out (the Pod
ends). A **PersistentVolume** is a **rented storage unit** down the road that keeps your things
regardless of which room you stay in. The **PVC** is your **rental agreement** ("I need a 5 m² unit"),
and the **StorageClass** is the storage company's **catalogue** — pick a unit type and they set one up
for you on demand. Check out of the hotel and move rooms (reschedule the Pod), and your storage unit —
and everything in it — is still yours.

# Examples

## Example 1 — Basic: scratch space with emptyDir

A Pod's main container and a sidecar share an `emptyDir` volume to pass a file between them. When the
Pod is deleted, the directory is deleted too — which is exactly what you want for temporary data.

**Why this works:** `emptyDir` is Pod-scoped shared scratch space; its whole purpose is to be
short-lived.

## Example 2 — Real-world: a database that survives rescheduling

A database Pod mounts a PVC. A node is drained and the Pod is rescheduled elsewhere; the same PV
re-attaches, and no data is lost.

**Why this works:** the PV is independent of the Pod, and the PVC binding follows the workload, so the
data persists across reschedules.

## Example 3 — Pitfall: storing data on the container filesystem

An app writes uploads to a local path inside the container with no volume. It works until the container
restarts after a crash — and every upload is gone, because the writable layer was reset.

**Why this bites:** the container filesystem is ephemeral. Durable data must live on a Volume backed by
a PVC/PV.

# Common Mistakes

- **Writing important data to the container filesystem** instead of a persistent Volume.
- **Using `emptyDir` for data that must survive the Pod** — it is deleted with the Pod.
- **Requesting `ReadWriteMany` when the storage cannot provide it** — many backends only support RWO.
- **Assuming Retain when the StorageClass uses Delete** — deleting the PVC can delete the data.

# Best Practices

- Put durable data on a **PVC**; let a **StorageClass** provision the PV dynamically.
- Choose the **narrowest access mode** that works (often RWO); reserve RWX for true multi-writer needs.
- Set the **reclaim policy** deliberately — **Retain** for data you cannot afford to lose.
- Keep the app **stateless** where possible so most Pods need no persistent storage at all.

# Summary

- A container's filesystem is **ephemeral**; data written there is lost on restart or reschedule.
- A **Volume** is Pod-level storage; **`emptyDir`** is ephemeral shared scratch space.
- Durable storage uses **PVC** (a namespaced request) bound to a **PV** (real storage), usually
  provisioned dynamically by a **StorageClass**.
- **Access modes** (RWO/ROX/RWX/RWOP) say how many nodes/Pods can mount it; the **reclaim policy**
  (Delete/Retain) decides the data's fate when the PVC is deleted.
- Mount a PVC into a Pod so its data **survives** Pod restarts and reschedules.

# Flash Cards

Q: Why can't you rely on a container's own filesystem to keep data?
A: It is ephemeral — the writable layer resets when the container restarts, and everything is lost if the Pod is deleted or rescheduled to another node.

Q: What is the difference between an emptyDir volume and a PersistentVolume?
A: emptyDir is ephemeral, tied to the Pod's life and deleted when the Pod is removed; a PersistentVolume is real storage independent of the Pod that survives restarts and reschedules.

Q: What are the roles of a PV, a PVC, and a StorageClass?
A: A PersistentVolume is actual storage; a PersistentVolumeClaim is a namespaced request that binds to a PV; a StorageClass describes a storage type and dynamically provisions PVs on demand.

Q: What does the ReadWriteOnce (RWO) access mode mean?
A: The volume can be mounted read/write by a single node at a time. It is the most common mode; ReadWriteMany (RWX) allows many nodes to write but needs a shared filesystem.

Q: What does a StorageClass's reclaim policy control?
A: What happens to the PV when its PVC is deleted — Delete removes the underlying storage (common for dynamic provisioning), Retain keeps it for manual recovery.

Q: How does dynamic provisioning work?
A: When a PVC references a StorageClass and no matching PV exists, the class's provisioner creates a suitable PV automatically and binds it — so you never hand-make PVs.

# Exercises

### Easy
Write a PVC requesting 2Gi with access mode ReadWriteOnce and a StorageClass name. Then write the two
Pod fields (volumes and volumeMounts) that mount it at a path inside a container.

### Medium
Explain, with a concrete before/after, what happens to data on an `emptyDir` versus a PVC when the Pod
is deleted and recreated by its Deployment.

### Challenging
You must run a database and an occasional batch job that both read the same dataset. Decide which
access mode(s) you need, whether one PVC can serve both, and what reclaim policy protects the data.
Justify each choice.

# Further Reading

- Kubernetes — *Volumes*: <https://kubernetes.io/docs/concepts/storage/volumes/>
- Kubernetes — *Persistent Volumes*: <https://kubernetes.io/docs/concepts/storage/persistent-volumes/>
- Kubernetes — *Storage Classes*: <https://kubernetes.io/docs/concepts/storage/storage-classes/>
- Kubernetes — *Configure a Pod to Use a PersistentVolume for Storage*: <https://kubernetes.io/docs/tasks/configure-pod-container/configure-persistent-volume-storage/>
