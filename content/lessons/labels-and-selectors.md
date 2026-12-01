---
slug: labels-and-selectors
title: "Labels and selectors"
topic: objects-and-manifests
kind: concept
summary: "How Kubernetes groups objects: labels as key/value tags, equality and set selectors, the recommended app.kubernetes.io labels, and annotations."
goal: "Add labels to objects, select objects with equality and set-based selectors, choose good label keys, and decide between a label and an annotation."
requires: [manifests]
api: ["kubectl get -l", "kubectl label", "metadata.labels"]
tags: [labels, selectors, annotations, metadata]
related: [deployments-and-replicasets, services, namespaces]
---
## Why you need it

> **Key idea:** Kubernetes connects objects by **labels**, not by names.

The café will soon run three copies of its API, each a Pod with a random name. How does a Deployment
know which Pods are "its" copies? How does a Service (chapter 7) know where to send requests? Not by
name: names change every time a Pod is replaced.

The answer is labels, and the **selectors** that pick objects by their labels. They are the glue of
Kubernetes: Deployments, Services, network policies and many other objects use them. Get labels right
and those objects work; get them wrong and they quietly match nothing, or too much.

## Labels

> **Key idea:** a label is a **key/value** tag you attach to an object.

> **Label:** a key/value pair in an object's `metadata.labels`, used to identify and group objects.

The café gives every Pod two labels: which app it belongs to, and which tier it is in:

```yaml
# k8s/api-pod.yaml (part)
metadata:
  name: cafe-api
  labels:
    app: cafe-api
    tier: backend
```

The rules, from the docs:

- **Keys are unique per object.** An object can't have two `app` labels.
- **Names are short.** The name part of a key and every value are at most 63 characters; values can
  be empty.
- **An optional prefix** goes before a slash: `app.kubernetes.io/name`. The `kubernetes.io/` and
  `k8s.io/` prefixes are reserved for Kubernetes's own labels.
- **Not unique.** The docs expect many objects to carry the same labels. Labels group; names
  identify.

Values are text, so quote anything YAML would turn into a number or true/false (lesson 5.1):
`version: "1.10"`.

## Selectors

> **Key idea:** a selector is a **query** that matches objects by their labels.

The docs call the label selector "the core grouping primitive in Kubernetes". There are two kinds.

**Equality-based** selectors compare a key with one value, using `=` (or `==`) and `!=`. Several
conditions are joined with commas, and all must be true: the comma means AND.

**Set-based** selectors compare a key with a set: `in`, `notin`, or just the key name to require that
it exists (`!key` requires that it doesn't).

kubectl takes selectors with `-l`. With three café Pods labelled `tier=backend`, `tier=frontend` and
`tier=database`, a Kubernetes 1.37 API server answered:

```bash
kubectl get pods -l tier=backend -o name
kubectl get pods -l 'tier!=frontend' -o name
kubectl get pods -l 'tier in (frontend,backend)' -o name
```

```text
pod/cafe-api
```

```text
pod/cafe-api
pod/cafe-db
```

```text
pod/cafe-api
pod/cafe-web
```

Note that `tier!=frontend` also matches objects that have no `tier` label at all, and that there is no
OR between conditions: the docs warn to structure filters accordingly.

> **You might think:** a selector like `app=cafe-api,tier=backend` matches Pods with either label.
>
> **Actually:** the comma means AND. A Pod must carry both labels to match.

## Seeing and changing labels

> **Key idea:** labels can be **shown** as columns and changed on live objects.

- `kubectl get pods --show-labels` adds a `LABELS` column with all labels.
- `kubectl get pods -L tier` adds a column just for `tier`.
- `kubectl label pod cafe-api version=1.0` adds a label to a live object. Changing an existing one
  needs `--overwrite`; without it kubectl answers `'version' already has a value (1.0), and
  --overwrite is false`. `kubectl label pod cafe-api version-` removes it.

Changing labels by hand is useful for experiments, but the file is the truth (lesson 5.2): put
lasting labels in the manifest. And be careful: removing a label a Deployment selects on takes the
Pod out of that Deployment, which then starts a replacement.

## Recommended labels

> **Key idea:** a few **shared** label keys make tools understand your app.

The docs recommend a common set of labels with the `app.kubernetes.io/` prefix, so that tools such as
dashboards and Helm (chapter 17) can make sense of any app:

- `app.kubernetes.io/name`: the application's name, such as `cafe-api`;
- `app.kubernetes.io/instance`: this particular installation of it;
- `app.kubernetes.io/version`: its version, such as `"1.0"`;
- `app.kubernetes.io/component`: its role, such as `backend`;
- `app.kubernetes.io/part-of`: the larger app it belongs to, such as `cafe`;
- `app.kubernetes.io/managed-by`: the tool that manages it, such as `Helm`.

This course keeps the short `app` and `tier` labels so examples stay readable; chapter 17 switches to
the recommended set when it packages the café.

## Annotations

> **Key idea:** annotations hold data that **isn't** for selecting.

Annotations look like labels (`metadata.annotations`, key/value pairs), but the docs describe them as
"arbitrary non-identifying metadata": they are never used to select objects. In return, their values
have no character restrictions: they can be long, contain spaces, or hold JSON or YAML.

Use annotations for things like who to contact about an object or a link to its documentation. Many
tools store their own data there; `kubectl apply` keeps the last applied file in an annotation called
`kubectl.kubernetes.io/last-applied-configuration`.

## Common mistakes

- **A typo in a label or selector.** Nothing fails: the selector just matches nothing. Check with
  `kubectl get pods -l ...`.
- **Expecting OR.** Commas mean AND, and there is no OR operator.
- **The same labels on two apps.** Two Deployments whose selectors match the same Pods fight over them
  (lesson 6.1). Give each app its own `app` value.
- **Putting long or free text in labels.** It belongs in annotations.

## Recap

- Labels are key/value tags in `metadata.labels`; many objects can share them.
- Selectors find objects by labels: equality (`=`, `!=`) and set-based (`in`, `notin`, exists).
- Conditions separated by commas must all be true; there is no OR.
- `--show-labels`, `-L key` and `kubectl label` show and change labels.
- The recommended `app.kubernetes.io/*` labels help tools; annotations hold non-identifying data.

**You now know how Kubernetes groups objects.** Next, lesson 5.4 groups them a different way: into
namespaces.
