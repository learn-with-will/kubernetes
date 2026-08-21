---
id: lesson-22
slug: network-policies-and-pod-security
title: "Network Policies and Pod Security"
level: advanced
order: 22
duration: 22
tags:
  - network-policy
  - security
  - pod-security
  - isolation
  - least-privilege
summary: "Locking down traffic and workloads — NetworkPolicies that turn the default allow-all network into least-privilege allow rules (and why they need a CNI that enforces them), and Pod-level security: the Pod Security Standards enforced by Pod Security Admission, plus the securityContext settings that stop containers running as root or escalating privileges."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain the **default allow-all** network and how a **NetworkPolicy** restricts it.
- Read a NetworkPolicy and know it is an **additive allow** rule that requires an enforcing **CNI**.
- Write a **default-deny** policy and then allow specific traffic.
- Explain the **Pod Security Standards** and how **Pod Security Admission** enforces them.
- Harden a container with **securityContext** (non-root, no privilege escalation, drop capabilities).

# Why It Matters

By default, every Pod in a cluster can talk to every other Pod, and containers can run as **root** with
broad privileges. That is convenient and dangerous: one compromised Pod can reach everything and do
almost anything. Real clusters apply **least privilege** to the **network** (NetworkPolicies) and to
**workloads** (Pod security), shrinking the blast radius of any single compromise. These are the
controls auditors ask about and attackers exploit when they are missing.

# Concept Explanation

### The default network is allow-all

Out of the box, Kubernetes networking is **flat and permissive**: any Pod can connect to any other Pod
(across namespaces), and usually reach out of the cluster too. There is **no isolation by default** —
being in a different namespace does **not** stop traffic (recall Lesson 9). To restrict traffic, you add
**NetworkPolicies**.

### NetworkPolicies: additive allow, with a big caveat

A **NetworkPolicy** is a **namespaced** object that selects Pods (by label) and defines **allowed**
ingress and/or egress. The model has a specific shape:

- A policy **selects** Pods with `podSelector`. The moment a Pod is **selected by any policy** for a
  direction (Ingress or Egress), that direction switches to **default-deny** for that Pod — only what
  the policy's rules **allow** gets through.
- Policies are **additive allow** rules: there is no explicit "deny"; you deny by *not allowing*, and by
  selecting the Pod so the default becomes deny.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-web-to-api
  namespace: shop
spec:
  podSelector:
    matchLabels: { app: api }          # applies to api Pods
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector: { matchLabels: { app: web } }   # allow ONLY from web Pods
      ports:
        - { protocol: TCP, port: 8080 }
```

**The caveat that trips people up:** a NetworkPolicy does nothing unless your **CNI network plugin
enforces it** (Calico, Cilium, and others do; some plugins do not). Just like an Ingress needs a
controller (Lesson 14), a NetworkPolicy needs an **enforcer** — otherwise it is silently ignored.

A common, strong pattern is **default-deny then allow**:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: { name: default-deny-ingress, namespace: shop }
spec:
  podSelector: {}                  # selects ALL Pods in the namespace
  policyTypes: ["Ingress"]        # with no ingress rules → deny all ingress
```

Apply that, then add narrow `allow-…` policies for the traffic you actually need.

### Pod Security Standards and Admission

Restricting the network is half the story; you also restrict **what a container may do**. Kubernetes
defines three **Pod Security Standards**:

- **Privileged** — unrestricted (for trusted, system-level workloads).
- **Baseline** — blocks known privilege escalations; a sensible minimum.
- **Restricted** — heavily locked down to security best practices (non-root, no privilege escalation,
  dropped capabilities, etc.).

**Pod Security Admission (PSA)** is the built-in admission controller that **enforces** these standards
**per namespace**, via labels — it *warns*, *audits*, or *enforces* a chosen level:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: shop
  labels:
    pod-security.kubernetes.io/enforce: restricted   # reject Pods that violate "restricted"
