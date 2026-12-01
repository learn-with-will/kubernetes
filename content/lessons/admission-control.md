---
slug: admission-control
title: "Admission control"
topic: security
kind: concept
summary: "The checkpoint after authorization: built-in admission controllers, mutating then validating, and the café's own rule as a ValidatingAdmissionPolicy."
goal: "Follow a request through authentication, authorization and admission, name built-in admission controllers, and write a policy with a binding."
requires: [rbac, pod-security, quotas-and-defaults]
api: ["ValidatingAdmissionPolicy", "ValidatingAdmissionPolicyBinding", "CEL"]
tags: [admission, policy, cel, security]
related: [pod-security, rbac, custom-resources]
---
## Why you need it

> **Key idea:** RBAC says **who** may create a Deployment; admission says **what** it may look like.

The kitchen team is allowed to create Deployments in its namespace. RBAC can't say "but only with a
version tag" or "but never with `latest`". The café learned in lesson 3.3 why `latest` hurts, and a rule
in a wiki is easy to forget.

Kubernetes checks rules like that in **admission control**, a step every write request passes after
authentication and authorization. You've already met several admission controllers without the name;
this lesson shows where they sit, and adds one of the café's own.

## The path of a request

> **Key idea:** authenticate, authorize, **admit**, then store.

The docs define an admission controller as code that intercepts requests to the API server "prior to
persistence of the resource, but after the request is authenticated and authorized". Following one
`kubectl apply`:

```sequence
@steps
actor you: kubectl | your request @amber
actor api: API server | checks in order @primary
actor etcd: etcd | storage @neutral
you -> api: create Deployment cafe-api
= The request arrives at the API server.
note api: authentication, then authorization
= Who is it (lesson 14.1)? May they create Deployments in this namespace (lesson 14.2)?
note api: mutating admission, then validating admission
= Admission controllers may first change the object, then accept or reject it.
api -> etcd: store the object
= Only an object that passed every step is stored.
api --> you: created, or forbidden with a reason
= Any rejection stops the whole request, with a message saying which rule refused it.
```

The docs describe the two admission phases: first **mutating** controllers run, which may change the
object; then **validating** ones, which may only accept or reject. If any controller in either phase
rejects the request, the whole request fails. Admission applies to creating, changing and deleting
objects; reading (`get`, `list`, `watch`) bypasses it.

## Built-in admission controllers

> **Key idea:** much of what you've learned **is** admission control.

The admission controllers are compiled into the API server and switched on by its administrator. The docs
list those enabled by default, among them several you've used:

- **LimitRanger**: fills in default requests and limits, and enforces min and max (lesson 10.3);
- **ResourceQuota**: refuses objects over the namespace's quota (lesson 10.3);
- **PodSecurity**: enforces the Pod Security Standards (lesson 14.3);
- **DefaultStorageClass**: gives a claim without a class the default one (lesson 11.3);
- **ServiceAccount**: assigns the `default` service account to Pods that name none (lesson 14.1).

Four more are extension points that run rules you define: **ValidatingAdmissionWebhook** and
**MutatingAdmissionWebhook** call your own HTTP service; **ValidatingAdmissionPolicy** and
**MutatingAdmissionPolicy** run rules written into the cluster as objects.

## ValidatingAdmissionPolicy

> **Key idea:** a rule written as a **CEL expression**, checked inside the API server.

A **ValidatingAdmissionPolicy** is stable since Kubernetes 1.30. The docs describe it as "a declarative,
in-process alternative to validating admission webhooks", with rules in **CEL**, the Common Expression
Language: short expressions that read the object and return true or false. No server of your own to run.

The café's rule, every Deployment's containers need a version tag that isn't `latest`:

```yaml
# k8s/policy-image-tags.yaml (part 1 of 2)
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: image-version-tags
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["deployments"]
  validations:
    - expression: >-
        object.spec.template.spec.containers.all(c,
          c.image.contains(':') && !c.image.endsWith(':latest'))
      message: "every container image needs a version tag, and not :latest"
```

`object` is the Deployment being created or changed; `containers.all(c, ...)` is true only if the
condition holds for every container. A policy does nothing until a **binding** says where and how to
apply it:

```yaml
# k8s/policy-image-tags.yaml (part 2 of 2)
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: image-version-tags-cafe
spec:
  policyName: image-version-tags
  validationActions: ["Deny"]
  matchResources:
    namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: cafe
```

With both applied to a Kubernetes 1.37 API server, `kubectl create deployment t1 --image=cafe-api:latest
-n cafe` was refused:

```text
deployments.apps "t1" is forbidden: ValidatingAdmissionPolicy 'image-version-tags' with binding 'image-version-tags-cafe' denied request: every container image needs a version tag, and not :latest
```

An image with no tag at all was refused the same way; `cafe-api:2.1` passed; and in the `default`
namespace, outside the binding, `latest` was still allowed. The rule is deliberately simple: an image
name with a registry port, such as `localhost:5000/cafe-api`, contains `:` and would slip through. A
production rule would check more carefully.

`validationActions` can also be `Warn` or `Audit`: a good way to roll a new rule out gently, the same
idea as Pod Security's warn mode.

## Beyond built-in policies

> **Key idea:** bigger rule sets often come from a **policy engine**.

Teams with many rules use admission webhooks, or third-party policy engines such as Kyverno or OPA
Gatekeeper, which run as webhooks with their own rule languages and libraries of ready-made policies. A
webhook is a server the API server must reach for every matching request, so its availability and
`failurePolicy` matter. For a handful of rules like the café's, a ValidatingAdmissionPolicy needs none of
that.

> **You might think:** RBAC can express rules about an object's contents.
>
> **Actually:** RBAC only sees who, which verb and which resource. Rules about what's **inside** the
> object belong to admission control.

## Common mistakes

- **A policy without a binding.** It is stored but checks nothing.
- **Matching only Pods, or only Deployments.** Pods created by Deployments, StatefulSets and Jobs are also
  Pods; decide which level to check, and check consistently.
- **`Deny` on day one.** Start with `Warn` to see what would break.
- **A webhook as a single point of failure.** If it's down and `failurePolicy` is `Fail`, matching requests
  fail.

## Recap

- Requests go through authentication, authorization, mutating admission, validating admission, then
  storage; reads skip admission.
- Built-in admission controllers include LimitRanger, ResourceQuota, PodSecurity, DefaultStorageClass and
  ServiceAccount.
- A ValidatingAdmissionPolicy (stable since 1.30) is a CEL rule; a binding applies it with Deny, Warn or
  Audit.
- The café denies Deployments whose images lack a version tag or use `latest`.
- Webhooks and policy engines handle larger rule sets, at the cost of running a server.

**You now know every checkpoint a request passes.** Next, chapter 15 controls where Pods run, starting with
lesson 15.1: node selection.
