---
slug: configmaps
title: "ConfigMaps"
topic: configuration
kind: task
summary: "Keep the café's settings out of its image: ConfigMaps as environment variables and as files, what happens when one changes, and immutable ConfigMaps."
goal: "Create ConfigMaps from YAML and from a file, give their values to a container as environment variables or files, roll out a change, and freeze one."
requires: [project-cafe-on-your-cluster, manifests]
api: ["kind: ConfigMap", "envFrom", "kubectl rollout restart"]
tags: [configmaps, configuration, environment-variables, settings]
related: [secrets, volumes, statefulsets]
---
## Why you need it

> **Key idea:** one image, **different settings** in every place it runs.

Track 2 turns the café into a real app with a database. The API from the Docker course already knows
how to use PostgreSQL: it reads where the database is from the standard PostgreSQL variables `PGHOST`,
`PGUSER` and `PGDATABASE`. On a developer's laptop those point at a local database; in the cluster they
must point at the database Service.

Baking those values into the image would mean one image per place. The docs describe exactly this
case: the code reads a variable such as `DATABASE_HOST`, set to `localhost` on your computer and to a
Service in the cluster, so the very same image runs in both. In Kubernetes, settings like these live in
a **ConfigMap**.

## ConfigMaps

> **Key idea:** a ConfigMap is a set of **key/value** settings stored in the cluster.

> **ConfigMap:** an object that holds non-confidential configuration data as key/value pairs, for Pods
> to use as environment variables, command arguments or files.

The café's API settings:

```yaml
# k8s/api-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: cafe-api-config
  namespace: cafe
data:
  PGHOST: cafe-db
  PGUSER: postgres
  PGDATABASE: cafe
```

`cafe-db` is the name of the database's Service, which lesson 8.2 creates. The user `postgres` and the
database `cafe` match the Docker course's setup.

Two limits from the docs. A ConfigMap "does not provide secrecy or encryption", so passwords go in a
Secret (lesson 8.2). And it can't hold more than 1 MiB: it is for settings, not data.

## Environment variables

> **Key idea:** `envFrom` turns **every key** of a ConfigMap into an environment variable.

In the API's Deployment, add `envFrom` to the container:

```yaml
# k8s/api-deployment.yaml (part)
      containers:
        - name: api
          image: cafe-api:2.0
          envFrom:
            - configMapRef:
                name: cafe-api-config
```

Every key becomes a variable with the same name: `PGHOST=cafe-db` and so on. To take one key under a
different name, use `env` with `valueFrom.configMapKeyRef` instead.

## Files

> **Key idea:** a ConfigMap can also appear as **files** in a folder.

Some programs read files, not variables. PostgreSQL's image is one: on its first start it runs the SQL
scripts it finds in `/docker-entrypoint-initdb.d` (the Docker course used this for the menu). Store the
script in a ConfigMap, straight from the file:

```bash
kubectl create configmap cafe-db-init --from-file=init.sql -n cafe --dry-run=client -o yaml
```

kubectl 1.37 prints a ConfigMap whose key is the file name, `init.sql`, and whose value is the whole
file, written with YAML's `|` block from lesson 5.1. Save it as `k8s/db-init.yaml`. Mounted into a
container as a **volume** (a folder that Kubernetes fills in; chapter 11 covers volumes), every key
becomes a file:

```yaml
# k8s/db-deployment.yaml (part)
          volumeMounts:
            - name: init
              mountPath: /docker-entrypoint-initdb.d
      volumes:
        - name: init
          configMap:
            name: cafe-db-init
```

The database container then finds `/docker-entrypoint-initdb.d/init.sql`. Lesson 8.2 puts this
into the database's Deployment.

## Changing a ConfigMap

> **Key idea:** files **follow** changes; environment variables **don't**.

The docs spell out what happens when you change a ConfigMap that Pods already use:

- **Environment variables** "are not updated automatically and require a pod restart". A running
  process never sees new values.
- **Mounted files** are updated automatically, but not instantly: the delay can be as long as the
  kubelet's sync period plus its cache delay.
- **A file mounted with `subPath`** (a single file placed into an existing folder) never receives
  updates.

For the café's API, which reads variables at start-up, a change needs new Pods. Changing a ConfigMap
doesn't touch the Deployment's Pod template, so it doesn't trigger a rollout (lesson 6.2). Ask for one:

```bash
kubectl rollout restart deployment/cafe-api -n cafe
```

It replaces the Pods with a normal rolling update, so the API keeps serving.

## Immutable ConfigMaps

> **Key idea:** `immutable: true` means **delete and recreate**, never edit.

Add `immutable: true` at the top level of a ConfigMap and its data can't change. Trying anyway, a
Kubernetes 1.37 API server answered:

```text
The ConfigMap "cafe-api-config" is invalid: data: Forbidden: field is immutable when `immutable` is set
```

The docs list two benefits: protection against accidental changes that could cause outages, and less
load on the API server, which no longer has to watch the ConfigMap. The price: to change it you
create a new one (for example `cafe-api-config-2`), point the Deployment at it, and let the rollout
replace the Pods. That's a clean, reversible change, and lesson 17.1 shows a tool that does the
renaming for you.

## Try it

**Step 1. Build version 2.0 of the API.** Take the Docker course's database version of `server.js` (its
chapter 8 project), or add the `pg` package to your `cafe-api` folder as it shows. Then:

```bash
docker build -t cafe-api:2.0 cafe-api
kind load docker-image cafe-api:2.0 --name cafe
```

**Step 2. Apply the settings and the new image.**

```bash
kubectl apply -f k8s/api-config.yaml -f k8s/db-init.yaml
kubectl apply -f k8s/api-deployment.yaml
kubectl rollout status deployment/cafe-api -n cafe
```

**Step 3. Look inside a running Pod.**

```bash
kubectl exec deployment/cafe-api -n cafe -- printenv PGHOST
```

It prints `cafe-db`: the value came from the ConfigMap. `kubectl exec` runs a command in one of the
Deployment's Pods.

**Step 4. Notice what's missing.** The menu page now shows nothing. `kubectl logs deployment/cafe-api
-n cafe` explains why, with a line like the one Node.js printed when this API ran without a database:

```text
getaddrinfo ENOTFOUND cafe-db
```

There's no `cafe-db` yet. Lesson 8.2 adds it.

## Common mistakes

- **Passwords in a ConfigMap.** It isn't secret. Use a Secret.
- **Editing a ConfigMap and waiting.** Environment variables only change in new Pods. Run `kubectl
  rollout restart`.
- **Expecting a `subPath` file to update.** It never does; mount the whole ConfigMap as a folder.
- **A typo in a key name.** `envFrom` creates exactly the keys you wrote; `PG_HOST` isn't `PGHOST`.

## Recap

- A ConfigMap holds non-secret settings, at most 1 MiB, outside the image.
- `envFrom` makes every key an environment variable; a `configMap` volume makes every key a file.
- `kubectl create configmap --from-file` stores a whole file under its name.
- Variables need new Pods (`kubectl rollout restart`); mounted files update after a delay; `subPath`
  never does.
- `immutable: true` blocks changes: create a new ConfigMap instead.

**You now know how to configure the café's API from the cluster.** Next, lesson 8.2 adds the database
and its password, kept in a Secret.
