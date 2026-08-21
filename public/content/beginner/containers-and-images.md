---
id: lesson-02
slug: containers-and-images
title: "Containers and Images"
level: beginner
order: 2
duration: 18
tags:
  - containers
  - images
  - registry
  - runtime
  - oci
summary: "The thing Kubernetes actually runs — containers and the images they come from: how a container differs from a virtual machine, what an image is and how it is tagged, where images live (registries), and how Kubernetes uses a container runtime through the CRI to pull and run them."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain what a **container** is and how it differs from a **virtual machine**.
- Explain what a container **image** is and how images relate to running containers.
- Read an **image reference** (registry, repository, tag, digest) and say why the `latest` tag is risky.
- Describe where images live — a **registry** — and how Kubernetes **pulls** them.
- Explain that Kubernetes uses a **container runtime** through the **CRI**, and does not build images.

# Why It Matters

Kubernetes runs **containers**, so before you can orchestrate them you need to know exactly what they
are and where they come from. A great deal of Kubernetes — image pull errors, version mix-ups,
"works on my machine" bugs — makes sense only once containers and images are clear. This lesson is the
foundation the rest of the course stands on.

# Concept Explanation

### What a container is

A **container** is a lightweight, isolated environment that runs a process (your app) with its own
filesystem, and its own view of the network and process list, while **sharing the host machine's
operating-system kernel**. That last part is the key difference from a virtual machine.

- A **virtual machine (VM)** virtualizes *hardware*: each VM runs a **full guest operating system** on
  top of a hypervisor. VMs are strongly isolated but heavy — gigabytes in size, seconds to boot.
- A **container** virtualizes the *operating system*: it shares the host kernel and isolates the
  process using kernel features (on Linux, **namespaces** for isolation and **cgroups** for resource
  limits). Containers are small — often megabytes — and start in a fraction of a second.

```text
   Virtual machines                    Containers
   ┌──────┐ ┌──────┐ ┌──────┐          ┌──────┐ ┌──────┐ ┌──────┐
   │ App  │ │ App  │ │ App  │          │ App  │ │ App  │ │ App  │
   │Guest │ │Guest │ │Guest │          └──────┘ └──────┘ └──────┘
   │  OS  │ │  OS  │ │  OS  │          ┌────────────────────────┐
   ├──────┴─┴──────┴─┴──────┤          │   container runtime    │
   │      Hypervisor        │          ├────────────────────────┤
   ├────────────────────────┤          │   shared host kernel   │
   │      Host / hardware   │          │      Host / hardware   │
   └────────────────────────┘          └────────────────────────┘
```

Because containers are small and fast, you can run *many* of them and start/stop them constantly —
which is exactly what an orchestrator like Kubernetes needs.

### Images vs. containers

A **container image** is a **read-only template**: a packaged snapshot of a filesystem plus metadata
(the command to run, environment variables, exposed ports). A **container** is a **running instance**
of an image. The relationship is like a class and an object, or a recipe and a cooked meal: one image
can start many identical containers.

Images are built in **layers** that stack on top of each other and are cached and shared, which makes
builds and pulls efficient. You typically build an image from a **Dockerfile** — a small text recipe:

```text
# A minimal image recipe (a Dockerfile). Kubernetes does NOT run this — a build
# tool turns it into an image, which you push to a registry; Kubernetes pulls it.
FROM node:20-alpine        # start from a base image
WORKDIR /app
COPY . .                   # copy your app in
RUN npm ci                 # install dependencies (becomes a layer)
CMD ["node", "server.js"]  # the process to run when a container starts
```

You build and push images with tools like Docker or BuildKit — **not** with Kubernetes.

### Image references: registry, repository, tag, digest

A full image reference looks like this:

```text
registry.example.com / team / web-app : 1.4.2
└──── registry ─────┘ └── repository ─┘ └tag┘

Or pin an exact build by digest (immutable):
    team/web-app@sha256:9b2c…f0
```

- The **registry** is the server that stores images (e.g. Docker Hub, GitHub Container Registry). If
  you omit it, tools default to Docker Hub.
