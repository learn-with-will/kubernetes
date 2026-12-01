---
slug: pod-security
title: "Pod security"
topic: security
kind: task
summary: "Limit what the café's containers may do on their nodes: a securityContext that drops root and privileges, and the Pod Security Standards enforced per namespace."
goal: "Write a securityContext that passes the restricted standard, enforce it on a namespace, and explain why a failing Deployment gets no Pods."
requires: [rbac, deployments-and-replicasets, volumes]
api: ["securityContext", "pod-security.kubernetes.io/enforce", "runAsNonRoot"]
tags: [security, securitycontext, pod-security-standards, hardening]
related: [rbac, admission-control, network-policies]
---
## Why you need it

> **Key idea:** if an attacker gets into a container, its settings decide **how far** they get.

RBAC (lesson 14.2) controls what people and service accounts may ask the API server. But a container
also has power on its node: by default, the café's API container runs as `root`, may gain more privileges,
and has a set of Linux capabilities (special rights of the root user) it never uses. A bug in a library
the API uses could hand all that to an attacker.

The Docker course hardened the image; Kubernetes adds two layers: a **securityContext** in each Pod, and
**Pod Security Standards** that a namespace can enforce, so nobody can skip the first.

## securityContext

> **Key idea:** say **who** the container runs as and **what** it may do.

A `securityContext` can be set for the whole Pod and for each container. For the café's API:

```yaml
# k8s/api-deployment.yaml (part)
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: api
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
```

- **`runAsUser: 1000`** runs the process as the `node` user, which the official Node.js image documents
  as UID 1000 (the Docker course's lesson on non-root containers). **`runAsNonRoot: true`** makes the
  kubelet refuse to start the container if it would run as root anyway.
- **`seccompProfile: RuntimeDefault`** applies the container runtime's default filter of Linux system
  calls.
- **`allowPrivilegeEscalation: false`** stops a process from gaining more privileges than its parent.
- **`capabilities.drop: ["ALL"]`** removes every special capability; the API needs none to serve HTTP
  on port 3000.
- **`readOnlyRootFilesystem: true`** makes the container's own files read-only. The café's API writes
  no files; an app that needs scratch space gets an `emptyDir` mounted where it writes (lesson 11.1).

The `wait-for-db` init container from lesson 11.2 needs the same container settings; the PostgreSQL
image has its own needs, so check its documentation before hardening it the same way.

## Pod Security Standards

> **Key idea:** three **levels**, from anything goes to fully hardened.

The docs define three Pod Security Standards:

| Level | In the docs' words |
|---|---|
| Privileged | "unrestricted policy, providing the widest possible level of permissions" |
| Baseline | "prevents known privilege escalations"; allows the default Pod configuration |
| Restricted | "heavily restricted policy, following current Pod hardening best practices" |

The café's application Pods should meet **restricted**: the securityContext above is exactly what it
asks for.

## Enforcing them

> **Key idea:** a namespace **label** turns a standard on.

Kubernetes has a built-in **Pod Security admission** controller, stable since 1.25, that checks Pods
against a level. You choose per namespace, with labels of the form
`pod-security.kubernetes.io/<MODE>: <LEVEL>`, and three modes:

- **`enforce`**: violating Pods are rejected;
- **`audit`**: violations are noted in the audit log, but allowed;
- **`warn`**: the user sees a warning, but the request is allowed.

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: cafe
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/warn: restricted
```

A `<MODE>-version` label can pin the rules to a Kubernetes version; without it, `latest` applies.

## The surprise with Deployments

> **Key idea:** `enforce` checks **Pods**, not Deployments.

Here is what a Kubernetes 1.37 API server did with the café's Track 2 API Deployment, which has no
securityContext, in a namespace labelled as above. It accepted the Deployment, with a warning that began:

```text
Warning: would violate PodSecurity "restricted:latest": allowPrivilegeEscalation != false (containers "wait-for-db", "api" must set securityContext.allowPrivilegeEscalation=false), ...
deployment.apps/cafe-api created
```

The docs explain why: warn and audit modes are applied to workload objects to catch problems early, but
"enforce mode is **not** applied to workload resources, only to the resulting pod objects". So the
Deployment exists, and its ReplicaSet's Pods are then refused. A Pod created directly was rejected with
`pods "p" is forbidden: violates PodSecurity "restricted:latest": ...`, followed by the same list. The
Deployment just shows `0` ready, with a `FailedCreate` reason, like a quota problem (lesson 10.3).

That's why the namespace above also sets `warn`: you see the problem when you apply, not later. With the
securityContext from this lesson, the same API server created the Pod without any warning.

> **You might think:** if `kubectl apply` printed `created`, the Pods are coming.
>
> **Actually:** under `enforce`, a non-compliant Deployment is created but its Pods are refused. Read
> the warnings.

## Try it

**Step 1.** Add the two labels to `k8s/namespace.yaml` and apply it. Existing Pods keep running; the
check applies to new ones.

**Step 2.** Run `kubectl rollout restart deployment/cafe-api -n cafe` before adding the securityContext:
the new ReplicaSet can't create Pods, and the old Pods keep serving (lesson 6.2). `kubectl describe
replicaset -n cafe -l app=cafe-api` shows the refusals.

**Step 3.** Add the securityContext to the API (and to its init container), apply, and watch the rollout
finish. Do the same for the website: the nginx image needs its own changes to run as non-root, so check its
documentation.

## Common mistakes

- **`runAsNonRoot` without a non-root user.** If the image runs as root, the kubelet refuses to start the
  container. Set `runAsUser`, or use an image with a non-root `USER`.
- **`readOnlyRootFilesystem` for an app that writes.** Mount an `emptyDir` where it writes.
- **Only `enforce`, no `warn`.** Deployments are accepted silently and get no Pods.
- **Forgetting init containers.** They are checked like any other container.

## Recap

- A securityContext sets the user, seccomp profile, privilege escalation, capabilities and a read-only root
  file system.
- Pod Security Standards: Privileged, Baseline, Restricted; the café's Pods aim for Restricted.
- Namespace labels `pod-security.kubernetes.io/<mode>: <level>` with modes enforce, audit and warn.
- Enforce applies to Pods only: a non-compliant Deployment is created, but its Pods are refused.
- Add `warn` next to `enforce` to see problems when you apply.

**You now know how to keep the café's containers from doing more than they should.** Next, lesson 14.4
limits which Pods may talk to which: network policies.
