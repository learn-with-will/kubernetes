---
id: lesson-17
slug: rbac-and-security
title: "RBAC and Cluster Security"
level: advanced
order: 17
duration: 22
tags:
  - rbac
  - security
  - roles
  - serviceaccount
  - authorization
summary: "How Kubernetes controls who can do what — authentication versus authorization, and Role-Based Access Control (RBAC): Roles and ClusterRoles that grant sets of verbs on resources, RoleBindings and ClusterRoleBindings that assign them to users, groups, and ServiceAccounts, all under the principle of least privilege."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Distinguish **authentication** (who you are) from **authorization** (what you may do).
- Explain **RBAC** and its four objects: **Role**, **ClusterRole**, **RoleBinding**, **ClusterRoleBinding**.
- Read an RBAC rule (**apiGroups**, **resources**, **verbs**) and know it is **allow-only**.
- Explain what a **ServiceAccount** is and how Pods use one.
- Apply the **principle of least privilege** to a real workload.

# Why It Matters

A cluster runs many teams' workloads and holds real secrets. Without access control, any user or Pod
could read every Secret, delete any Deployment, or take over the cluster. **RBAC** is how Kubernetes
grants each identity exactly the permissions it needs — no more. Getting it right is the core of
cluster security; getting it wrong (over-broad roles, `cluster-admin` everywhere) is how breaches
spread. This lesson gives you the model and the habits.

# Concept Explanation

### Authentication vs. authorization

Two separate questions guard every API request:

- **Authentication** — *who are you?* The API server verifies your identity (a client certificate, a
  token, an OIDC login). Kubernetes does not have built-in "user" objects; identity comes from these
  external methods.
- **Authorization** — *what are you allowed to do?* Once you are authenticated, an **authorizer**
  decides whether you may perform this action. The main authorizer is **RBAC**.

RBAC is about the second question.

### The four RBAC objects

RBAC pairs a **set of permissions** with the **identities that get them**:

- **Role** — a set of permissions **within one namespace**.
- **ClusterRole** — a set of permissions that are **cluster-wide**, or that apply to **cluster-scoped**
  resources (Nodes, PersistentVolumes) and non-resource URLs.
- **RoleBinding** — grants a Role (or a ClusterRole) to **subjects within a namespace**.
- **ClusterRoleBinding** — grants a ClusterRole to subjects **across the whole cluster**.

A neat detail: a **RoleBinding can reference a ClusterRole**, applying that ClusterRole's permissions
**only within the binding's namespace** — a common way to reuse one ClusterRole per namespace.

### Reading a rule

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  namespace: shop
  name: pod-reader
rules:
  - apiGroups: [""]              # "" is the core group (Pods, Services, ...)
    resources: ["pods"]
    verbs: ["get", "list", "watch"]