- The **repository** names the image.
- The **tag** (like `1.4.2`) is a human label for a version. Tags are **mutable** — the same tag can be
  re-pushed to point at a different image.
- The **digest** (`@sha256:…`) is a content hash: it always refers to the exact same bytes, so it is
  **immutable**.

**`latest` is just a tag, not a guarantee of newest.** Relying on `latest` makes deployments
non-reproducible: two nodes might pull different images at different times, and you cannot cleanly roll
back. Pin a real version tag (or a digest) instead.

### How Kubernetes runs a container

On each worker node, an agent called the **kubelet** asks a **container runtime** to pull the image
and run the container. Kubernetes talks to the runtime through a standard interface called the
**Container Runtime Interface (CRI)**, so it can use any compliant runtime — commonly **containerd**
or **CRI-O**.

You may hear that Kubernetes "removed Docker." As of writing, Kubernetes removed **dockershim** (the
shim that let the kubelet talk to the Docker Engine) in **v1.24**, and uses CRI runtimes instead. This
did **not** break your images: images built with Docker follow the **Open Container Initiative (OCI)**
standard and run fine on containerd or CRI-O.

# Key Terminology

- **Container** — an isolated process with its own filesystem that shares the host OS kernel.
- **Virtual machine (VM)** — a full guest OS on virtualized hardware; heavier and more isolated than a
  container.
- **Image** — a read-only template a container is started from.
- **Layer** — one cached, stacked piece of an image's filesystem.
- **Registry** — a server that stores and serves images (Docker Hub, GHCR, etc.).
- **Tag / digest** — a mutable version label vs. an immutable content hash for an image.
- **Container runtime** — the software that runs containers (containerd, CRI-O).
- **CRI** — the Container Runtime Interface, how Kubernetes talks to a runtime.
- **OCI** — the Open Container Initiative, the standard image/runtime format.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Isolation unit | Virtual machine | Container | VMs for strong isolation or a different OS kernel; containers for lightweight, fast, dense app packaging (what Kubernetes runs). |
| Image reference | `:latest` | Pinned tag or `@sha256` digest | Always pin for anything real — reproducible and rollback-able. `latest` is fine only for throwaway experiments. |
| Base image | Full OS (e.g. `ubuntu`) | Slim/alpine or distroless | Slim images are smaller and have a smaller attack surface; a fuller base is easier to debug. |

# Worked Example

Follow one image from build to running container in a cluster:

```text
1. Write a Dockerfile and build an image      →  web-app:1.4.2   (on your machine / CI)
2. Push it to a registry                       →  ghcr.io/acme/web-app:1.4.2
3. Reference that image in a Kubernetes object →  image: ghcr.io/acme/web-app:1.4.2
4. On a node, the kubelet asks the runtime to  →  pull the image, then start a container
5. The container runs your process             →  node server.js
```

Steps 1–2 are yours; steps 3–5 are Kubernetes. Notice Kubernetes only ever *pulls and runs* — it never
builds.

# Real World Analogy

Think of **intermodal shipping containers**. Before them, cargo was loaded piece by piece, and every
port, truck, and crane handled it differently. The standardized steel container changed everything:
any crane can lift any container, any ship or truck can carry it, and what is inside no longer matters
to the people moving it. A **container image** is the sealed, standardized box for *software*; a
**registry** is the port where boxes are stored; and Kubernetes is the crane system that moves and
stacks them — it does not care whether the box holds Node.js or Python, only that it is a standard box.

# Examples

## Example 1 — Basic: one image, many containers

You build `web-app:1.4.2` once. Kubernetes starts three containers from it on three nodes. All three
are byte-for-byte identical because they come from the same image.

**Why this works:** an image is an immutable template; every container started from it begins in the
same state.

## Example 2 — Real-world: a smaller base image speeds everything up

A team switches their base image from a full OS to a slim variant, cutting the image from 900 MB to
80 MB. Pulls to new nodes get much faster, scaling and node replacement speed up, and the smaller image
has fewer packages to patch.

**Why this works:** nodes must pull the image before running it, so image size directly affects how
fast Kubernetes can place your app.

