---
id: lesson-10
slug: configmaps-and-secrets
title: "ConfigMaps and Secrets"
level: intermediate
order: 10
duration: 20
tags:
  - configmaps
  - secrets
  - configuration
  - base64
  - security
summary: "Keeping configuration out of your images — ConfigMaps for non-confidential settings and Secrets for sensitive values, how Pods consume them as environment variables or mounted files, and the crucial security fact that a Secret is only base64-encoded (not encrypted) by default, so it needs encryption at rest and RBAC to be truly protected."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain why configuration should live **outside** the container image.
- Create a **ConfigMap** and a **Secret** and consume them in a Pod.
- Choose between injecting config as **environment variables** vs. **mounted files**.
- State exactly what a Secret's **base64** encoding does and does **not** protect.
- List the steps that actually make Secrets secure (**encryption at rest**, **RBAC**).

# Why It Matters

The same image should run in dev, staging, and production with different settings — a database URL, a
log level, an API key. Baking those into the image means rebuilding for every change and, worse,
embedding passwords in an artifact. **ConfigMaps** and **Secrets** externalise configuration so one
image runs everywhere. And because Secrets hold sensitive data, understanding their **real** security
properties — a place where beginners are routinely misled — is essential.

# Concept Explanation

### Separate config from the image

A well-behaved app reads its configuration from the **environment** (variables or files), not from
values compiled in. Kubernetes provides two objects for that:

- **ConfigMap** — for **non-confidential** configuration.
- **Secret** — for **sensitive** data (passwords, tokens, keys, TLS certs).

They have nearly identical shapes and are consumed the same ways; the difference is intent and a few
protections around Secrets.

### ConfigMaps

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  LOG_LEVEL: "info"
  GREETING: "hello"
```

A ConfigMap is a map of key/value pairs. It is limited to about **1 MiB** — it is for configuration,
not for shipping large files or data.

### Secrets

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db-secret
type: Opaque              # the default, generic type
stringData:              # write plaintext here; the API stores it base64-encoded under data
  DB_PASSWORD: "s3cr3t"
```

Common Secret **types** include `Opaque` (generic), `kubernetes.io/dockerconfigjson` (registry
credentials), and `kubernetes.io/tls` (a cert + key).

### Consuming config in a Pod

Two ways, both work for ConfigMaps and Secrets:

```yaml
    # 1. As environment variables
    env:
      - name: LOG_LEVEL
        valueFrom:
          configMapKeyRef: { name: app-config, key: LOG_LEVEL }
      - name: DB_PASSWORD
        valueFrom:
          secretKeyRef: { name: db-secret, key: DB_PASSWORD }
    # 2. As mounted files (each key becomes a file)
    volumeMounts:
      - name: config
        mountPath: /etc/config
  volumes:
    - name: config
      configMap: { name: app-config }
```

A practical difference: **environment variables are read once at container start** and do **not**
update if the ConfigMap/Secret changes. **Mounted files** are updated in the volume over time (with a
short delay), so long-running apps that re-read files can pick up changes without a restart.

### The truth about Secret "encryption"

This is the single most important — and most misunderstood — fact about Secrets:

> **A Secret's values are only base64-encoded, not encrypted.** Base64 is a reversible *encoding*,
> not a *cipher*. Anyone who can read the Secret object (or read etcd) can decode it instantly:

```bash
kubectl get secret db-secret -o jsonpath='{.data.DB_PASSWORD}' | base64 -d
# prints:  s3cr3t         ← trivially decoded; base64 hides nothing
```

By default, Secrets are also stored **unencrypted at rest** in etcd. So a Secret is only as safe as the
protections you add around it. To actually protect Secrets:

- **Enable encryption at rest** for Secret data in etcd (a cluster configuration).
- **Restrict access with RBAC** (Lesson 17) so only the right identities can read them.
- **Do not commit Secrets to Git**; keep them out of version control, or use tools that encrypt them
  (Sealed Secrets, SOPS) or an **external secret manager** (a cloud KMS/secret store, HashiCorp Vault,
  the External Secrets Operator).

What Secrets *do* give you over ConfigMaps: they are treated as sensitive by the system (kept out of
some logs, mounted in memory-backed volumes, distributed only to nodes that need them), and they have
purpose-built types. That is meaningful, but it is **not** the same as encryption — which you must add.

# Key Terminology

- **ConfigMap** — an object holding non-confidential key/value configuration (~1 MiB limit).
- **Secret** — an object holding sensitive data; base64-encoded, not encrypted by default.
- **base64** — a reversible encoding (not encryption); trivially decoded.
- **Encryption at rest** — a cluster feature that encrypts Secret data stored in etcd.
- **valueFrom / envFrom** — how a Pod pulls keys from a ConfigMap/Secret into env vars.
- **stringData** — a Secret field for writing plaintext that the API base64-encodes for you.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Where config lives | Baked into the image | ConfigMap/Secret | Externalise it, so one image runs in every environment and secrets are not in the artifact. |
| Injecting config | Environment variables | Mounted files | Env vars are simple but fixed at start; mounted files can update live and suit larger config and secrets. |
| Protecting secrets | Rely on base64 | Encryption at rest + RBAC (+ external manager) | Base64 protects nothing; add encryption at rest and tight RBAC, and consider an external secret store. |

# Worked Example

Externalise a database password and prove base64 is not protection:

```bash
kubectl create secret generic db-secret --from-literal=DB_PASSWORD=s3cr3t
kubectl get secret db-secret -o yaml            # DB_PASSWORD shows as base64 under data:
kubectl get secret db-secret -o jsonpath='{.data.DB_PASSWORD}' | base64 -d
# → s3cr3t   (anyone with read access recovers it instantly)

# Consume it in a Pod as an env var (see the manifest above), then harden:
#   1) enable encryption at rest for Secrets in etcd
#   2) limit who can `get secrets` via RBAC
#   3) keep the Secret out of Git (use an external manager or Sealed Secrets)
```

The point lands the moment you decode the value: the object is not secret from anyone who can read it.

# Real World Analogy

A ConfigMap is a **printed settings sheet** slipped into a machine so you do not have to rebuild the
machine to change a setting. A Secret is the same sheet stamped **"CONFIDENTIAL"** — but by default the
"seal" is just base64, which is a **see-through envelope**: it keeps the values off casual sight, yet
anyone who picks it up can read straight through it. To make it genuinely confidential you need a real
lock on the filing cabinet (**encryption at rest**) and a rule about who holds the keys (**RBAC**).
Stamping "confidential" on a see-through envelope is not the same as locking it away.

# Examples

## Example 1 — Basic: one image, three environments

A team ships a single image and provides a different ConfigMap in dev, staging, and production (log
level, feature flags, service URLs). No rebuilds; the environment supplies the differences.

**Why this works:** configuration is injected at runtime, so the immutable image stays the same
everywhere.

## Example 2 — Real-world: rotating a credential without a rebuild

A password must change. The team updates the Secret and restarts the Pods (or, for a file-mounted
secret that the app re-reads, waits for the mount to refresh). The image never changes.

**Why this works:** the secret lives outside the image, so rotating it is a config change, not a
release.

## Example 3 — Pitfall: "it's a Secret, so it's encrypted"

An engineer commits a Secret manifest to Git, reasoning that base64 makes it safe. A teammate decodes
it in one command. The credential is effectively public in the repo's history.

**Why this bites:** base64 is encoding, not encryption. Secrets must be kept out of Git and protected
with encryption at rest and RBAC.

# Common Mistakes

- **Believing base64 protects a Secret.** It is trivially reversible; add encryption at rest and RBAC.
- **Committing Secret manifests to Git.** Use an external manager or an encrypting tool instead.
- **Expecting env-var config to update live.** Env vars are fixed at container start; use mounted files
  for live updates.
- **Putting large files or data in a ConfigMap.** It is capped (~1 MiB) and meant for configuration.

# Best Practices

- Keep **all** configuration in ConfigMaps/Secrets, not baked into images.
- Treat Secrets as sensitive: **enable encryption at rest**, **restrict with RBAC**, and keep them out
  of version control (consider an **external secret manager**).
- Prefer **mounted files** for secrets and larger config; use env vars for a few simple settings.
- Consider marking rarely-changing ConfigMaps/Secrets **immutable** for safety and performance.

# Summary

- **ConfigMaps** hold non-confidential config; **Secrets** hold sensitive data; both externalise
  configuration so one image runs everywhere.
- Pods consume them as **environment variables** (fixed at start) or **mounted files** (can update live).
- A Secret's values are **base64-encoded, not encrypted** — trivially decoded by anyone who can read it.
- To truly protect Secrets: **encryption at rest**, **RBAC**, keep them **out of Git**, and consider an
  **external secret manager**.
- ConfigMaps are limited to about **1 MiB** — for configuration, not bulk data.

# Flash Cards

Q: Why keep configuration in ConfigMaps/Secrets instead of in the image?
A: So one immutable image runs in every environment with different settings, and secrets are not embedded in the build artifact. Changing config becomes a config change, not a rebuild.

Q: Are the values in a Kubernetes Secret encrypted?
A: No — by default they are only base64-encoded, which is reversible, and stored unencrypted at rest in etcd. Anyone who can read the Secret can decode it instantly.

Q: What do you need to actually protect a Secret?
A: Enable encryption at rest for Secrets in etcd, restrict access with RBAC, keep Secrets out of Git, and consider an external secret manager (Vault, cloud KMS, External Secrets).

Q: What is the practical difference between injecting config as env vars vs. mounted files?
A: Environment variables are read once at container start and do not update if the source changes; mounted files are refreshed in the volume over time, so apps that re-read them can pick up changes without a restart.

Q: When would you use a ConfigMap vs. a Secret?
A: A ConfigMap for non-confidential settings (log level, URLs, flags); a Secret for sensitive data (passwords, tokens, keys, TLS certs). They have nearly identical shapes.

Q: What is the size limit of a ConfigMap, and what does that imply?
A: About 1 MiB. It is meant for configuration, not for shipping large files or datasets.

# Exercises

### Easy
Create a ConfigMap with two keys and consume both as environment variables in a Pod. Then change one
value and explain why the running Pod does not see the change until it restarts.

### Medium
Create a Secret with `--from-literal`, read it back with `-o yaml`, and decode one value with
`base64 -d`. Write one sentence explaining what this proves about Secret security.

### Challenging
Design a plan to store a database password safely for a production app. Address: keeping it out of Git,
encryption at rest, who may read it (RBAC), and how you would rotate it. Name one external tool you
could use.

# Further Reading

- Kubernetes — *ConfigMaps*: <https://kubernetes.io/docs/concepts/configuration/configmap/>
- Kubernetes — *Secrets*: <https://kubernetes.io/docs/concepts/configuration/secret/>
- Kubernetes — *Encrypting Confidential Data at Rest*: <https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/>
- Kubernetes — *Good practices for Kubernetes Secrets*: <https://kubernetes.io/docs/concepts/security/secrets-good-practices/>
