---
slug: containers-and-images
title: "Container images and runtimes"
topic: kubernetes-basics
kind: concept
summary: "The container basics Kubernetes relies on: images, tags and registries, and the container runtime on each node, plus what the dockershim removal really changed."
goal: "Explain image, container, registry, tag and digest, say what a container runtime and the CRI are, and explain why Docker-built images still run on Kubernetes."
requires: [kubernetes]
tags: [images, registries, container-runtime, cri, dockershim]
related: [nodes, cafe-images, pods]
---
## Why you need it

> **Key idea:** Kubernetes doesn't make containers; it asks **other software** to run them.

Kubernetes runs containers, but it never builds an image and it doesn't start containers by itself.
It relies on two things you may know from the Docker course: images stored in a registry, and a
program on each machine that actually runs containers.

If you have done the Docker course, this lesson is a short refresher plus one new idea, the
container runtime. If you haven't, it gives you just enough to follow the rest.

## Images and containers

> **Key idea:** an image is the **recipe**; a container is the dish made from it.

> **Container image:** in the docs' words, "a ready-to-run software package containing everything
> needed to run an application": the code, the runtime it needs (such as Node.js), libraries and
> default settings.

> **Container:** a running instance of an image, isolated from other programs on the same machine.

The café's order API is one image, `cafe-api`. Start three containers from it and you have three
identical copies of the API, each with its own files and network address.

The docs add an important rule: containers are meant to be **immutable**. You don't change the code
of a running container. To change the app, you build a new image and replace the containers with
new ones made from it. Kubernetes is designed around exactly that: lesson 6.2 replaces old copies
with new ones.

## Image names

> **Key idea:** an image name says **where** the image lives and **which** version it is.

A full image name such as `registry.example.com/cafe/cafe-api:1.1` has up to four parts:

- **Registry:** the server that stores images. If you leave it out, the docs say Kubernetes assumes
  the Docker public registry (Docker Hub).
- **Name:** the repository, for example `cafe/cafe-api`.
- **Tag:** a label for a version, such as `1.1`. Leave it out and Kubernetes assumes `latest`.
- **Digest:** instead of (or after) a tag, `@sha256:...`. The docs explain the difference: "Tags
  can be moved to point to different images, but digests are fixed."

So `busybox` means `docker.io/library/busybox:latest`, and `busybox:1.32.0` means
`docker.io/library/busybox:1.32.0`. Both examples come straight from the docs.

> **You might think:** `latest` means the newest version.
>
> **Actually:** it is just the tag used when none is given. Whoever pushes the image decides what
> it points to. The docs advise avoiding `:latest` in production because it's "harder to track
> which version of the image is running and more difficult to roll back properly".

## Container runtimes

> **Key idea:** the **container runtime** is the program on each node that runs containers.

> **Container runtime:** the software on a node that pulls images and runs containers.

Lesson 2.2 will show that every node runs one. Kubernetes doesn't care which, as long as it speaks
the **Container Runtime Interface (CRI)**: a standard way for Kubernetes's node agent to say "pull
this image", "start this container", "stop that one". The docs require a CRI-compatible runtime and
list common ones:

- **containerd**, used by many clusters, including kind (chapter 3);
- **CRI-O**, built specifically for Kubernetes;
- **Docker Engine** and **Mirantis Container Runtime**, through an adapter that speaks CRI.

Every one of them runs the same images. That works because images follow a shared standard, the
**OCI** (Open Container Initiative) image format. An image built with `docker build` is an OCI image,
and so is one built with other tools.

## The dockershim removal

> **Key idea:** Kubernetes stopped talking to Docker **directly**; Docker-built images still run.

Before version 1.24, Kubernetes included a special piece of code, **dockershim**, so it could use
Docker Engine as its runtime without CRI. The docs say this direct integration "is no longer part
of Kubernetes" since 1.24 (the removal was announced with 1.20).

That news was often misread as "Kubernetes dropped Docker". What it actually changed:

| What | After 1.24 |
|---|---|
| Images built with `docker build` | still work: they are standard OCI images |
| Docker on your laptop | still fine for building and testing |
| Docker Engine as a node's runtime | only through an adapter that speaks CRI |
| The node's own image store | separate from Docker's on your laptop |

The last row matters in practice. The docs point out that images built or pulled by Docker are not
visible to the cluster's container runtime. They have to reach the cluster another way, usually
through a registry. A local kind cluster offers a shortcut, `kind load docker-image`, which lesson
3.3 uses for the café's images.

> **You might think:** Kubernetes can't run images built with Docker anymore.
>
> **Actually:** it runs them exactly as before. Only the way Kubernetes talks to the runtime on each
> node changed.

## Common mistakes

- **Building on your laptop and expecting the cluster to see it.** The cluster has its own image
  store. Push to a registry, or load the image into a local cluster (lesson 3.3).
- **Using `latest` for the café's own images.** You can't tell which version runs, and rollbacks
  get confusing. Give every build a version tag.
- **Changing a running container by hand.** The next replacement starts from the image again and
  your change is gone. Build a new image instead.

## Recap

- An image packages the app with everything it needs; a container is a running instance of it.
- An image name has a registry, a name, and a tag or digest; tags can move, digests can't.
- No registry means Docker Hub; no tag means `latest`, which you should avoid in production.
- A container runtime (containerd, CRI-O, ...) runs containers on each node and speaks the CRI.
- Since 1.24 Kubernetes no longer includes dockershim, but Docker-built OCI images still run.

**You now know what Kubernetes needs from the container world.** Next, chapter 2 opens the cluster
itself, starting with lesson 2.1: the control plane.