## Example 3 — Pitfall: trusting the `latest` tag

An app is deployed as `web-app:latest`. It works Monday. On Wednesday a node is replaced and pulls a
newer image someone pushed to `latest`, which has a bug — so now the cluster runs two different
versions and there is no clean way to roll back.

**Why this bites:** `latest` is a mutable label, not a fixed version. Without a pinned tag or digest,
"the same" deployment can silently run different code.

# Common Mistakes

- **Confusing images and containers.** The image is the template; the container is the running instance.
- **Using `:latest` for real deployments.** Pin a specific tag or digest for reproducibility and
  rollbacks.
- **Thinking a container is a tiny VM.** It shares the host kernel; it is a process boundary, not a
  separate operating system.
- **Expecting Kubernetes to build images.** Build and push them yourself; Kubernetes only pulls and runs.

# Best Practices

- **Pin image versions** (tag or digest) so deployments are reproducible and reversible.
- Keep images **small** (slim or distroless bases) to speed pulls and shrink the attack surface.
- Store images in a **registry** your cluster can reach, and use image pull secrets for private ones.
- Treat images as **immutable artifacts**: rebuild for a change, never patch a running container.

# Summary

- A **container** is a lightweight, isolated process that **shares the host kernel**; a **VM** runs a
  full guest OS and is heavier.
- An **image** is a read-only template built in **layers**; a **container** is a running instance of one.
- An image reference is **registry/repository:tag** (or `@sha256` **digest**); tags are mutable, digests
  are immutable, and **`latest` is a risky label** — pin versions.
- Images live in a **registry**; on each node the **kubelet** uses a **container runtime** via the
  **CRI** (containerd, CRI-O) to pull and run them.
- Kubernetes **runs** OCI images; it does **not** build them, and removing dockershim did not break
  Docker-built images.

# Flash Cards

Q: What is the difference between a container and a virtual machine?
A: A container shares the host OS kernel and isolates a process (lightweight, fast); a VM virtualizes hardware and runs a full guest OS (heavier, more isolated).

Q: What is the difference between an image and a container?
A: An image is a read-only template; a container is a running instance started from that image. One image can start many containers.

Q: Why is deploying with the `latest` tag risky?
A: Tags are mutable, so `latest` can point at different images over time — deployments become non-reproducible and hard to roll back. Pin a specific tag or digest instead.

Q: What are the parts of an image reference like ghcr.io/acme/web:1.4.2?
A: The registry (ghcr.io), the repository (acme/web), and the tag (1.4.2); a digest (@sha256:...) can pin an exact, immutable image.

Q: How does Kubernetes actually run a container, and does it build images?
A: On each node the kubelet uses a container runtime (containerd or CRI-O) through the CRI to pull and run the image. Kubernetes does not build images — you build and push them.

Q: Did Kubernetes "removing Docker" break Docker-built images?
A: No. Kubernetes removed dockershim (as of v1.24) and uses CRI runtimes, but Docker-built images are OCI-standard and still run on containerd/CRI-O.

# Exercises

### Easy
In your own words, write one sentence each defining *image*, *container*, and *registry*, and give a
real-world (non-software) analogy for each.

### Medium
Take any public image reference you can find (for example on Docker Hub). Break it into registry,
repository, and tag. Then explain what would change if you replaced the tag with `@sha256:<digest>`.

### Challenging
Explain to a teammate why "we'll just deploy `latest`" is a bad idea for production. Include one
concrete failure scenario (like a node replacement pulling a different image) and the fix.

# Further Reading

- Kubernetes — *Containers*: <https://kubernetes.io/docs/concepts/containers/>
- Kubernetes — *Images*: <https://kubernetes.io/docs/concepts/containers/images/>
- Kubernetes — *Container Runtimes*: <https://kubernetes.io/docs/setup/production-environment/container-runtimes/>
- Kubernetes blog — *Don't Panic: Kubernetes and Docker*: <https://kubernetes.io/blog/2020/12/02/dont-panic-kubernetes-and-docker/>
- Open Container Initiative: <https://opencontainers.org/>
