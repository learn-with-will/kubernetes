---
slug: statefulsets
title: "StatefulSets"
topic: storage
kind: task
summary: "Run the café's PostgreSQL as a StatefulSet: stable Pod names, a headless Service, a claim per Pod from volumeClaimTemplates, and ordered start-up."
goal: "Explain what a StatefulSet adds over a Deployment, run the café's database as one with a headless Service and volumeClaimTemplates, and know what it doesn't do."
requires: [persistent-volumes, service-types, qos-and-eviction]
api: ["kind: StatefulSet", "volumeClaimTemplates", "serviceName"]
tags: [statefulsets, databases, storage, headless]
related: [persistent-volumes, service-types, operators]
---
## Why you need it

> **Key idea:** some Pods need to stay **the same one**, not just one of many.

The café's API Pods are interchangeable: any copy can take any order, so a Deployment with random Pod
names is perfect. A database is different. Its Pod owns a specific volume, other programs may need to
reach that particular Pod, and when there are several database Pods, they usually have different roles.

Lesson 11.3 made the database Deployment work with one claim and the `Recreate` strategy, but that's a
workaround. Kubernetes has a workload made for stateful apps: the **StatefulSet**.

## StatefulSets

> **Key idea:** a StatefulSet gives each Pod a **sticky identity**.

The docs list what StatefulSets provide:

- stable, unique network identifiers;
- stable, persistent storage;
- ordered, graceful deployment and scaling;
- ordered, automated rolling updates.

"Stable", the docs add, means it persists across Pod (re)scheduling. And they're equally clear about
the other side: if your app needs none of that, use a Deployment.

**Stable names.** Pods are named `<statefulset name>-<ordinal>`: the café's database Pod is always
`cafe-db-0`. Delete it and the replacement is `cafe-db-0` again, with the same volume.

**Stable storage.** Instead of one claim written by hand, a StatefulSet has `volumeClaimTemplates`. For
each template, each Pod gets its own claim, named `<template>-<statefulset>-<ordinal>`: here
`data-cafe-db-0`. The docs' tutorial shows the same pattern (`www-web-0`, `www-web-1`).

**Ordered.** With the default policy, `OrderedReady`, Pods are created one at a time, `-0` first, each
only after the previous one is running and ready; scaling down goes in reverse.

## The headless Service

> **Key idea:** a StatefulSet's Pods get **DNS names** through a headless Service.

The docs list a requirement: StatefulSets "require a Headless Service to be responsible for the network
identity of the Pods", and "you are responsible for creating this Service". The StatefulSet names it in
`serviceName`. Each Pod then gets a DNS name of the form `<pod>.<service>`, so the database Pod is
`cafe-db-0.cafe-db`, in full `cafe-db-0.cafe-db.cafe.svc.cluster.local`.

```yaml
# k8s/db-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: cafe-db
  namespace: cafe
spec:
  clusterIP: None
  selector:
    app: cafe-db
  ports:
    - name: postgres
      port: 5432
      targetPort: postgres
```

The API's setting `PGHOST: cafe-db` keeps working: for a headless Service, DNS answers with the Pods'
addresses (lesson 7.3).

## The database as a StatefulSet

```yaml
# k8s/db-statefulset.yaml (part 1 of 3)
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: cafe-db
  namespace: cafe
spec:
  serviceName: cafe-db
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

The container is the one from lessons 8.2 and 9.2, now with resources that make the Pod Guaranteed
(lesson 10.2): limits equal to requests.

```yaml
# k8s/db-statefulset.yaml (part 2 of 3)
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
          resources:
            requests: { cpu: 500m, memory: 512Mi }
            limits: { cpu: 500m, memory: 512Mi }
```

The readiness probe from lesson 9.2 goes in this container too; it's left out here only to keep the
block short. Then the mounts, the start-up script, and the claim template:

```yaml
# k8s/db-statefulset.yaml (part 3 of 3)
          volumeMounts:
            - name: data
              mountPath: /var/lib/postgresql
            - name: init
              mountPath: /docker-entrypoint-initdb.d
      volumes:
        - name: init
          configMap:
            name: cafe-db-init
  volumeClaimTemplates:
    - metadata:
        name: data
      spec:
        accessModes: ["ReadWriteOnce"]
        resources:
          requests:
            storage: 1Gi
```

## Try it

**Step 1. Remove the old database.** Delete lesson 11.3's Deployment and its claim, and the old Service:

```bash
kubectl delete deployment cafe-db -n cafe
kubectl delete pvc cafe-db-data -n cafe
kubectl delete service cafe-db -n cafe
```

The Service must go because a ClusterIP can't become headless in place. Tried on a Kubernetes 1.37 API
server, applying `clusterIP: None` to the existing Service was refused: `spec.clusterIPs[0]: Invalid
value: ["None"]: may not change once set`. This starts the database empty; moving real data would mean
a PostgreSQL dump and restore.

**Step 2. Apply the new files.**

```bash
kubectl apply -f k8s/db-service.yaml -f k8s/db-statefulset.yaml
kubectl get statefulset,pods,pvc -n cafe -l app=cafe-db
```

Once ready, you see the StatefulSet `cafe-db` (`READY 1/1`), the Pod `cafe-db-0`, and the claim
`data-cafe-db-0`, `Bound`.

**Step 3. Check the identity.** Delete the Pod with `kubectl delete pod cafe-db-0 -n cafe`. The new
Pod is again `cafe-db-0`, attached to `data-cafe-db-0`, and the café's orders are still there.

## What a StatefulSet doesn't do

> **Key idea:** a StatefulSet gives identity and storage, **not** database expertise.

- **It doesn't make PostgreSQL highly available.** `replicas: 3` would create three independent,
  empty databases, not one replicated database. Replication is PostgreSQL's job, set up by you or by an
  operator (lesson 19.2).
- **It doesn't delete volumes.** The docs: deleting or scaling down a StatefulSet "will _not_ delete
  the volumes", for data safety. Clean them up yourself when you mean it.
- **It doesn't do backups.** You still need them.

That's why many teams run production databases as managed cloud services, or with an operator, and
keep StatefulSets for when they have the expertise.

> **You might think:** scaling a database StatefulSet to 3 gives you three copies of the data.
>
> **Actually:** it gives three separate databases, each with its own empty volume. Kubernetes doesn't
> know how PostgreSQL replicates.

## Common mistakes

- **No headless Service, or the wrong `serviceName`.** The Pods get no stable DNS names.
- **Changing `volumeClaimTemplates` later.** The API server refuses most changes to them.
- **Expecting `kubectl delete statefulset` to free the disk.** The claims stay; delete them separately.
- **Using a StatefulSet for the API.** Its Pods don't need identity; a Deployment scales and updates
  faster.

## Recap

- A StatefulSet gives Pods stable names (`cafe-db-0`), stable storage and ordered start, stop and update.
- It needs a headless Service, named in `serviceName`; Pods get DNS names like `cafe-db-0.cafe-db`.
- `volumeClaimTemplates` give each Pod its own claim (`data-cafe-db-0`), kept when Pods or the set go.
- A ClusterIP Service can't become headless in place: delete and recreate it.
- It doesn't replicate, back up or manage the database itself.

**You now know how to run the café's database with lasting identity and storage.** Next, chapter 12
covers work that isn't a server: the database migration, the nightly report and per-node helpers,
starting with lesson 12.1.
