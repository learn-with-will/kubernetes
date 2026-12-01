---
slug: yaml-for-kubernetes
title: "YAML for Kubernetes"
topic: objects-and-manifests
kind: concept
summary: "The YAML manifests need: maps, lists and indentation, several objects in one file, multi-line text, and values YAML turns into numbers or true/false."
goal: "Read and write the YAML in a manifest, put several objects in one file, quote values that must stay text, and recognise the errors broken YAML produces."
requires: [pods]
tags: [yaml, manifests, syntax, quoting]
related: [manifests, pods, labels-and-selectors]
---
## Why you need it

> **Key idea:** Kubernetes reads **YAML**, and small typing slips change what it reads.

The Pod file in lesson 4.1 was YAML, a text format for structured data. Almost every manifest you
write for the café will be YAML too. It looks friendly, and mostly it is: no brackets, no commas,
just indentation.

But YAML has a few rules that bite. A space too many, a tab instead of spaces, or a value like `1.10`
written without quotes, and kubectl refuses your file, sometimes with a message that doesn't point at
the real mistake. This lesson covers the part of YAML that manifests use, and the traps, each one
checked against a Kubernetes 1.37 API server.

## Maps and lists

> **Key idea:** YAML has two shapes: **maps** (key: value) and **lists** (- item).

A **map** is a set of keys with values, one per line, written `key: value` with a space after the
colon. A value can itself be a map, written on the following lines and **indented** further:

```yaml
# map.yaml
metadata:
  name: cafe-api
  labels:
    app: cafe-api
```

Here `metadata` is a map with two keys, `name` and `labels`; `labels` is a map with one key, `app`.

A **list** is a sequence of items, each starting with `- ` at the same indentation:

```yaml
# list.yaml
containers:
  - name: api
    image: cafe-api:1.0
  - name: log-shipper
    image: busybox:1.36
```

`containers` is a list of two items, and each item is a map. The keys of one item (`name`, `image`)
line up under each other. Writing the dash right under `containers` (no extra indent) is also valid;
you'll see both styles in the docs and in kubectl's own output.

Three rules cover most of indentation:

- **Spaces only.** YAML doesn't allow tabs for indentation. Two spaces per level is the common style.
- **Same level, same column.** Keys of one map start in exactly the same column.
- **Deeper means inside.** A line indented more than the key above belongs to that key.

## Several objects in one file

> **Key idea:** `---` on its own line **separates** objects.

One file can hold several objects, for example the café API's Deployment and its Service (chapter
7). Separate them with a line containing only `---`:

```yaml
# k8s/api.yaml
apiVersion: v1
kind: Pod
metadata:
  name: cafe-api
---
apiVersion: v1
kind: Pod
metadata:
  name: cafe-api-test
```

`kubectl apply -f k8s/api.yaml` applies both. Whether you use one file per object or group related
objects is a matter of taste; this course mostly uses one file per object.

## Text, numbers and true/false

> **Key idea:** YAML **guesses** types; quote anything that must stay text.

YAML decides on its own whether a value is text, a number or true/false. Kubernetes then checks that
the type fits the field. Most fields that hold settings, such as labels and environment variables,
must be **text** (strings). Here is what happened when these values were sent to a Kubernetes 1.37
API server without quotes:

| Written | YAML reads it as | Result |
|---|---|---|
| `version: 1.10` | the number 1.1 | refused |
| `enabled: yes` | true | refused |
| `debug: on` | true | refused |
| `name: cafe-api` | text | accepted |

For an environment variable written `value: 1.10`, the API server answered:

```text
Pod in version "v1" cannot be handled as a Pod: json: cannot unmarshal number into Go struct field EnvVar.spec.containers.env.value of type string
```

For a label written `version: 1.10`, kubectl itself refused before sending anything, with
`cannot unmarshal number into Go struct field ObjectMeta.metadata.labels of type string`.

The fix is always the same: **quote** it. `version: "1.10"`, `value: "yes"`, `value: "3000"`. Port
numbers in fields like `containerPort` are numbers, so those stay unquoted.

> **You might think:** `1.10` and `1.1` are different versions, so YAML keeps them apart.
>
> **Actually:** unquoted, both are the same number. Version strings, `yes`, `no`, `on` and `off`
> must be quoted to stay text.

## Multi-line text

> **Key idea:** `|` keeps a block of text **exactly** as written.

Sometimes a value is a whole text file, for example an nginx configuration stored in the cluster
(chapter 8). A `|` after the key starts a block; every following line that is indented more belongs
to it, with its line breaks kept:

```yaml
# block.yaml
data:
  default.conf: |
    server {
      listen 80;
    }
```

## Broken YAML

> **Key idea:** the line number in a YAML error is a **hint**, not always the culprit.

Two messages kubectl 1.37 printed for broken files:

- A tab used for indentation on line 4: `yaml: line 4: found character that cannot start any token`.
- A key indented one space too far on line 9: `yaml: line 9: mapping values are not allowed in this
  context`.

Both come from kubectl before anything reaches the cluster. When the line looks fine, check the
lines just above it: an indentation slip often shows up one line later.

A different kind of error comes from the **API server**: the YAML is valid, but a field name is
wrong. Writing `port: 3000` instead of `ports:` gave `strict decoding error: unknown field
"spec.containers[0].port"`. Lesson 5.2 shows how to check field names before you apply.

## Common mistakes

- **Tabs.** Set your editor to insert spaces in YAML files.
- **Unquoted versions and yes/no values.** Quote any value that must stay text.
- **Misaligned list items.** Every `- ` of one list must start in the same column, and an item's
  keys must line up under its first key.
- **A missing space after the colon.** `name:cafe-api` is one piece of text, not a key and a value.

## Recap

- Maps are `key: value` lines; lists are `- item` lines; indentation (spaces only) shows nesting.
- `---` separates several objects in one file.
- YAML guesses types: `1.10` becomes 1.1, `yes`/`on` become true. Quote text values.
- `|` starts a multi-line block kept exactly as written.
- kubectl reports broken YAML by line; the API server reports unknown fields by path.

**You now know how to write YAML that Kubernetes reads the way you meant.** Next, lesson 5.2 looks at
what goes into a manifest and how to apply one safely.