```

- **apiGroups** — which API group the resources are in (`""` is core).
- **resources** — which kinds (`pods`, `deployments`, `secrets`, …).
- **verbs** — which actions (`get`, `list`, `watch`, `create`, `update`, `patch`, `delete`).

Crucially, **RBAC rules are allow-only and additive** — there is **no deny rule**. A subject can do an
action if *any* binding grants it; you restrict access by granting less, not by writing denials.

### Binding it to a subject

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: read-pods
  namespace: shop
subjects:
  - kind: ServiceAccount        # the identity being granted
    name: my-app
    namespace: shop
roleRef:
  kind: Role
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

**Subjects** are **users**, **groups**, or **ServiceAccounts**.

### ServiceAccounts: identities for Pods

A **ServiceAccount** is an identity for **processes running in the cluster** (as opposed to human
users). Every Pod runs as a ServiceAccount — the namespace's **default** one unless you specify
another — and can use its token to call the API server. So when your app needs to talk to Kubernetes
(list Pods, read a ConfigMap), you give **its ServiceAccount** a narrowly scoped Role.

The security implication: the **default** ServiceAccount should have **minimal** permissions, and you
should create **dedicated** ServiceAccounts with least-privilege Roles for apps that need API access —
and disable token automounting for apps that need none.

### Least privilege in practice

- Grant the **narrowest** Role that works (specific verbs on specific resources), scoped to a
  **namespace** where possible.
- Avoid the built-in **`cluster-admin`** for anything but true administration.
- Give each app its **own ServiceAccount**; never share one broad account.
- Prefer **Roles** over **ClusterRoles** unless the resource is genuinely cluster-scoped.

# Key Terminology

- **Authentication** — verifying identity (who you are).
- **Authorization** — deciding what you may do; RBAC is the main authorizer.
- **Role / ClusterRole** — a set of permissions, namespaced / cluster-wide.
- **RoleBinding / ClusterRoleBinding** — grants a role to subjects, in a namespace / cluster-wide.
- **Verb** — an action (get, list, watch, create, update, patch, delete).
- **Subject** — a user, group, or ServiceAccount that a binding grants permissions to.
- **ServiceAccount** — an identity for Pods/processes to authenticate to the API.
- **Least privilege** — grant only the permissions actually needed.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Scope of permissions | Role (namespaced) | ClusterRole (cluster-wide) | Prefer Role; use ClusterRole only for cluster-scoped resources or when a role is truly needed everywhere. |
| App identity | Default ServiceAccount | Dedicated ServiceAccount | A dedicated SA with a minimal Role for each app; keep the default SA unprivileged. |
| Granting admin | cluster-admin | A tailored Role | Tailor a Role to the exact verbs/resources needed; reserve cluster-admin for real administrators. |
| Reusing a role per namespace | Many Roles | One ClusterRole + per-namespace RoleBindings | Define once as a ClusterRole, bind it per namespace with RoleBindings. |

# Worked Example

Give an app read-only access to Pods in its namespace — and nothing else:

```text
1. Create a ServiceAccount "my-app" in namespace "shop".
2. Create a Role "pod-reader" (verbs get/list/watch on pods) in "shop".
3. Create a RoleBinding tying "my-app" → "pod-reader".
4. Set the Pod's spec.serviceAccountName: my-app

Result:
  • The app can `kubectl get pods` in shop (via its token).
  • It CANNOT read Secrets, touch other namespaces, or delete anything — no rule grants it.
  • Because RBAC is allow-only, the absence of a rule IS the restriction.
