---
slug: manifests
title: "Manifests"
topic: objects-and-manifests
kind: task
summary: "What every manifest contains, spec versus status, API groups and versions, generating a starter file, and applying a folder of manifests safely with diff."
goal: "Name a manifest's required fields, tell spec from status, generate a starter manifest, check fields with explain, preview with kubectl diff and apply a folder."
requires: [yaml-for-kubernetes, kubectl]
api: ["kubectl apply -f", "kubectl diff", "--dry-run=client -o yaml"]
tags: [manifests, objects, spec, status, apply, diff]
related: [yaml-for-kubernetes, labels-and-selectors, deployments-and-replicasets]
---
## Why you need it

> **Key idea:** the manifests in Git **are** the café's cluster, written down.

So far you've applied one Pod file. Soon the café will have a dozen: the API, the website, their
Services, settings, the database. Those files are the desired state from lesson 1.1. If the cluster
is deleted, they rebuild it; if someone asks "what runs in production?", they answer.

That only works if you know what a manifest must contain, how Kubernetes adds its own part, and how
to change things without surprises.

## Objects

> **Key idea:** a Kubernetes object is a **record of intent**.

The docs describe an object as "a 'record of intent'": once you create it, Kubernetes "will
constantly work to ensure that the object exists". A Pod, a Deployment, a namespace: each is an
object stored by the API server. A **manifest** is a file describing one or more objects.

Every object in a manifest needs four fields:

| Field | What it says |
|---|---|
| `apiVersion` | which version of the Kubernetes API to use |
| `kind` | what kind of object this is |
| `metadata` | data that identifies it: a `name`, optional `namespace` and labels |
| `spec` | the state you want |

## Spec and status

> **Key idea:** you write the **spec**; Kubernetes writes the **status**.

Almost every object has two parts. The **spec** is the desired state, which you provide. The
**status** is the current state, which Kubernetes and its components fill in and keep up to date.
The control plane keeps working to make the status match the spec: that is reconciliation from
lesson 1.1, written into every object.

You can see both in `kubectl get pod cafe-api -o yaml`. Besides your `spec`, the stored object has:

- extra `metadata` added by the API server, such as a unique `uid`, a `creationTimestamp` and a
  `resourceVersion`;
- defaults for fields you left out, such as `restartPolicy: Always`;
- a `status` section, for example `phase: Pending` and, once running, the Pod's IP.

Never copy a `status` section into your own files: it isn't yours to set.

## API groups and versions

> **Key idea:** `apiVersion` is **group/version**, or just a version for the core types.

Kubernetes's types are organised into **API groups**. The original core types have no group name, so
their `apiVersion` is just `v1`: Pods, Services, namespaces. Newer types belong to a named group:
Deployments are in `apps`, so they are `apps/v1`. The `APIVERSION` column of `kubectl
api-resources` (lesson 3.2) gives the right value for every type.

## Try it

**Step 1. Generate a starter file.** Typing manifests from memory leads to typos. kubectl can write
a skeleton for you without creating anything:

```bash
kubectl run cafe-api --image=cafe-api:1.0 --port=3000 --dry-run=client -o yaml
```

kubectl 1.37 prints:

```yaml
# kubectl run ... --dry-run=client -o yaml (output)
apiVersion: v1
kind: Pod
metadata:
  labels:
    run: cafe-api
  name: cafe-api
spec:
  containers:
  - image: cafe-api:1.0
    name: cafe-api
    ports:
    - containerPort: 3000
    resources: {}
  dnsPolicy: ClusterFirst
  restartPolicy: Always
status: {}
```

`--dry-run=client` means "build the object but don't send it". Save the output to a file, delete the
empty `status: {}` and `resources: {}` lines, and rename the label to `app: cafe-api`. Later lessons
use `kubectl create deployment ...` the same way.

**Step 2. Check a field.** Not sure a field exists or what type it takes? Ask the API server, as in
lesson 3.2: `kubectl explain pod.spec.containers.ports`.

**Step 3. Let the server check the whole file.** `--dry-run=server` sends the object to the API server
for full validation without saving it. Only the server catches a wrong field name such as `port`
instead of `ports` (lesson 5.1); the client dry run accepts it.

```bash
kubectl apply -f k8s/api-pod.yaml --dry-run=server
```

**Step 4. Preview a change.** Change something in a file that is already applied, then:

```bash
kubectl diff -f k8s/
```

`diff` shows, line by line, how the live object would change: `-` lines go, `+` lines come. It
exits with code 1 when there are differences and 0 when there are none, which scripts can use.

**Step 5. Apply the folder.**

```bash
kubectl apply -f k8s/
```

kubectl works out for every object whether to create it or update it. Add `-R` to include subfolders.

## Declarative management

> **Key idea:** pick **one** way of managing an object and stick to it.

The docs describe three ways to manage objects:

- **Imperative commands** such as `kubectl run` or `kubectl scale`: quick, but leave no file behind.
  The docs recommend them for development work.
- **Imperative object configuration**: `kubectl create -f`, `replace -f`, `delete -f` on files.
- **Declarative object configuration**: `kubectl apply -f` on a folder; kubectl detects whether each
  object needs to be created, changed or deleted.

This course uses the declarative way for everything that lasts, with the files in Git. The docs warn
that mixing techniques on the same object "results in undefined behavior", so a Deployment you
manage with `apply` shouldn't also be edited with `replace` or by hand.

> **You might think:** `kubectl create` and `kubectl apply` do the same thing.
>
> **Actually:** `create` fails if the object already exists; `apply` creates it or updates it to
> match the file. That is why `apply` suits files kept in Git.

## Common mistakes

- **Copying output with `status` into your files.** The status belongs to Kubernetes. Keep only what
  you want to set.
- **Wrong `apiVersion`.** A Deployment written with `apiVersion: v1` is rejected; check
  `kubectl api-resources`.
- **Trusting `--dry-run=client` for validation.** Use `--dry-run=server` to catch unknown fields.
- **Mixing `apply` with `create` or manual edits.** Choose one technique per object.

## Recap

- An object is a record of intent; a manifest describes objects in YAML.
- Required fields: `apiVersion`, `kind`, `metadata`, `spec`.
- You write the `spec`; Kubernetes writes the `status` and fills in defaults.
- `apiVersion` is `group/version` (`apps/v1`) or just `v1` for core types.
- Generate starters with `--dry-run=client -o yaml`; validate with `--dry-run=server`; preview with
  `kubectl diff`; apply folders with `kubectl apply -f`.

**You now know what a manifest contains and how to apply it safely.** Next, lesson 5.3 explains the
labels you have been writing in `metadata`, and how Kubernetes finds objects by them.