```

(PSA replaced the older **PodSecurityPolicy**, which was removed as of **v1.25**.)

### securityContext: hardening a container

Whatever the namespace enforces, you set the actual behaviour with a **`securityContext`** on the Pod
or container:

```yaml
    securityContext:
      runAsNonRoot: true              # refuse to run as root
      runAsUser: 1000                 # a specific non-root UID
      allowPrivilegeEscalation: false # cannot gain more privileges than the parent
      readOnlyRootFilesystem: true    # the container FS is read-only
      capabilities:
        drop: ["ALL"]                 # drop all Linux capabilities, add back only if needed
```

These are the concrete knobs behind the "Restricted" standard: **don't run as root**, **don't allow
privilege escalation**, **drop capabilities**, and make the root filesystem **read-only** where
possible.

# Key Terminology

- **Allow-all (default) network** — every Pod can reach every other Pod until a policy restricts it.
- **NetworkPolicy** — a namespaced allow rule selecting Pods and permitting specific ingress/egress.
- **CNI plugin** — the network implementation that must *enforce* NetworkPolicies (Calico, Cilium, …).
- **Default-deny** — selecting Pods with no allow rules, so all traffic in that direction is blocked.
- **Pod Security Standards** — Privileged / Baseline / Restricted profiles.
- **Pod Security Admission (PSA)** — the controller enforcing those standards per namespace.
- **securityContext** — per-Pod/container security settings (non-root, no escalation, drop caps).

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Network isolation | Rely on the default (allow-all) | NetworkPolicies (default-deny + allow) | Add policies for real isolation; the default protects nothing. Requires an enforcing CNI. |
| Policy approach | Allow specific flows only | Default-deny then allow | Default-deny then allow is the safest baseline; ad-hoc allows can leave gaps. |
| Pod security level | Privileged | Baseline / Restricted | Restricted for normal apps; Baseline as a floor; Privileged only for trusted system workloads. |
| Running as root | Default (often root) | runAsNonRoot + drop caps | Non-root with dropped capabilities for anything untrusted — least privilege at the workload level. |

# Worked Example

Lock down an `api` service so only `web` may reach it, and run it as a hardened, non-root container:

```text
1. Apply "default-deny-ingress" in namespace shop  → every Pod's ingress is now denied by default.
2. Apply "allow-web-to-api"                         → api Pods accept ingress ONLY from web Pods on 8080.
     (Requires a CNI that enforces NetworkPolicy, e.g. Calico/Cilium — else it's ignored.)
3. Label namespace shop enforce: restricted         → Pods must meet the Restricted standard.
4. Give the api container a securityContext:
     runAsNonRoot, allowPrivilegeEscalation:false, drop ["ALL"] capabilities, readOnlyRootFilesystem.

Result: only web → api traffic is allowed, and even if api is compromised, it runs as a
non-root process with no extra capabilities — a much smaller blast radius.
```

Network least-privilege (who can talk) and workload least-privilege (what it can do) combine to contain
a breach.

# Real World Analogy

Two layers of building security. A default Kubernetes network is an **open-plan office** where anyone
can stroll to any desk. A **NetworkPolicy** installs **locked interior doors** that open only for the
people you name on the list (by label) — but the locks are inert unless the building actually has a
**security system installed** (an enforcing CNI); bolt them to a wall with no system behind them and
everyone still walks straight through. **Pod security** is the building's **safety code** for tenants:
no rewiring the mains yourself (no privilege escalation), no operating as the building superintendent
(no running as root), and only the tools you registered (dropped capabilities). The **fire marshal**
(Pod Security Admission) inspects each new tenant against the code and turns away any that violate it.

# Examples

## Example 1 — Basic: default-deny then allow

A namespace applies a default-deny-ingress policy, then a narrow policy allowing `web → api:8080`. Now
only web can reach api; everything else is blocked.

**Why this works:** selecting Pods with no allow rules flips them to deny; a targeted allow reopens
exactly the one flow you need.

## Example 2 — Real-world: enforcing non-root workloads

A platform team labels app namespaces with `enforce: restricted` and gives containers a securityContext
that runs non-root with dropped capabilities. Images that insist on root are caught at admission and
must be fixed.

**Why this works:** PSA enforces the standard cluster-side, and securityContext makes each container
comply — least privilege by default.

## Example 3 — Pitfall: a NetworkPolicy with no enforcing CNI

A team writes careful NetworkPolicies, but their network plugin does not enforce them. The policies
exist in the API but traffic flows freely — a false sense of security.

**Why this bites:** NetworkPolicies are only rules; an enforcing CNI must implement them. Verify your
plugin supports and enforces NetworkPolicy before relying on it.

# Common Mistakes

- **Assuming namespaces or defaults isolate traffic** — the network is allow-all until you add policies.
- **Writing NetworkPolicies without an enforcing CNI**, so they are silently ignored.
- **Running containers as root with full capabilities** instead of a hardened securityContext.
- **Expecting a NetworkPolicy "deny" rule** — there is none; you deny by selecting Pods and only
  allowing specific traffic.

# Best Practices

- Start namespaces with **default-deny**, then add **narrow allow** policies for required flows.
- Confirm your **CNI enforces NetworkPolicy** before depending on it.
- Enforce a **Pod Security Standard** (Baseline/Restricted) per namespace with **PSA**.
- Harden containers: **runAsNonRoot**, **allowPrivilegeEscalation: false**, **drop ["ALL"]**
  capabilities, **readOnlyRootFilesystem** where feasible.

# Summary

- The default network is **allow-all**; **NetworkPolicies** add **least-privilege** ingress/egress.
- NetworkPolicies are **additive allow** rules; selecting a Pod makes that direction **default-deny**,
  and they require an **enforcing CNI** to take effect.
- Use **default-deny then allow** as a safe baseline.
- **Pod Security Standards** (Privileged/Baseline/Restricted) are enforced per namespace by **Pod
  Security Admission** (which replaced PodSecurityPolicy).
- Harden workloads with **securityContext**: non-root, no privilege escalation, dropped capabilities,
  read-only root filesystem.

# Flash Cards

Q: What is the default network behaviour between Pods, and how do you restrict it?
A: By default any Pod can reach any other Pod (allow-all); you restrict traffic by adding NetworkPolicies, which define allowed ingress/egress for selected Pods.

Q: Why might a correct-looking NetworkPolicy have no effect?
A: NetworkPolicies are only rules; they need a CNI network plugin that enforces them (e.g. Calico, Cilium). If the plugin does not enforce NetworkPolicy, the policy is silently ignored.

Q: How do you create a default-deny for ingress in a namespace?
A: Apply a NetworkPolicy with podSelector: {} (all Pods) and policyTypes: [Ingress] but no ingress rules — selecting the Pods with nothing allowed denies all ingress.

Q: What are the three Pod Security Standards, and what enforces them?
A: Privileged (unrestricted), Baseline (blocks known escalations), and Restricted (best-practice hardening). Pod Security Admission enforces a chosen level per namespace via labels.

Q: Which securityContext settings harden a container?
A: runAsNonRoot (no root), allowPrivilegeEscalation: false, capabilities drop: ["ALL"], and readOnlyRootFilesystem — the concrete knobs behind the Restricted standard.

Q: Do NetworkPolicies have deny rules?
A: No — they are additive allow rules. You "deny" by selecting a Pod (which makes that direction default-deny) and then allowing only the specific traffic you want.

# Exercises

### Easy
Write a default-deny-ingress NetworkPolicy for a namespace, then a second policy allowing traffic to
`app: api` Pods only from `app: web` Pods on port 8080. Note the prerequisite for these to take effect.

### Medium
Write a container securityContext that runs as non-root, forbids privilege escalation, drops all
capabilities, and makes the root filesystem read-only. Explain what each setting prevents.

### Challenging
Design least-privilege for a three-tier app (web → api → db) in one namespace: which NetworkPolicies
you would create (default-deny plus allows), which Pod Security level you would enforce, and one gap
that would remain if the CNI did not enforce policies.

# Further Reading

- Kubernetes — *Network Policies*: <https://kubernetes.io/docs/concepts/services-networking/network-policies/>
- Kubernetes — *Pod Security Standards*: <https://kubernetes.io/docs/concepts/security/pod-security-standards/>
- Kubernetes — *Pod Security Admission*: <https://kubernetes.io/docs/concepts/security/pod-security-admission/>
- Kubernetes — *Configure a Security Context for a Pod or Container*: <https://kubernetes.io/docs/tasks/configure-pod-container/security-context/>
