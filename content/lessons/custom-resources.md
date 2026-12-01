---
slug: custom-resources
title: "Custom resources"
topic: extending-kubernetes
kind: concept
summary: "Add your own object types to the Kubernetes API: a CustomResourceDefinition for the café's backups, its schema and validation, and why it does nothing alone."
goal: "Explain what a custom resource is, write a CustomResourceDefinition with a schema, use its objects with kubectl, and say what a controller adds."
requires: [manifests, admission-control]
api: ["kind: CustomResourceDefinition", "openAPIV3Schema", "kubectl get crd"]
tags: [crd, custom-resources, extending, api]
related: [operators, gateway-api, admission-control]
---
## Why you need it

> **Key idea:** Kubernetes's API can **grow new object types**.

You've already used object types that didn't come with Kubernetes: Gateway and HTTPRoute (chapter 13) were
added by cloud-provider-kind, and the Prometheus Operator's ServiceMonitor (lesson 18.2) works the same way.
They're **custom resources**, and they're how most tools extend Kubernetes.

The café could use one too. "Back up the `cafe-db` database every night at 02:00 and keep 14 days" is a desired
state, like everything else in Kubernetes. Writing it as an object, in the same YAML, applied the same way, is
exactly what custom resources make possible.

## Custom resources

> **Key idea:** a custom resource is a **new kind**, served by the same API server.

The docs: a resource is "an endpoint in the Kubernetes API that stores a collection of API objects of a certain
kind", like `pods` storing Pods. A **custom resource** is "an extension of the Kubernetes API that is not
necessarily available in a default Kubernetes installation". Once installed, you create and read its objects
with kubectl, just as you do with Pods.

You add one with a **CustomResourceDefinition** (CRD): an object that describes the new kind.

## A CRD for the café

> **Key idea:** a CRD names the kind and gives it a **schema**.

```yaml
# k8s/backup-crd.yaml (part 1 of 2)
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: backups.cafe.example.com
spec:
  group: cafe.example.com
  scope: Namespaced
  names:
    plural: backups
    singular: backup
    kind: Backup
```

- The name must be `<plural>.<group>`. The **group** is yours; use a domain you control to avoid clashes.
- **`scope: Namespaced`**: each Backup lives in a namespace, like the database it belongs to.

```yaml
# k8s/backup-crd.yaml (part 2 of 2)
  versions:
    - name: v1
      served: true
      storage: true
      schema:
        openAPIV3Schema:
          type: object
          properties:
            spec:
              type: object
              required: ["database", "schedule"]
              properties:
                database:
                  type: string
                schedule:
                  type: string
                keepDays:
                  type: integer
                  minimum: 1
                  maximum: 90
```

The **schema** describes valid objects: field names, types, required fields and limits. A CRD can serve
several versions; one is used for storage.

A Backup object then looks like any other manifest:

```yaml
# k8s/backup-nightly.yaml
apiVersion: cafe.example.com/v1
kind: Backup
metadata:
  name: nightly
  namespace: cafe
spec:
  database: cafe-db
  schedule: "0 2 * * *"
  keepDays: 14
```

## What the API server did

> **Key idea:** the API server **validates** custom objects like built-in ones.

Both files were applied to a Kubernetes 1.37 API server. The results:

- `kubectl get backups -n cafe` listed `nightly`; `kubectl get crd backups.cafe.example.com` showed the
  CRD with `SCOPE Namespaced` and `VERSIONS v1(storage)`.
- `kubectl explain backup.spec` described the fields, with `database` and `schedule` marked `-required-`:
  `explain` works for custom types too (lesson 3.2).
- `keepDays: 365` was refused: `spec.keepDays in body should be less than or equal to 90`.
- A Backup without `schedule` was refused: `spec.schedule: Required value`.
- An unknown field was refused: `strict decoding error: unknown field "spec.retention"`.

Everything from chapters 5 and 14 applies: RBAC can grant `backups` like any resource, admission policies
(lesson 14.5) can check them, and `kubectl diff` works.

## A CRD alone does nothing

> **Key idea:** a custom resource is **data**; a **controller** makes it happen.

The docs are direct: "On their own, custom resources let you store and retrieve structured data." The
`nightly` Backup above sits in etcd. No backup runs. Only "when you combine a custom resource with a custom
controller" do custom resources "provide a true _declarative API_": a program that watches Backup objects and
makes reality match, for example by creating a CronJob (lesson 12.2) for each one.

That combination, a custom resource plus a controller that knows an application, is called an **operator**.
Lesson 19.2 is about them.

> **You might think:** installing a CRD adds a feature to the cluster.
>
> **Actually:** it adds a new kind of object, with validation. The feature comes from the controller that
> watches those objects.

## Common mistakes

- **A generic group like `example.com` in production.** Two tools could collide; use your own domain.
- **No schema limits.** Then any value is accepted, and the controller has to cope with nonsense.
- **Deleting a CRD casually.** All objects of that kind go with it.
- **Expecting something to happen after creating a custom object.** Check that its controller is installed
  and running.

## Recap

- A custom resource adds a new object kind to the Kubernetes API; a CRD defines it.
- The CRD sets the group, names, scope and versions, with an OpenAPI schema for validation.
- The API server validates custom objects: types, required fields, limits and unknown fields.
- kubectl, RBAC, admission and `explain` work for custom kinds like for built-in ones.
- A CRD only stores data; a controller acts on it, and together they make an operator.

**You now know how to add object types to Kubernetes.** Next, lesson 19.2 adds the controller: operators.