```

Least privilege achieved: the app has exactly the one capability it needs.

# Real World Analogy

RBAC is a building's **keycard system**. **Authentication** is the guard confirming your identity at
the door; **authorization** is what your keycard actually opens. A **Role** is a keycard that opens
specific rooms **on one floor** (a namespace); a **ClusterRole** opens rooms **throughout the
building** (or the shared facilities like the roof and boiler room — the cluster-scoped resources). A
**RoleBinding** is the act of **handing a specific person that keycard**. A **ServiceAccount** is the
badge you issue to a **robot** (an automated process) rather than a person. And critically, there are
**no "deny" cards**: you are never *blocked* from a room — you simply are not *given* a card for it.
Security comes from handing out the fewest cards that let people do their jobs.

# Examples

## Example 1 — Basic: read-only Pods for one app

An app's ServiceAccount gets a Role allowing only `get/list/watch` on `pods` in its namespace. It can
list Pods and nothing else.

**Why this works:** the Role grants exactly the verbs/resources needed, and RBAC's allow-only model
means everything else is implicitly denied.

## Example 2 — Real-world: one ClusterRole reused per team namespace

A platform team defines a single `developer` ClusterRole and, for each team's namespace, a RoleBinding
that grants it there. One definition, consistent per-namespace access, no cluster-wide grant.

**Why this works:** a RoleBinding referencing a ClusterRole applies those permissions only in the
binding's namespace, avoiding both duplication and over-broad ClusterRoleBindings.

## Example 3 — Pitfall: binding cluster-admin to the default ServiceAccount

To "make it work", someone gives the default ServiceAccount `cluster-admin` via a ClusterRoleBinding.
Now every Pod in that namespace can do anything to the whole cluster — a single compromised Pod owns
everything.

**Why this bites:** RBAC is additive and there is no deny; an over-broad grant cannot be "walled off".
Grant narrowly from the start and keep the default SA unprivileged.

# Common Mistakes

- **Using `cluster-admin`** (or broad ClusterRoleBindings) instead of a tailored Role.
- **Granting the default ServiceAccount** wide permissions instead of using dedicated, minimal SAs.
- **Expecting a deny rule** — RBAC is allow-only; restrict by granting less.
- **Reaching for a ClusterRole** when a namespaced Role would do.

# Best Practices

- Apply **least privilege**: the narrowest verbs/resources, scoped to a namespace where possible.
- Give each app a **dedicated ServiceAccount** with a minimal Role; keep the **default** SA unprivileged.
- Reserve **`cluster-admin`** for real administrators; audit ClusterRoleBindings.
- Reuse a **ClusterRole** across namespaces with per-namespace **RoleBindings** rather than one
  cluster-wide binding.

# Summary

- **Authentication** verifies identity; **authorization** (**RBAC**) decides what that identity may do.
- **Role/ClusterRole** define permissions (namespaced/cluster-wide); **RoleBinding/ClusterRoleBinding**
  grant them to **subjects** (users, groups, **ServiceAccounts**).
- Rules list **apiGroups**, **resources**, and **verbs**, and are **allow-only and additive** — there is
  **no deny**.
- A **ServiceAccount** is a Pod's identity to the API; give apps dedicated, minimal ones.
- Follow **least privilege**: narrow Roles, dedicated ServiceAccounts, and `cluster-admin` only for real
  admins.

# Flash Cards

Q: What is the difference between authentication and authorization?
A: Authentication verifies who you are (certificate, token, OIDC); authorization decides what you may do. RBAC is the main authorizer for the second question.

Q: What are the four RBAC objects?
A: Role and ClusterRole (permission sets, namespaced or cluster-wide) and RoleBinding and ClusterRoleBinding (which grant those permissions to subjects, in a namespace or cluster-wide).

Q: Are RBAC rules allow or deny based?
A: Allow-only and additive — there is no deny rule. A subject can do an action if any binding grants it; you restrict access by granting fewer permissions.

Q: What is a ServiceAccount and who uses it?
A: An identity for processes running in the cluster (Pods), used to authenticate to the API server. Every Pod runs as a ServiceAccount — the default one unless you specify another.

Q: How can you reuse one ClusterRole for many namespaces without granting it cluster-wide?
A: Reference the ClusterRole from a RoleBinding in each namespace; its permissions then apply only within that namespace, not cluster-wide.

Q: Why is binding cluster-admin to the default ServiceAccount dangerous?
A: Every Pod in that namespace could then do anything to the whole cluster, so one compromised Pod owns everything. Grant narrow, dedicated permissions instead.

# Exercises

### Easy
Write a Role that allows only `get` and `list` on `configmaps` in a namespace, and a RoleBinding that
grants it to a ServiceAccount named `reader`. Identify the verbs and the subject.

### Medium
Explain why RBAC being "allow-only, additive" means you cannot fix an over-broad grant by adding a
deny rule. Describe the correct way to reduce a subject's access.

### Challenging
An app needs to read ConfigMaps and create Jobs in its own namespace, and nothing else. Design the
ServiceAccount, Role (apiGroups/resources/verbs), and RoleBinding, and explain how you would verify it
has no other access.

# Further Reading

- Kubernetes — *Using RBAC Authorization*: <https://kubernetes.io/docs/reference/access-authn-authz/rbac/>
- Kubernetes — *Authenticating*: <https://kubernetes.io/docs/reference/access-authn-authz/authentication/>
- Kubernetes — *Configure Service Accounts for Pods*: <https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/>
- Kubernetes — *Authorization Overview*: <https://kubernetes.io/docs/reference/access-authn-authz/authorization/>
