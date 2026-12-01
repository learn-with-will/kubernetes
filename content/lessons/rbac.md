---
slug: rbac
title: "RBAC"
topic: security
kind: task
summary: "Decide who may do what in the café's cluster: Roles and bindings, read-only access for the kitchen team, built-in roles, and kubectl auth can-i."
goal: "Write a Role and a RoleBinding, choose between namespaced and cluster-wide roles, give the kitchen team read-only access, and check with can-i."
requires: [authentication-and-kubeconfig, namespaces]
api: ["kind: Role", "kind: RoleBinding", "kubectl auth can-i"]
tags: [rbac, authorization, roles, least-privilege]
related: [authentication-and-kubeconfig, secrets, admission-control]
---
## Why you need it

> **Key idea:** knowing who someone is says nothing yet about what they **may** do.

The kitchen team wants to see whether the café's API is healthy at lunchtime: list its Pods, read their
logs. They should not be able to delete anything, scale anything, or read the database password. So far,
everyone with a kubeconfig for the café's cluster has been an administrator.

Kubernetes decides permissions with **RBAC**, role-based access control: you describe permissions in a
**role**, and give the role to people or programs with a **binding**.

## Roles

> **Key idea:** a role is a list of **verbs** on **resources**.

```yaml
# k8s/kitchen-rbac.yaml (part 1 of 2)
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: cafe-viewer
  namespace: cafe
rules:
  - apiGroups: [""]
    resources: ["pods", "pods/log", "services"]
    verbs: ["get", "list", "watch"]
  - apiGroups: ["apps"]
    resources: ["deployments"]
    verbs: ["get", "list", "watch"]
```

- **`apiGroups`**: the group of each resource (lesson 5.2); `""` is the core group of Pods and Services,
  `apps` the group of Deployments.
- **`resources`**: object types, plus sub-resources such as `pods/log` for reading logs.
- **`verbs`**: what may be done: `get`, `list`, `watch` to read; `create`, `update`, `patch`, `delete` to
  change.

The docs give the key rule: permissions are "purely additive (there are no 'deny' rules)". You can't say
"everything except Secrets"; you list what's allowed, and everything else is refused.

A **Role** applies within one namespace. A **ClusterRole** is cluster-wide: for cluster-scoped resources
such as nodes, or to define a role once and use it in many namespaces.

## Bindings

> **Key idea:** a binding gives a role to **subjects**: users, groups or service accounts.

```yaml
# k8s/kitchen-rbac.yaml (part 2 of 2)
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: kitchen-views-cafe
  namespace: cafe
subjects:
  - kind: Group
    name: kitchen
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: Role
  name: cafe-viewer
  apiGroup: rbac.authorization.k8s.io
```

The subject is a **group**, `kitchen`: whoever logs in with that group (lesson 14.1) gets the role, and
nobody has to edit the binding when the team changes. A subject can also be a `User`, or a
`ServiceAccount` with its namespace.

A **RoleBinding** grants within its namespace; a **ClusterRoleBinding** grants everywhere. A RoleBinding may
also refer to a ClusterRole, which grants that ClusterRole's permissions in the binding's namespace only. The
binding's `roleRef` can't be changed afterwards: delete and recreate the binding.

## Try it

> **Key idea:** `kubectl auth can-i` asks the API server **before** you find out the hard way.

**Step 1.** Apply both objects: `kubectl apply -f k8s/kitchen-rbac.yaml`.

**Step 2.** Ask what a kitchen member may do. A Kubernetes 1.37 API server (with RBAC switched on)
answered these questions for a user `anna` in the group `kitchen`:

```bash
kubectl auth can-i list pods -n cafe --as=anna --as-group=kitchen
kubectl auth can-i delete pods -n cafe --as=anna --as-group=kitchen
```

| Question | Answer |
|---|---|
| list pods in `cafe` | yes |
| get pods/log in `cafe` | yes |
| delete pods in `cafe` | no |
| get secrets in `cafe` | no |
| create deployments in `cafe` | no |
| list pods in `default` | no |

`--as` and `--as-group` **impersonate** someone: you need permission to do that, which administrators have.
And when Anna actually tries to delete a Pod, she gets:

```text
Error from server (Forbidden): pods "x" is forbidden: User "anna" cannot delete resource "pods" in API group "" in the namespace "cafe"
```

`kubectl auth can-i --list -n cafe --as=anna --as-group=kitchen` shows everything she may do there.

## Built-in roles

> **Key idea:** start from the **default** roles before writing your own.

Every cluster comes with user-facing ClusterRoles, which the 1.37 API server listed as `view`, `edit`,
`admin` and `cluster-admin`. The docs describe **`view`** as read-only access to most objects in a
namespace, and point out that it deliberately does **not** include Secrets: reading them would reveal
service account credentials, "a form of privilege escalation". A RoleBinding of `view` in `cafe` is often
all a team like the kitchen needs.

## Least privilege

> **Key idea:** give the **smallest** permissions that do the job.

From the docs' good practices:

- **Avoid wildcards** (`*`) for resources and verbs: they also grant every resource added to the cluster
  later.
- **Don't use `cluster-admin`** except where specifically needed, and avoid the `system:masters` group:
  its members "bypass all RBAC rights checks", and removing bindings doesn't take that away.
- **Treat "may create Pods" as powerful.** The docs warn that permission to create workloads in a namespace
  "implicitly grants access to many other resources" there, such as Secrets, because a Pod can mount them.

> **You might think:** you can grant everything and then deny the dangerous parts.
>
> **Actually:** RBAC has no deny rules. Permissions only add up, so start from nothing and add.

## Common mistakes

- **A Role where a ClusterRole is needed.** Nodes and namespaces are cluster-scoped; a Role can't grant them.
- **The wrong `apiGroups`.** Deployments are in `apps`, not `""`; the rule silently doesn't match.
- **Forgetting sub-resources.** Reading logs needs `pods/log`; `kubectl exec` needs `pods/exec`.
- **`edit` for a team that only needs to look.** Use `view`, or your own read-only Role.

## Recap

- A Role (namespaced) or ClusterRole (cluster-wide) lists verbs on resources; permissions only add up.
- A RoleBinding or ClusterRoleBinding gives a role to users, groups or service accounts.
- `kubectl auth can-i` (with `--as`, `--as-group`, `--list`) checks permissions before anyone hits them.
- Built-in roles `view`, `edit`, `admin`, `cluster-admin`; `view` excludes Secrets on purpose.
- Least privilege: no wildcards, no casual `cluster-admin`, and care with permission to create Pods.

**You now know how to decide who may do what.** Next, lesson 14.3 limits what the café's Pods themselves may
do on their nodes.
