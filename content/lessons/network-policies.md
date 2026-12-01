---
slug: network-policies
title: "Network policies"
topic: security
kind: task
summary: "Decide which of the café's Pods may talk to which: default-deny, then website to API to database, how policies add up, DNS, and plugin support."
goal: "Write a default-deny policy and allow rules for the café's three tiers, explain how policies combine, keep DNS working with egress rules, and test the result."
requires: [labels-and-selectors, services, namespaces]
api: ["kind: NetworkPolicy", "podSelector", "policyTypes"]
tags: [network-policies, security, networking, zero-trust]
related: [pod-security, services, service-discovery]
---
## Why you need it

> **Key idea:** by default, **every** Pod can reach every other Pod.

The café's database should only hear from the API. Yet nothing in the cluster stops the website, a
broken test Pod, or something an attacker managed to start, from connecting to `cafe-db:5432` and trying
passwords. The docs put the default plainly: a Pod is "non-isolated" for both directions, and "all
inbound connections are allowed".

A **NetworkPolicy** narrows that down, Pod by Pod, using labels. For the café the goal is simple: the
outside world may reach the website, the website may reach the API, the API may reach the database, and
nothing else.

## Network policies

> **Key idea:** a policy **selects** Pods and lists what may connect to them.

> **NetworkPolicy:** an object that controls which network connections are allowed to and from the Pods
> it selects, at the level of IP addresses and ports.

Three rules from the docs explain almost everything:

- **Isolation starts with the first policy.** A Pod is isolated for incoming traffic as soon as any policy
  with `Ingress` in its `policyTypes` selects it. From then on, only what some policy allows may connect.
- **Policies add up.** They "do not conflict; they are additive": the allowed connections are the union of
  all policies that apply, so their order doesn't matter.
- **Both ends must agree.** A connection needs to be allowed by the egress side of the source and the
  ingress side of the destination.

And one condition: the docs say your cluster "must use a network plugin that supports NetworkPolicy
enforcement". Without such a plugin, policies are accepted and **ignored**. kind's default plugin has
supported them since kind v0.24.0, whose release notes list "network policy support". Many managed
clusters need it switched on or a different plugin; check before you rely on it.

## Default deny

> **Key idea:** start by allowing **nothing** in, then open what's needed.

This policy is the docs' "default deny all ingress traffic" example, placed in the café's namespace:

```yaml
# k8s/network-policies.yaml (part 1 of 3)
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-ingress
  namespace: cafe
spec:
  podSelector: {}
  policyTypes:
    - Ingress
```

`podSelector: {}` selects every Pod in the namespace. It has no `ingress` rules, so it allows nothing: all
the café's Pods are now isolated for incoming traffic.

## Allowing the café's traffic

> **Key idea:** each tier allows only the tier **in front of** it.

```yaml
# k8s/network-policies.yaml (part 2 of 3)
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-from-web
  namespace: cafe
spec:
  podSelector:
    matchLabels:
      app: cafe-api
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: cafe-web
      ports:
        - port: 3000
```

The API Pods accept connections on port 3000 only from Pods labelled `app: cafe-web` in the same
namespace. Note the port: in an ingress rule it is a port on the **selected Pods** (3000), not the
Service's port (80). `kubectl explain networkpolicy.spec.ingress.ports.port` describes it as a port on a
Pod.

```yaml
# k8s/network-policies.yaml (part 3 of 3)
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: db-from-api-and-jobs
  namespace: cafe
spec:
  podSelector:
    matchLabels:
      app: cafe-db
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: cafe-api
        - podSelector:
            matchExpressions:
              - key: batch.kubernetes.io/job-name
                operator: Exists
      ports:
        - port: 5432
```

The database also accepts the migration and report Jobs (chapter 12): Kubernetes labels every Job's Pods
with `batch.kubernetes.io/job-name`, as a 1.37 API server showed for the migration Job, so a set-based
selector (lesson 5.3) catches them all. Two entries in `from` mean either one; both conditions in one
entry would mean both.

The website needs one more policy, `web-from-anywhere`: `podSelector` with `app: cafe-web` and an
`ingress` rule that has only `ports: [{port: 80}]` and no `from`, which allows any source on port 80,
including the Gateway's proxy, whose source address the docs say may be a load balancer's or a node's.
All four policies passed validation on a Kubernetes 1.37 API server.

## Egress and DNS

> **Key idea:** blocking outgoing traffic also blocks **name lookups**.

The café's policies only restrict incoming traffic, so Pods can still connect out. You can isolate egress
too (`policyTypes: [Egress]`), and the docs give a warning: a default-deny egress policy "also blocks DNS
traffic". Every Pod that looks up `cafe-db` or `cafe-api` then fails, unless a policy allows egress to the
cluster's DNS on port 53. Add egress rules only with that allowance in place.

## Try it

**Step 1.** Apply `k8s/network-policies.yaml` (all four policies) and list them with `kubectl get
networkpolicy -n cafe`.

**Step 2.** The café still works through the Gateway: the website reaches the API, the API reaches the
database.

**Step 3.** Test a forbidden path from a throwaway Pod, which has none of the allowed labels:

```bash
kubectl run -it --rm --restart=Never probe --image=busybox:1.36 -n cafe -- nc -z -w 3 cafe-db 5432
```

With an enforcing plugin, the connection times out. Delete `db-from-api-and-jobs` and try again: now it
succeeds, which shows the policy was doing the blocking.

> **You might think:** a NetworkPolicy works on any cluster.
>
> **Actually:** it's only enforced by a network plugin that supports it. Elsewhere it's stored and
> silently ignored, so test it.

## Common mistakes

- **No enforcing plugin.** Policies exist but block nothing. Test with a throwaway Pod.
- **The Service port instead of the Pod port.** Policies match port 3000, not 80.
- **Default-deny egress without DNS.** Every name lookup fails.
- **Forgetting Jobs and probes' sources.** New clients of the database, such as Jobs, need their own allow
  rule.

## Recap

- By default all Pods accept all traffic; a policy selecting a Pod isolates it for that direction.
- Policies are additive; both the source's egress and the destination's ingress must allow a connection.
- The café: default-deny ingress, then website from anywhere, API from website, database from API and Jobs.
- Policies use Pod labels and Pod ports.
- Egress isolation also blocks DNS unless allowed; enforcement depends on the network plugin.

**You now know how to fence the café's Pods off from each other.** Next, lesson 14.5 looks at the last
checkpoint every request passes: admission control.
