---
slug: secrets
title: "Secrets"
topic: configuration
kind: task
summary: "Give the café's database and API one password without putting it in an image or in Git: Secrets, what base64 does and doesn't do, and how to keep them safe."
goal: "Create a Secret with kubectl, pass a key to containers with secretKeyRef, run the café's database with it, and list the steps that keep Secrets actually secret."
requires: [configmaps]
api: ["kind: Secret", "secretKeyRef", "kubectl create secret generic"]
tags: [secrets, passwords, security, configuration]
related: [configmaps, rbac, persistent-volumes]
---
## Why you need it

> **Key idea:** a password is configuration that must **not** be readable by everyone.

The café's API now knows where the database is (lesson 8.1), but not the password. PostgreSQL's image
needs one when it first starts, and the API needs the same one to log in. A ConfigMap would do the
job technically, but the docs say plainly that it "does not provide secrecy or encryption".

Kubernetes has a separate object for this: the **Secret**. This lesson creates the database password,
starts the café's PostgreSQL with it, and connects the API. It also shows what a Secret does **not**
protect you from, which matters more than the YAML.

## Secrets

> **Key idea:** a Secret is a ConfigMap-like object meant for **confidential** data.

> **Secret:** in the docs' words, "an object that contains a small amount of sensitive data such as a
> password, a token, or a key", kept separate from the Pods that use it.

Like a ConfigMap, a Secret holds keys and values, and Pods use them as environment variables or files.
The differences are in how Kubernetes treats them. For example, the docs say that for Secrets mounted
as files, the kubelet keeps the data in memory (`tmpfs`) "so that the confidential data is not written
to durable storage". A single Secret is limited to 1 MiB.

Create the café's database password from the command line, not from a file in Git:

```bash
kubectl create secret generic cafe-db-credentials --from-literal=password=lunch-rush-2026 -n cafe
```

`generic` makes the default type, `Opaque`: arbitrary data you define. Choose your own password.

## Base64 is not encryption

> **Key idea:** the values in a Secret are **encoded**, not encrypted.

Look at the Secret the way kubectl would write it:

```bash
kubectl get secret cafe-db-credentials -n cafe -o yaml
```

The value appears as `password: bHVuY2gtcnVzaC0yMDI2`. That is **base64**, a way of writing any data
as plain letters, and anyone can turn it back. The docs' caution is short: "Base64 encoding is _not_ an
encryption method, it provides no additional confidentiality over plain text."

`kubectl describe secret` is more discreet: it shows `password: 15 bytes`, not the value. But anyone
allowed to read the Secret through the API can still decode it.

> **You might think:** Kubernetes Secrets are encrypted.
>
> **Actually:** the docs say they are "stored unencrypted in the API server's underlying data store
> (etcd)" by default. Encryption has to be switched on.

## Keeping Secrets secret

> **Key idea:** a Secret is only as safe as **who can read it**.

The docs list who can see a Secret's value: anyone with API access to it, anyone with access to etcd,
and anyone who may **create Pods** in its namespace, because a Pod can mount any Secret there,
including through a Deployment. Their minimum steps:

1. **Encryption at rest**: configure the API server to encrypt Secrets in etcd. Managed clusters often
   offer this as a setting (chapter 20).
2. **Least-privilege access**: limit who may read Secrets and create Pods, with RBAC (lesson 14.2).
3. **Give each Secret only to the containers that need it.** Here: the database and the API, not the
   website.
4. **Consider an external secret store**, such as a cloud's secret manager, connected to the cluster.

And one more from the docs' good practices: don't share Secret manifests or put them in Git. With the
value only base64-encoded, the file is the password. That's why this lesson creates the Secret with
`kubectl create`, and why the café's `k8s/` folder won't contain it.

## Try it

**Step 1. The database.** A Deployment with one PostgreSQL Pod, reading its password from the Secret
and its first-start script from lesson 8.1's ConfigMap:

```yaml
# k8s/db-deployment.yaml (part 1 of 2)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cafe-db
  namespace: cafe
spec:
  replicas: 1
  selector:
    matchLabels:
      app: cafe-db
  template:
    metadata:
      labels:
        app: cafe-db
        tier: database
```

```yaml
# k8s/db-deployment.yaml (part 2 of 2)
    spec:
      containers:
        - name: postgres
          image: postgres:18
          env:
            - name: POSTGRES_DB
              value: cafe
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: cafe-db-credentials
                  key: password
          ports:
            - name: postgres
              containerPort: 5432
          volumeMounts:
            - name: init
              mountPath: /docker-entrypoint-initdb.d
      volumes:
        - name: init
          configMap:
            name: cafe-db-init
```

`secretKeyRef` takes one key from one Secret and sets it as one variable. `POSTGRES_DB: cafe` makes
the image create the `cafe` database, as in the Docker course.

**Step 2. The database's Service**, so the API can use the name from its ConfigMap, `cafe-db`:

```yaml
# k8s/db-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: cafe-db
  namespace: cafe
spec:
  selector:
    app: cafe-db
  ports:
    - name: postgres
      port: 5432
      targetPort: postgres
```

**Step 3. Give the API the password.** In the API's container, next to `envFrom` from lesson 8.1:

```yaml
# k8s/api-deployment.yaml (part)
          env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: cafe-db-credentials
                  key: password
```

**Step 4. Apply and test.**

```bash
kubectl apply -f k8s/db-deployment.yaml -f k8s/db-service.yaml
kubectl apply -f k8s/api-deployment.yaml
kubectl port-forward service/cafe-web 8080:80 -n cafe
```

Once the database Pod is `Running`, the menu at `http://localhost:8080` comes from PostgreSQL. The
API's logs no longer show `ENOTFOUND`.

**Step 5. Lose everything.** Delete the database Pod: `kubectl delete pod -l app=cafe-db -n cafe`. The
Deployment starts a new one, which runs the first-start script again on an empty database. Any orders
stored in the meantime are gone: the old Pod's files went with it. Chapter 11 fixes this with storage
that outlives Pods.

## Common mistakes

- **Treating base64 as protection.** Anyone who can read the Secret can decode it.
- **Committing Secret manifests to Git.** Create Secrets with kubectl or an external store instead.
- **Giving every container every Secret.** Only the database and the API need this one.
- **Changing the Secret and expecting PostgreSQL to follow.** The image only uses `POSTGRES_PASSWORD`
  when it creates a new, empty database. Changing a real database's password is a database task.

## Recap

- Secrets hold small confidential values; Pods use them as variables (`secretKeyRef`) or files.
- `kubectl create secret generic ... --from-literal` creates one without a file.
- Values are base64-encoded, not encrypted; by default they sit unencrypted in etcd.
- Protect them with encryption at rest, least-privilege access, per-container use and external stores.
- The café's database now runs with its password, but loses its data when its Pod is replaced.

**You now know how to hand the café's password to the right containers.** Next, chapter 9 teaches
Kubernetes to tell a running API from a working one, starting with lesson 9.1: probes.
