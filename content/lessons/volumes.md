---
slug: volumes
title: "Volumes"
topic: storage
kind: concept
summary: "Why files in a container are lost, and the volumes Kubernetes offers: emptyDir scratch space, ConfigMap and Secret files, and why hostPath is a last resort."
goal: "Explain why a container's files are lost, add volumes and volumeMounts to a Pod, and choose between emptyDir, configMap, secret and hostPath."
requires: [configmaps, secrets, pod-lifecycle]
api: ["volumes", "volumeMounts", "emptyDir"]
tags: [volumes, emptydir, hostpath, storage]
related: [init-and-sidecar-containers, persistent-volumes, configmaps]
---
## Why you need it

> **Key idea:** a container's own files are **temporary** by design.

Lesson 8.2 ended badly: the café's database lost its orders when its Pod was replaced. The reason is
general. The docs put it plainly: when a container crashes or is stopped, "all of the files that were
created or modified during the lifetime of the container are lost", and the kubelet restarts it "with a
clean state".

That's good for apps (every start is the same), but some files must outlive a container, and some must
be shared between two containers. Kubernetes's answer is the **volume**. This lesson covers the volumes
that live as long as their Pod; lesson 11.3 covers storage that outlives Pods.

## Volumes

> **Key idea:** a volume is a **folder** that Kubernetes provides to a Pod's containers.

> **Volume:** in the docs' words, at its core "a directory, possibly with some data in it, which is
> accessible to the containers in a pod". The volume's type decides where it comes from and how long it
> lasts.

Using one takes two parts, as you saw with the database's start-up script in lesson 8.2:

- **`spec.volumes`** in the Pod lists the volumes, each with a name and a type.
- **`volumeMounts`** in each container says where that container sees it. Each container that uses a
  volume mounts it separately, possibly at a different path.

The container then sees its image's files plus the volumes mounted on top. The docs add one rule worth
remembering: for any kind of volume, data is preserved across **container** restarts.

## Volumes that live with the Pod

> **Key idea:** `emptyDir`, `configMap` and `secret` are created and deleted **with the Pod**.

**`emptyDir`** is an empty folder, created when the Pod is assigned to a node. All containers in the Pod
can read and write it. The docs: when the Pod is removed from the node "for any reason, the data in the
`emptyDir` is deleted permanently", but "a container crashing does *not* remove a Pod from a node", so
the data survives crashes. Uses from the docs: scratch space, checkpoints of a long computation, and
files one container fetches while another serves them.

Setting `medium: Memory` puts it in RAM (a tmpfs). It's fast, but the docs warn that its files count
against the memory limit of the container that wrote them. A `sizeLimit` caps its size.

**`configMap`** and **`secret`** volumes show a ConfigMap's or Secret's keys as read-only files (lessons
8.1 and 8.2). The website could keep its nginx configuration this way instead of in its image:

```yaml
# k8s/web-deployment.yaml (part)
          volumeMounts:
            - name: nginx-conf
              mountPath: /etc/nginx/conf.d
            - name: cache
              mountPath: /var/cache/nginx
      volumes:
        - name: nginx-conf
          configMap:
            name: cafe-web-config
        - name: cache
          emptyDir: {}
```

The first volume brings `default.conf` from a ConfigMap; the second gives nginx a scratch folder for its
cache, which a fresh Pod is happy to start empty.

## hostPath

> **Key idea:** `hostPath` reaches into the **node's** own files. Avoid it.

A **`hostPath`** volume mounts a file or folder from the node itself. Its data stays on that node after the
Pod is gone. The docs open with a warning: it "presents many security risks", and "if you can avoid using
a `hostPath` volume, you should". Their reasons:

- It can expose credentials and sockets of the node (the kubelet's, the container runtime's) that allow
  escaping the container and attacking the cluster.
- Identical Pods behave differently on different nodes, because the files differ.
- Its disk use isn't tracked, so it can fill the node's disk.

The café uses it only once, read-only, for a log collector that must read every node's log files
(lesson 12.3). It is never a place for the database: a replacement Pod may land on another node, where
that folder is empty.

> **You might think:** a volume means the data is safe.
>
> **Actually:** most volumes live exactly as long as the Pod. `emptyDir` data is gone when the Pod is.
> Only persistent volumes (lesson 11.3) outlive Pods.

## How long each one lasts

| Volume | Survives a container restart | Survives the Pod |
|---|---|---|
| container's own files | no | no |
| `emptyDir` | yes | no |
| `configMap` / `secret` | yes (comes from the object) | yes, the object stays |
| `hostPath` | yes | on that node only |
| persistent volume (11.3) | yes | yes |

## Common mistakes

- **Saving important data in the container.** It's lost on every restart; even `emptyDir` is lost with
  the Pod.
- **Mounting a volume over a folder the image needs.** The mount hides the image's files at that path.
- **`hostPath` for app data.** The next Pod may run on another node, and the node's security is at risk.
- **Big `medium: Memory` volumes.** They use the container's memory limit and can get it OOM-killed.

## Recap

- A container's own files are lost when it restarts or stops.
- A volume is a folder for a Pod's containers: list it in `volumes`, mount it with `volumeMounts`.
- `emptyDir` survives container crashes but is deleted with the Pod; `configMap`/`secret` show objects
  as files.
- `hostPath` reaches into the node: a security risk, to be avoided.
- Data that must outlive the Pod needs a persistent volume.

**You now know which volumes live with a Pod.** Next, lesson 11.2 uses an `emptyDir` to let two
containers in one Pod work together.
